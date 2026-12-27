"""Live Stream Clipper Session Orchestrator & Session Registry.

Coordinates Streamlink capture, FFmpeg segment buffer writer, audio RMS worker,
IRC chat stream, spike detection loop, clip extraction, AI captioning, vertical reframing,
and optional Telegram instant delivery.
"""
from __future__ import annotations

import asyncio
import logging
import subprocess
import time
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import imageio_ffmpeg

from .audio_worker import AudioRMSWorker
from .buffer import RollingBuffer
from .captioner import burn_subtitles_to_video, generate_srt_file, transcribe_clip
from .chat_source import ChatMessage, build_chat_source
from .clip_extractor import ClipExtractor
from .clock_sync import map_trigger_to_video_buffer, measure_clock_offset
from .config import clean_twitch_channel, get_streamlink_exe, is_channel_authorized, load_config
from .disk_manager import check_free_space, retention_sweep
from .reframer import reframe_to_vertical
from .spike_detector import MultiSignalSpikeDetector
from .word_captions import words_to_ass

logger = logging.getLogger(__name__)


@dataclass
class SessionStats:
    session_id: str
    channel: str
    started_at: float
    is_active: bool = True
    messages_received: int = 0
    spikes_detected: int = 0
    clips_created: int = 0
    last_clip_path: str = ""
    error_message: str = ""
    last_combined_z: float = 0.0
    last_chat_z: float = 0.0
    last_audio_z: float = 0.0
    last_chatters: int = 0
    last_mode: str = "normal"


class SessionRegistry:
    """In-memory active session tracking singleton for ClipDot status and cancellation."""
    _sessions: dict[str, LiveStreamSession] = {}

    @classmethod
    def register(cls, session: LiveStreamSession) -> None:
        cls._sessions[session.session_id] = session

    @classmethod
    def get(cls, session_id: str) -> LiveStreamSession | None:
        return cls._sessions.get(session_id)

    @classmethod
    def get_by_channel(cls, channel: str) -> LiveStreamSession | None:
        chan_lower = clean_twitch_channel(channel)
        for s in cls._sessions.values():
            if s.channel == chan_lower and s.is_running:
                return s
        return None

    @classmethod
    def list_active(cls) -> list[SessionStats]:
        return [s.stats for s in cls._sessions.values() if s.is_running]

    @classmethod
    def stop_session(cls, session_id: str) -> bool:
        session = cls.get(session_id)
        if session and session.is_running:
            session.stop()
            return True
        return False


class LiveStreamSession:
    """Manages an active real-time AI clipping session for a single Twitch channel."""

    def __init__(
        self,
        channel: str,
        cfg: dict[str, Any] | None = None,
        duration_minutes: int = 0,
        vertical_reframe: bool | None = None,
        word_captions: bool | None = None,
    ):
        self.channel = clean_twitch_channel(channel)
        self.cfg = cfg or load_config()
        self.duration_minutes = duration_minutes
        self.session_id = f"gta6_{self.channel}_{uuid.uuid4().hex[:6]}"
        self.is_running = False

        # Overrides from invocation
        if vertical_reframe is not None:
            self.cfg["output"]["vertical_reframe"] = vertical_reframe
        if word_captions is not None:
            self.cfg["output"]["word_highlight_captions"] = word_captions

        self.stats = SessionStats(
            session_id=self.session_id,
            channel=self.channel,
            started_at=time.time(),
        )

        self.buffer = RollingBuffer(
            buffer_dir=self.cfg["disk"]["buffer_dir"],
            retention_s=self.cfg["buffer"].get("retention_s", 120),
        )
        self.spike_detector = MultiSignalSpikeDetector(self.cfg)
        self.clip_extractor = ClipExtractor(self.cfg)
        self.chat_source = build_chat_source(self.cfg)

        self._stream_proc: subprocess.Popen | None = None
        self._streamlink_proc: subprocess.Popen | None = None
        self._audio_worker: AudioRMSWorker | None = None
        self._rms_queue: deque[tuple[int, float]] = deque(maxlen=60)
        self._clip_queue: asyncio.Queue[tuple[float, float]] = asyncio.Queue()
        self._main_task: asyncio.Task | None = None
        self._clip_task: asyncio.Task | None = None

        SessionRegistry.register(self)

    async def start(self) -> None:
        """Start the live streaming ingestion, chat processing, and clipping pipeline."""
        if self.is_running:
            return

        logger.info("Initializing LiveStreamSession for #%s (ID=%s)...", self.channel, self.session_id)

        # 1. Verification of channel authorization
        if not is_channel_authorized(self.channel, self.cfg):
            err = f"Channel '{self.channel}' is not in authorized_channels.txt allowlist."
            self.stats.error_message = err
            self.stats.is_active = False
            logger.error(err)
            raise PermissionError(err)

        # 2. Check disk headroom
        check_free_space(self.cfg)

        # 3. Clock Offset sync calibration
        clock_offset = measure_clock_offset(self.channel, self.cfg)
        logger.info("Clock sync calibrated: offset = %.2fs", clock_offset)

        self.is_running = True
        self.stats.is_active = True

        # 4. Launch Streamlink + FFmpeg capture pipeline
        self._start_stream_capture()

        # 5. Connect chat
        await self.chat_source.connect(self.channel)

        # 6. Notify Telegram on session start if configured
        await self._notify_telegram(
            f"🎬 **AI Live Clipper Started**\n"
            f"Channel: `{self.channel}`\n"
            f"Session ID: `{self.session_id}`\n"
            f"Quality: `{self.cfg['capture'].get('quality', '720p60')}`\n"
            f"Clock Offset: `{clock_offset:.1f}s`"
        )

        # 7. Start async task loops
        self._main_task = asyncio.create_task(self._monitor_loop())
        self._clip_task = asyncio.create_task(self._process_clip_queue())

    def _start_stream_capture(self) -> None:
        """Launch Streamlink piping HLS into FFmpeg segmenter and raw PCM audio stream."""
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        buf_dir = Path(self.cfg["disk"]["buffer_dir"])
        buf_dir.mkdir(parents=True, exist_ok=True)
        seg_pattern = str(buf_dir / "%05d.ts").replace("\\", "/")

        quality = self.cfg["capture"].get("quality", "720p60")
        sample_rate = self.cfg["audio"].get("sample_rate", 8000)

        # Pipeline: Streamlink stdout -> FFmpeg stdin
        streamlink_exe = get_streamlink_exe()
        streamlink_cmd = [
            streamlink_exe,
            "--twitch-disable-ads",
            f"https://twitch.tv/{self.channel}",
            quality,
            "-O",
        ]

        ffmpeg_cmd = [
            ffmpeg_exe,
            "-y",
            "-i", "pipe:0",
            # Split 1: write TS segments
            "-c", "copy",
            "-f", "segment",
            "-segment_time", str(self.cfg["capture"].get("segment_duration_s", 2)),
            "-segment_wrap", "90",
            seg_pattern,
            # Split 2: raw mono PCM audio pipe
            "-vn",
            "-af", f"aresample={sample_rate}",
            "-f", "s16le",
            "-ar", str(sample_rate),
            "-ac", "1",
            "pipe:1",
        ]

        try:
            p_streamlink = subprocess.Popen(streamlink_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            self._stream_proc = subprocess.Popen(
                ffmpeg_cmd,
                stdin=p_streamlink.stdout,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            # FIX Bug#1: Do NOT close p_streamlink.stdout here — FFmpeg is actively
            # reading from it. We store the reference so we can close it cleanly on stop().
            # On POSIX this would be needed for SIGPIPE propagation, but on Windows it
            # causes immediate EOF into FFmpeg, killing the capture pipeline silently.
            self._streamlink_proc = p_streamlink

            # Start Audio RMS worker thread reading from FFmpeg stdout pipe
            self._audio_worker = AudioRMSWorker(
                pipe_stream=self._stream_proc.stdout,
                rms_queue=self._rms_queue,
                cfg=self.cfg,
            )
            self._audio_worker.start()
            logger.info("Stream capture pipeline running for #%s", self.channel)
        except Exception as exc:
            logger.error("Failed launching Streamlink/FFmpeg pipeline: %s", exc)
            self.stop()
            raise RuntimeError(f"Stream capture launch failed: {exc}")

    async def _monitor_loop(self) -> None:
        """Main chat aggregation & window scoring loop (10-second cycles)."""
        window_duration = self.cfg["spike_detector"].get("window_s", 10)
        window_msgs: list[ChatMessage] = []
        window_start = time.time()
        # FIX Bug#5: start duration clock here (after chat+stream are connected),
        # not in __init__, so the countdown reflects actual monitoring time.
        start_time = time.time()
        last_retention_check = time.time()

        try:
            while self.is_running:
                # 1. Enforce duration limit if specified
                if self.duration_minutes > 0:
                    elapsed = (time.time() - start_time) / 60.0
                    if elapsed >= self.duration_minutes:
                        logger.info("Session duration %d min reached. Stopping.", self.duration_minutes)
                        break

                # 2. Ingest chat messages from queue
                incoming = self.chat_source.drain_messages()
                if incoming:
                    window_msgs.extend(incoming)
                    self.stats.messages_received += len(incoming)

                # 3. Check if 10-second window completed
                now = time.time()
                if (now - window_start) >= window_duration:
                    # Get latest audio RMS
                    audio_rms = 0.0
                    if self._rms_queue:
                        _, audio_rms = self._rms_queue[-1]

                    # Score window
                    score_res = self.spike_detector.score_window(
                        window_msgs=window_msgs,
                        audio_rms=audio_rms,
                        now=now,
                    )
                    self.stats.last_combined_z = score_res.combined_z
                    self.stats.last_chat_z = score_res.chat_z
                    self.stats.last_audio_z = score_res.audio_z
                    self.stats.last_chatters = score_res.unique_chatters
                    self.stats.last_mode = score_res.mode

                    # Trigger highlight clip if spike flagged
                    if score_res.is_spike:
                        self.stats.spikes_detected += 1
                        await self._clip_queue.put((now, score_res.combined_z))

                    # Reset window
                    window_msgs.clear()
                    window_start = now

                    # Periodic retention sweep (every hour)
                    if (now - last_retention_check) >= 3600:
                        retention_sweep(self.cfg)
                        last_retention_check = now

                await asyncio.sleep(0.2)

        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.error("Error in session monitor loop: %s", exc)
            self.stats.error_message = str(exc)
        finally:
            self.stop()

    async def _process_clip_queue(self) -> None:
        """Background worker consuming spike events and executing rendering/captioning."""
        while self.is_running or not self._clip_queue.empty():
            try:
                trigger_utc, score = await asyncio.wait_for(self._clip_queue.get(), timeout=2.0)
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

            try:
                await self._render_highlight_clip(trigger_utc, score)
            except Exception as exc:
                logger.error("Failed processing clip trigger (utc=%0.1f): %s", trigger_utc, exc)

    async def _render_highlight_clip(self, trigger_utc: float, score: float) -> Path | None:
        """Render, verify, transcribe, style, and save an extracted highlight clip."""
        # Step 1: Clock offset adjustment
        clock_offset = self.cfg["clock_sync"].get("offset_seconds", 5.0)
        video_target_ts = map_trigger_to_video_buffer(trigger_utc, clock_offset)

        pre_roll = float(self.cfg["clip"].get("pre_roll_s", 20))
        post_roll = float(self.cfg["clip"].get("post_roll_s", 10))

        # Wait briefly for post-roll segments to finish encoding into buffer
        await asyncio.sleep(post_roll + 2.0)

        # Step 2: Grab matching segments from rolling buffer
        segments = self.buffer.get_segments_span(
            target_utc=video_target_ts,
            pre_roll_s=pre_roll,
            post_roll_s=post_roll,
        )
        if not segments:
            logger.warning("No segments available in buffer for target %0.1f", video_target_ts)
            return None

        # Step 3: Extract & concatenate raw MP4 clip
        raw_clip = await asyncio.to_thread(
            self.clip_extractor.extract_from_segments,
            segments=segments,
            channel=self.channel,
            trigger_utc=trigger_utc,
            score=score,
        )
        if not raw_clip:
            return None

        final_clip = raw_clip

        # Step 4: Whisper AI Transcription with Hallucination Guards
        segments_data = await asyncio.to_thread(transcribe_clip, raw_clip, self.cfg)

        if segments_data:
            # Captions found! Burn-in subtitles
            try:
                out_cfg = self.cfg.get("output", {})
                if out_cfg.get("word_highlight_captions", False):
                    # Karaoke ASS format
                    ass_path = raw_clip.with_suffix(".ass")
                    words_to_ass(segments_data, ass_path, self.cfg)
                    burned_clip = raw_clip.with_name(raw_clip.stem + "_captioned.mp4")
                    final_clip = await asyncio.to_thread(
                        burn_subtitles_to_video, raw_clip, ass_path, burned_clip
                    )
                else:
                    # Clean standard SRT burn-in
                    srt_path = raw_clip.with_suffix(".srt")
                    generate_srt_file(segments_data, srt_path)
                    burned_clip = raw_clip.with_name(raw_clip.stem + "_captioned.mp4")
                    final_clip = await asyncio.to_thread(
                        burn_subtitles_to_video, raw_clip, srt_path, burned_clip
                    )
            except Exception as exc:
                logger.warning("Subtitle burn-in failed (%s). Shipping uncaptioned deliverable.", exc)
                final_clip = raw_clip
        else:
            # Uncaptioned deliverable fallback
            logger.info("Shipping clip uncaptioned: %s", raw_clip.name)

        # Step 5: Optional 9:16 vertical reframing for TikTok / Shorts
        if self.cfg.get("output", {}).get("vertical_reframe", False):
            vertical_clip = final_clip.with_name(final_clip.stem + "_9x16.mp4")
            try:
                final_clip = await asyncio.to_thread(
                    reframe_to_vertical, final_clip, vertical_clip, self.cfg
                )
            except Exception as exc:
                logger.error("Vertical 9:16 reframing failed: %s", exc)

        self.stats.clips_created += 1
        self.stats.last_clip_path = str(final_clip)
        logger.info("🎉 Deliverable clip ready: %s (Score: %.2f)", final_clip.name, score)

        # Step 6: Instant Telegram Notification with video attachment
        dt_str = datetime.fromtimestamp(trigger_utc, timezone.utc).strftime("%H:%M:%S UTC")
        await self._notify_telegram(
            f"🎮 **New GTA VI Live Highlight Clip!**\n\n"
            f"• **Channel:** `{self.channel}`\n"
            f"• **Z-Score Spike:** `{score:.2f}`\n"
            f"• **Trigger Time:** `{dt_str}`\n"
            f"• **Deliverable:** `{final_clip.name}`",
            video_path=final_clip,
        )

        return final_clip

    async def _notify_telegram(self, message: str, video_path: Path | None = None) -> None:
        """Send asynchronous Telegram alert to Mohd Ashfaq via FALTU notifier."""
        if not self.cfg.get("telegram", {}).get("enabled", True):
            return

        try:
            from app.services.notifier import notify_user
            await notify_user(message=message)

            if video_path and video_path.exists():
                from app.services.telegram_bot import send_video_to_admin
                await send_video_to_admin(video_path=video_path, caption=message)
        except Exception as exc:
            logger.debug("Telegram notification bypassed: %s", exc)

    def stop(self) -> None:
        """Stop all background workers, kill FFmpeg/Streamlink, and close connections."""
        if not self.is_running:
            return
        self.is_running = False
        self.stats.is_active = False

        if self._audio_worker:
            self._audio_worker.stop()

        if self._stream_proc:
            try:
                self._stream_proc.terminate()
            except Exception:
                pass
            self._stream_proc = None

        # FIX Bug#1 cleanup: also terminate the upstream Streamlink process
        if self._streamlink_proc:
            try:
                self._streamlink_proc.terminate()
            except Exception:
                pass
            self._streamlink_proc = None

        if self._main_task and not self._main_task.done():
            self._main_task.cancel()

        if self._clip_task and not self._clip_task.done():
            self._clip_task.cancel()

        # FIX Bug#4: asyncio.create_task() fails if the loop is already shutting down.
        # Schedule chat source close safely regardless of loop state.
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.create_task(self.chat_source.close())
            else:
                loop.run_until_complete(self.chat_source.close())
        except Exception:
            pass  # Best-effort — socket will be GC'd if loop is gone
        logger.info("LiveStreamSession stopped for #%s", self.channel)
