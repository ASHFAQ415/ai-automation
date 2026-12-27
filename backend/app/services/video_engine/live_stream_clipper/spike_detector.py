"""Multi-Signal Spike Detector.

Evaluates 10-second chat windows fused with audio RMS energy.
Uses Median/MAD (Median Absolute Deviation) baseline calculation to resist outlier skewing.
De-duplicates chat messages by unique usernames to combat copypasta and bots.
Supports adaptive mode on saturated large channels (transitioning to emote/entropy ratio).
"""
from __future__ import annotations

import logging
import re
from collections import deque
from dataclasses import dataclass
from typing import Any, NamedTuple

import numpy as np

from .chat_source import ChatMessage

logger = logging.getLogger(__name__)

COMMON_EMOTE_TOKENS = {
    # Classic Twitch emotes
    "lul", "lulw", "pog", "pogchamp", "kekw", "omegalul", "monkas",
    "pausechamp", "hyperpogchamp", "ez", "clap", "pepelaugh", "xdd",
    # W/L community (Kai Cenat, iShowSpeed, Adin) slang
    "w", "l", "ww", "www", "wwww", "ll", "lll", "llll",
    "wtf", "wtff", "wtfff", "omg", "omfg", "bro", "broo", "brooo",
    "nah", "nahh", "nahhh", "yoo", "yooo", "yoooo", "yo", "ayoo",
    "clip", "clipit", "clipped", "clipper", "dead", "deadass", "skull",
    "cooked", "cooking", "crazy", "gta", "noooo", "sheesh", "rip",
    "holy", "what", "whatt", "whattt", "whaaat", "gg", "aintnoway",
    "chill", "damn", "fr", "frfr", "ong", "cap", "nocap", "goat",
}

HYPE_EMOJIS = {"💀", "😭", "🔥", "🗣", "🚨", "🤯", "😂", "😱", "🧢", "🐐", "👀", "🤡", "💯"}


def looks_like_emote_or_hype(text: str) -> bool:
    """True if text is predominantly emotes, hype words, W/L spam, or shout caps."""
    clean = text.strip()
    if not clean:
        return False

    # 1. Direct emoji hits
    if any(e in clean for e in HYPE_EMOJIS):
        return True

    # 2. W or L or punctuation bursts: e.g. "WWWW", "LLLL", "????", "!!!!"
    if re.fullmatch(r"[wW]+", clean) or re.fullmatch(r"[lL]+", clean) or re.fullmatch(r"[?!]+", clean):
        return True

    # 3. All caps short exclamation (e.g. "W", "L", "WTF", "BRO", "OMG", "NAH", "WHAT", "NO WAY")
    if clean.isupper() and len(clean) >= 1:
        return True

    words = [w.lower().strip("!?.,") for w in clean.split()]
    if not words:
        return False

    hits = sum(1 for w in words if w in COMMON_EMOTE_TOKENS or re.fullmatch(r"w+", w) or re.fullmatch(r"l+", w))
    return (hits / len(words)) >= 0.35


class SpikeResult(NamedTuple):
    combined_z: float
    is_spike: bool
    chat_z: float
    audio_z: float
    unique_chatters: int
    mode: str


class MultiSignalSpikeDetector:
    """Detects viral live stream highlight spikes using statistics over rolling windows."""

    def __init__(self, cfg: dict[str, Any]):
        sd = cfg.get("spike_detector", {})
        self.window_s: int = int(sd.get("window_s", 10))
        self.history_windows: int = int(sd.get("history_windows", 30))
        self.mad_multiplier: float = float(sd.get("mad_multiplier", 3.0))
        self.min_messages: int = int(sd.get("minimum_messages", 5))
        self.min_increase: float = float(sd.get("minimum_increase", 2.0))
        self.cooldown_s: float = float(sd.get("cooldown_s", 60.0))
        self.chat_weight: float = float(sd.get("chat_weight", 0.70))
        self.audio_weight: float = float(sd.get("audio_weight", 0.30))
        self.adaptive_thresh: int = int(sd.get("adaptive_chatters_threshold", 350))
        self.adaptive_chat_weight: float = float(sd.get("adaptive_chat_weight", 0.40))
        self.adaptive_audio_weight: float = float(sd.get("adaptive_audio_weight", 0.60))
        # FIX Bug#6: adaptive baseline was hardcoded at 30%/10% — now read from cfg
        # so high-spam channels (iShowSpeed etc.) can be tuned independently.
        self.adaptive_hype_baseline: float = float(sd.get("adaptive_hype_baseline", 0.30))
        self.adaptive_hype_sigma: float = float(sd.get("adaptive_hype_sigma", 0.10))

        self.chat_history: deque[float] = deque(maxlen=self.history_windows)
        self.audio_history: deque[float] = deque(maxlen=self.history_windows)
        self.spike_mask: deque[bool] = deque(maxlen=self.history_windows)
        self.last_spike_ts: float = 0.0

    def _mad_baseline(self, history: deque[float], mask: deque[bool]) -> tuple[float, float]:
        """Compute median and scaled MAD excluding previous spike windows to avoid contamination."""
        clean = [v for v, s in zip(history, mask) if not s]
        if len(clean) < 3:
            clean = list(history) if history else [0.0]

        median_val = float(np.median(clean))
        mad_val = float(np.median([abs(v - median_val) for v in clean]))
        # 1.4826 consistency factor ensures MAD aligns with normal standard deviation
        mad_scaled = max(mad_val * 1.4826, 1e-4)
        return median_val, mad_scaled

    def score_window(
        self,
        window_msgs: list[ChatMessage],
        audio_rms: float,
        now: float,
    ) -> SpikeResult:
        """Evaluate a 10s chat slice and concurrent audio RMS against the rolling baseline."""
        # De-duplicate raw bot messages/copypasta by counting unique user authors
        unique_chatters = len({m.username.lower() for m in window_msgs})

        self.chat_history.append(float(unique_chatters))
        self.audio_history.append(float(audio_rms))

        chat_median, chat_mad = self._mad_baseline(self.chat_history, self.spike_mask)
        audio_median, audio_mad = self._mad_baseline(self.audio_history, self.spike_mask)

        chat_z = (unique_chatters - chat_median) / chat_mad
        audio_z = (audio_rms - audio_median) / audio_mad

        mode = "normal"
        # Check if chat is saturated (e.g. 100k+ viewer stream where count flatlines at ceiling)
        if unique_chatters >= self.adaptive_thresh:
            mode = "adaptive"
            cw = self.adaptive_chat_weight
            aw = self.adaptive_audio_weight
            # Measure ratio of hype/emotes in saturated chat
            hype_count = sum(1 for m in window_msgs if looks_like_emote_or_hype(m.text))
            ratio = hype_count / max(len(window_msgs), 1)
            # FIX Bug#6: use configurable baseline instead of hardcoded 30%/10%
            chat_z = (ratio - self.adaptive_hype_baseline) / self.adaptive_hype_sigma
        else:
            cw = self.chat_weight
            aw = self.audio_weight

        combined_z = (cw * chat_z) + (aw * audio_z)

        # Invariant guards & multi-condition spike trigger
        hard_increase = unique_chatters >= (self.min_increase * max(chat_median, 1.0))
        in_cooldown = (now - self.last_spike_ts) < self.cooldown_s

        # Spike triggers on ANY of these high-confidence signals:
        # 1. Medium/normal stream: chatters doubled and combined_z crosses threshold
        # 2. Saturated stream (Kai Cenat/Speed): mode is adaptive and combined_z >= mad_multiplier
        # 3. High chatter volume (>=35 chatters): combined_z crosses threshold regardless of hard_increase
        # 4. Pure audio explosion: streamer screaming / loud desk slam (audio_z >= 2.5)
        # 5. Overwhelming hype/W wave: chat_z >= 2.0 in adaptive mode
        is_spike = bool(
            not in_cooldown
            and unique_chatters >= self.min_messages
            and (
                (hard_increase and combined_z >= self.mad_multiplier)
                or (mode == "adaptive" and combined_z >= self.mad_multiplier)
                or (unique_chatters >= 35 and combined_z >= (self.mad_multiplier * 0.90))
                or (audio_z >= 2.5 and unique_chatters >= 10)
                or (mode == "adaptive" and chat_z >= 2.0)
            )
        )

        self.spike_mask.append(is_spike)
        if is_spike:
            self.last_spike_ts = now
            logger.info(
                "🔥 HIGHLIGHT SPIKE DETECTED! combined_z=%.2f (chat_z=%.2f, audio_z=%.2f) chatters=%d mode=%s",
                combined_z, chat_z, audio_z, unique_chatters, mode
            )
        else:
            logger.debug(
                "Window evaluated: combined_z=%.2f (chat_z=%.2f, audio_z=%.2f) chatters=%d mode=%s",
                combined_z, chat_z, audio_z, unique_chatters, mode
            )

        return SpikeResult(
            combined_z=round(combined_z, 2),
            is_spike=is_spike,
            chat_z=round(chat_z, 2),
            audio_z=round(audio_z, 2),
            unique_chatters=unique_chatters,
            mode=mode,
        )
