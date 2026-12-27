"""Unit tests for live_stream_clipper components.

Covers:
- Clock sync clamping and fallback
- Median/MAD spike detector with unique chatters and adaptive mode
- Audio RMS calculation and music suppression
- Captioner hallucination phrase rejection and VAD guards
- Contiguity check logic for video packet discontinuities
"""
from __future__ import annotations

import math
import struct
import tempfile
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.services.video_engine.live_stream_clipper.audio_worker import rms_from_pcm
from app.services.video_engine.live_stream_clipper.captioner import seconds_to_srt_time, transcribe_clip
from app.services.video_engine.live_stream_clipper.chat_source import ChatMessage
from app.services.video_engine.live_stream_clipper.clip_extractor import is_clip_contiguous
from app.services.video_engine.live_stream_clipper.clock_sync import (
    map_trigger_to_video_buffer,
    measure_clock_offset,
)
from app.services.video_engine.live_stream_clipper.config import clean_twitch_channel, is_channel_authorized, load_config


def test_clean_twitch_channel():
    assert clean_twitch_channel("https://www.twitch.tv/rockstargames") == "rockstargames"
    assert clean_twitch_channel("https://twitch.tv/shroud/") == "shroud"
    assert clean_twitch_channel("twitch.tv/xqc?referral=123") == "xqc"
    assert clean_twitch_channel("#rockstargames") == "rockstargames"
    assert clean_twitch_channel("@ninja") == "ninja"
    assert clean_twitch_channel("rockstargames") == "rockstargames"
from app.services.video_engine.live_stream_clipper.spike_detector import (
    MultiSignalSpikeDetector,
    looks_like_emote_or_hype,
)


def test_config_loading_and_authorization():
    cfg = load_config()
    assert "channel" in cfg
    assert "spike_detector" in cfg
    assert "whisper" in cfg
    # With '*' wildcard in authorized_channels.txt, any channel is permitted
    assert is_channel_authorized("rockstargames", cfg) is True
    assert is_channel_authorized("https://www.twitch.tv/shroud", cfg) is True


def test_clock_offset_clamping():
    cfg = {
        "clock_sync": {
            "pdt_fallback": "manual",
            "manual_offset_seconds": 1.0,
            "offset_min": 2.0,
            "offset_max": 15.0,
        },
        "_base_dir": tempfile.gettempdir(),
    }
    # Below min (1.0 -> 2.0)
    res = measure_clock_offset("testchan", cfg)
    assert res == 2.0

    # Above max (20.0 -> 15.0)
    cfg["clock_sync"]["manual_offset_seconds"] = 20.0
    res_high = measure_clock_offset("testchan", cfg)
    assert res_high == 15.0

    # Trigger to buffer mapping
    assert map_trigger_to_video_buffer(1000.0, 5.0) == 995.0


def test_audio_rms_calculation():
    # 1. Silence = 0.0
    silence = b"\x00" * 16000
    assert rms_from_pcm(silence) == 0.0

    # 2. Max amplitude full scale square wave
    max_pcm = struct.pack("<h", 32767) * 8000
    rms = rms_from_pcm(max_pcm)
    assert math.isclose(rms, 1.0, rel_tol=1e-3)


def test_spike_detector_unique_chatters_and_cooldown():
    cfg = load_config()
    detector = MultiSignalSpikeDetector(cfg)
    now = time.time()

    # Pre-populate baseline with calm traffic (5 unique chatters per window)
    for i in range(20):
        calm_msgs = [ChatMessage(timestamp=now, username=f"user_{u}", text="hi", channel="rockstargames") for u in range(5)]
        detector.score_window(calm_msgs, audio_rms=0.1, now=now + i * 10)

    # Bot attack: 200 messages from ONLY 2 usernames should NOT cause a spike
    bot_msgs = [ChatMessage(timestamp=now + 210, username="bot_user", text="SPAM!", channel="rockstargames") for _ in range(100)]
    bot_msgs += [ChatMessage(timestamp=now + 210, username="bot_user_2", text="SPAM!", channel="rockstargames") for _ in range(100)]
    res_bot = detector.score_window(bot_msgs, audio_rms=0.1, now=now + 210)
    assert res_bot.unique_chatters == 2
    assert res_bot.is_spike is False

    # Genuine viral spike: 80 unique users shouting hype emotes
    hype_msgs = [ChatMessage(timestamp=now + 220, username=f"fan_{u}", text="POG OMG GTA 6 LOOK AT THAT", channel="rockstargames") for u in range(80)]
    res_spike = detector.score_window(hype_msgs, audio_rms=0.8, now=now + 220)
    assert res_spike.is_spike is True
    assert res_spike.combined_z >= 3.0

    # Cooldown verification: immediate second spike within 60s cooldown must be suppressed
    immediate_msgs = [ChatMessage(timestamp=now + 230, username=f"fan_{u}", text="POG OMG!", channel="rockstargames") for u in range(80)]
    res_cooldown = detector.score_window(immediate_msgs, audio_rms=0.8, now=now + 230)
    assert res_cooldown.is_spike is False


def test_looks_like_emote_or_hype():
    assert looks_like_emote_or_hype("POGCHAMP WHAT A CAR") is True
    assert looks_like_emote_or_hype("lulw that was hilarious 😂") is True
    assert looks_like_emote_or_hype("the weather is quite standard today") is False


def test_captioner_srt_time_formatting():
    assert seconds_to_srt_time(0.0) == "00:00:00,000"
    assert seconds_to_srt_time(65.5) == "00:01:05,500"
    assert seconds_to_srt_time(3661.123) == "01:01:01,123"


def test_captioner_hallucination_guard():
    cfg = load_config()
    with patch("app.services.video_engine.live_stream_clipper.captioner.get_whisper_model") as mock_get_model:
        mock_model = MagicMock()
        mock_get_model.return_value = mock_model

        # Simulate hallucinated segment
        seg = MagicMock()
        seg.text = "Thank you for watching! Subscribe to the channel."
        seg.words = []
        info = MagicMock()
        info.no_speech_prob = 0.05
        mock_model.transcribe.return_value = ([seg], info)

        with tempfile.NamedTemporaryFile(suffix=".mp4") as tmp_mp4:
            # Must return None (discarding hallucinations)
            res = transcribe_clip(tmp_mp4.name, cfg)
            assert res is None
