"""Anime Studio Service Package for FALTU.

Integrates:
- 3D Anime Scene Non-Photorealistic (NPR) cel-shading & camera framing
- Blender Video Sequence Editor (VSE) voice strip integration
- Coqui XTTS v2 Zero-shot multilingual voice cloning with precomputed latents
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("anime_studio")

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parents[2]
ASSETS_3D_DIR = PROJECT_ROOT / "backend" / "assets" / "3d"
ASSETS_VOICE_DIR = PROJECT_ROOT / "backend" / "assets" / "voice" / "samples"

