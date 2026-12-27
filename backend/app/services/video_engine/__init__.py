"""Autonomous Video Generation and Clipping Engine.

Inspired by MoneyPrinterTurbo, providing zero-cost neural TTS (Edge-TTS),
subtitles alignment and burning, B-roll material fetching, procedural backgrounds,
audio ducking, and vertical 9:16 Shorts/Reels composition.
"""
from app.services.video_engine.tts_service import VideoTTSService, PhraseCue, WordCue
from app.services.video_engine.subtitles import SubtitleGenerator
from app.services.video_engine.material_service import MaterialService
from app.services.video_engine.composer import VideoComposer
from app.services.video_engine.clipper import VideoClipper

__all__ = [
    "VideoTTSService",
    "PhraseCue",
    "WordCue",
    "SubtitleGenerator",
    "MaterialService",
    "VideoComposer",
    "VideoClipper",
]
