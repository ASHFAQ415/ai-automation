"""Video Material Service.

Fetches stock footage or generates procedural aesthetic background video clips
in vertical 9:16 (1080x1920) format for reels and shorts.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
import random
import tempfile
from typing import Any

import httpx
import numpy as np
from PIL import Image, ImageDraw

logger = logging.getLogger("video_engine.materials")


class MaterialService:
    """Provides video background footage from local storage, Pexels API, or procedural generator."""

    def __init__(self, pexels_api_key: str | None = None, cache_dir: Path | str | None = None):
        self.pexels_api_key = pexels_api_key or os.getenv("PEXELS_API_KEY", "")
        self.cache_dir = Path(cache_dir) if cache_dir else Path(tempfile.gettempdir()) / "video_engine" / "materials"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    async def get_materials(
        self,
        keywords: list[str],
        target_duration: float = 15.0,
        width: int = 1080,
        height: int = 1920,
    ) -> list[Path]:
        """Fetch or synthesize background clips totaling at least target_duration."""
        clips: list[Path] = []

        # 1. Search local clips cache or assets folder
        local_assets_dir = Path("assets/video_materials")
        if local_assets_dir.exists():
            for f in local_assets_dir.glob("*.mp4"):
                clips.append(f)

        # 2. Try Pexels stock video API if key is configured
        if not clips and self.pexels_api_key:
            for kw in keywords[:2]:
                fetched = await self._fetch_pexels_video(kw)
                if fetched:
                    clips.append(fetched)
                    if len(clips) >= 3:
                        break

        # 3. If no clips retrieved, generate procedural aesthetic background clips
        if not clips:
            logger.info("Generating procedural background visuals for video duration %.1fs", target_duration)
            clip_path = self.generate_procedural_background(
                duration=max(5.0, target_duration),
                width=width,
                height=height,
                style=keywords[0] if keywords else "cyberpunk",
            )
            clips.append(clip_path)

        return clips

    async def _fetch_pexels_video(self, keyword: str) -> Path | None:
        """Download vertical HD video from Pexels."""
        url = "https://api.pexels.com/videos/search"
        headers = {"Authorization": self.pexels_api_key}
        params = {"query": keyword, "orientation": "portrait", "per_page": 3}

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.get(url, headers=headers, params=params)
                if resp.status_code != 200:
                    return None
                data = resp.json()
                videos = data.get("videos", [])
                if not videos:
                    return None

                video_files = videos[0].get("video_files", [])
                # Find portrait 1080x1920 or highest res
                best_file = None
                for vf in video_files:
                    if vf.get("width", 0) <= vf.get("height", 0):
                        best_file = vf
                        break
                if not best_file and video_files:
                    best_file = video_files[0]

                if not best_file or not best_file.get("link"):
                    return None

                video_url = best_file["link"]
                video_id = videos[0].get("id", random.randint(1000, 9999))
                out_file = self.cache_dir / f"pexels_{video_id}.mp4"

                if out_file.exists() and out_file.stat().st_size > 0:
                    return out_file

                # Stream download
                dl_resp = await client.get(video_url)
                if dl_resp.status_code == 200:
                    out_file.write_bytes(dl_resp.content)
                    return out_file
        except Exception as exc:
            logger.warning("Pexels fetch failed for '%s': %s", keyword, exc)
            return None

        return None

    def generate_procedural_background(
        self,
        duration: float = 10.0,
        width: int = 1080,
        height: int = 1920,
        fps: int = 24,
        style: str = "cyberpunk",
    ) -> Path:
        """Procedurally create high-definition 9:16 video background loop without network."""
        from moviepy import ImageClip

        out_file = self.cache_dir / f"procedural_{int(duration)}s_{random.randint(100, 999)}.mp4"

        # Theme color palettes
        if "nature" in style.lower() or "calm" in style.lower():
            color_top = (15, 32, 39)
            color_bot = (44, 83, 100)
            accent = (79, 172, 254)
        elif "finance" in style.lower() or "money" in style.lower():
            color_top = (10, 25, 20)
            color_bot = (5, 60, 45)
            accent = (0, 242, 96)
        else:
            # Cyberpunk / Tech dark violet & neon cyan
            color_top = (15, 12, 41)
            color_bot = (48, 43, 99)
            accent = (168, 85, 247)

        # Generate sleek aesthetic gradient image with Pillow
        img = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(img)

        # Draw vertical gradient
        for y in range(height):
            ratio = y / height
            r = int(color_top[0] * (1 - ratio) + color_bot[0] * ratio)
            g = int(color_top[1] * (1 - ratio) + color_bot[1] * ratio)
            b = int(color_top[2] * (1 - ratio) + color_bot[2] * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        # Add soft central aesthetic glow
        center_x, center_y = width // 2, int(height * 0.45)
        glow_radius = 420
        glow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow_layer)
        for r_step in range(glow_radius, 0, -15):
            alpha = int(55 * (1 - r_step / glow_radius))
            fill_col = (accent[0], accent[1], accent[2], alpha)
            glow_draw.ellipse(
                [center_x - r_step, center_y - r_step, center_x + r_step, center_y + r_step],
                fill=fill_col,
            )
        img.paste(glow_layer, (0, 0), glow_layer)

        bg_img_path = self.cache_dir / f"bg_{random.randint(100, 999)}.png"
        img.save(bg_img_path)

        # Fast MoviePy ImageClip render
        clip = ImageClip(str(bg_img_path)).with_duration(duration)
        clip.write_videofile(
            str(out_file),
            fps=fps,
            codec="libx264",
            preset="ultrafast",
            audio=False,
            logger=None,
        )
        clip.close()
        bg_img_path.unlink(missing_ok=True)
        return out_file
