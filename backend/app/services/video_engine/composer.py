"""Video Composer Service.

Combines voice narration, background clips, background music with audio ducking,
and burns high-contrast subtitles into 9:16 vertical HD shorts (1080x1920).
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any

import imageio_ffmpeg
from moviepy import (
    AudioFileClip,
    CompositeAudioClip,
    VideoFileClip,
    concatenate_videoclips,
)

from app.services.video_engine.subtitles import SubtitleGenerator

logger = logging.getLogger("video_engine.composer")


class VideoComposer:
    """Assembles and renders complete vertical videos with subtitles and audio ducking."""

    def __init__(self, target_width: int = 1080, target_height: int = 1920, fps: int = 30):
        self.width = target_width
        self.height = target_height
        self.fps = fps
        self.ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    def compose(
        self,
        voice_audio_path: Path | str,
        material_clips: list[Path | str],
        subtitle_path: Path | str | None = None,
        bgm_path: Path | str | None = None,
        output_path: Path | str | None = None,
        bgm_volume: float = 0.12,
    ) -> Path:
        """Render a finished short-form video."""
        voice_path = Path(voice_audio_path)
        if not voice_path.exists():
            raise FileNotFoundError(f"Voice audio file not found: {voice_path}")

        out_file = (
            Path(output_path)
            if output_path
            else Path(tempfile.gettempdir()) / "video_engine" / f"short_{int(voice_path.stat().st_mtime)}.mp4"
        )
        out_file.parent.mkdir(parents=True, exist_ok=True)
        raw_video_file = out_file.with_name(f"raw_{out_file.name}")

        # 1. Determine duration from voice audio
        voice_clip = AudioFileClip(str(voice_path))
        target_duration = voice_clip.duration

        # 2. Process and scale background clips
        processed_clips = []
        loaded_raw_clips = []
        accumulated_time = 0.0

        for clip_p in material_clips:
            if accumulated_time >= target_duration:
                break
            try:
                vc = VideoFileClip(str(clip_p))
                loaded_raw_clips.append(vc)
                
                # Crop and resize to 9:16
                scaled_clip = self._crop_and_resize_9_16(vc)
                
                remaining = target_duration - accumulated_time
                if scaled_clip.duration > remaining:
                    scaled_clip = scaled_clip.subclipped(0, remaining)
                
                processed_clips.append(scaled_clip)
                accumulated_time += scaled_clip.duration
            except Exception as exc:
                logger.warning("Could not load clip %s: %s", clip_p, exc)

        if not processed_clips:
            raise ValueError("No valid video material clips available to compose.")

        # Loop / concatenate clips to match target duration
        if accumulated_time < target_duration:
            # Repeat last clip to fill remainder
            last_clip = processed_clips[-1]
            diff = target_duration - accumulated_time
            repeated = last_clip.subclipped(0, min(last_clip.duration, diff))
            processed_clips.append(repeated)

        composite_video = concatenate_videoclips(processed_clips, method="compose")
        composite_video = composite_video.with_duration(target_duration)

        # 3. Audio Ducking & Mixing
        audio_tracks = [voice_clip]
        bgm_clip = None

        if bgm_path and Path(bgm_path).exists():
            try:
                bgm_clip = AudioFileClip(str(bgm_path))
                # Loop BGM if shorter than video
                if bgm_clip.duration < target_duration:
                    bgm_clip = bgm_clip.with_duration(target_duration)
                else:
                    bgm_clip = bgm_clip.subclipped(0, target_duration)
                
                # Duck BGM volume
                ducked_bgm = bgm_clip.with_volume_scaled(bgm_volume)
                audio_tracks.append(ducked_bgm)
            except Exception as exc:
                logger.warning("Failed to mix BGM %s: %s", bgm_path, exc)

        final_audio = CompositeAudioClip(audio_tracks) if len(audio_tracks) > 1 else voice_clip
        composite_video = composite_video.with_audio(final_audio)

        # 4. Render base video
        composite_video.write_videofile(
            str(raw_video_file),
            fps=self.fps,
            codec="libx264",
            audio_codec="aac",
            preset="faster",
            logger=None,
        )

        # Clean up clips
        composite_video.close()
        for vc in loaded_raw_clips:
            try:
                vc.close()
            except Exception:
                pass
        voice_clip.close()
        if bgm_clip:
            try:
                bgm_clip.close()
            except Exception:
                pass

        # 5. Burn subtitles with FFmpeg CLI if provided
        if subtitle_path and Path(subtitle_path).exists():
            burned = self._burn_subtitles_ffmpeg(raw_video_file, Path(subtitle_path), out_file)
            if burned and out_file.exists():
                try:
                    raw_video_file.unlink(missing_ok=True)
                except Exception:
                    pass
                return out_file

        # If no subtitles or subtitle burn failed, return raw video
        if raw_video_file.exists():
            if out_file.exists():
                out_file.unlink(missing_ok=True)
            raw_video_file.rename(out_file)

        return out_file

    def _crop_and_resize_9_16(self, clip: VideoFileClip) -> VideoFileClip:
        """Center-crop and resize arbitrary aspect ratio to 1080x1920 (9:16)."""
        w, h = clip.w, clip.h
        target_aspect = self.width / self.height  # 9/16 = 0.5625
        clip_aspect = w / h

        if clip_aspect > target_aspect:
            # Video is wider than 9:16 -> crop left and right
            new_width = int(h * target_aspect)
            x_center = w // 2
            x1 = max(0, x_center - new_width // 2)
            cropped = clip.cropped(x1=x1, width=new_width)
        else:
            # Video is taller than 9:16 -> crop top and bottom
            new_height = int(w / target_aspect)
            y_center = h // 2
            y1 = max(0, y_center - new_height // 2)
            cropped = clip.cropped(y1=y1, height=new_height)

        return cropped.resized(new_size=(self.width, self.height))

    def _burn_subtitles_ffmpeg(self, video_path: Path, sub_path: Path, output_path: Path) -> bool:
        """Run bundled FFmpeg to hard-burn subtitles onto the video."""
        escaped_sub = SubtitleGenerator.escape_path_for_ffmpeg(sub_path)
        is_ass = sub_path.suffix.lower() == ".ass"
        sub_filter = f"ass='{escaped_sub}'" if is_ass else f"subtitles='{escaped_sub}'"

        cmd = [
            self.ffmpeg_exe,
            "-y",
            "-i",
            str(video_path),
            "-vf",
            sub_filter,
            "-c:v",
            "libx264",
            "-c:a",
            "copy",
            "-preset",
            "faster",
            str(output_path),
        ]

        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
            if res.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
                logger.info("Hardburned subtitles into video successfully.")
                return True
            else:
                logger.warning("FFmpeg subtitle burn exited with code %s: %s", res.returncode, res.stderr.decode("utf-8", errors="ignore"))
                return False
        except Exception as exc:
            logger.warning("FFmpeg subtitle burn failed (%s), falling back to clean video.", exc)
            return False
