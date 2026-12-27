"""Audio RMS Energy Background Worker.

Reads real-time raw PCM audio stream from FFmpeg pipe, computes RMS energy for
10-second windows, implements music/constant-noise suppression, and feeds into
the SpikeDetector.
"""
from __future__ import annotations

import logging
import math
import struct
import threading
from collections import deque
from typing import Any

logger = logging.getLogger(__name__)


def rms_from_pcm(buf: bytes) -> float:
    """Compute normalized RMS energy from signed 16-bit little-endian mono PCM bytes.

    Normalized to range [0.0, 1.0].
    """
    n = len(buf) // 2
    if n == 0:
        return 0.0
    # unpack signed 16-bit integers
    samples = struct.unpack(f"<{n}h", buf[: n * 2])
    rms_raw = math.sqrt(sum(s * s for s in samples) / n)
    # 32768 is full-scale for signed 16-bit
    return min(1.0, rms_raw / 32768.0)


class AudioRMSWorker(threading.Thread):
    """Background worker continuously pulling from an FFmpeg PCM stdout stream."""

    def __init__(self, pipe_stream: Any, rms_queue: deque[tuple[int, float]], cfg: dict[str, Any]):
        super().__init__(daemon=True, name="AudioRMSWorker")
        self.pipe = pipe_stream
        self.rms_queue = rms_queue
        audio_cfg = cfg.get("audio", {})
        self.sample_rate: int = int(audio_cfg.get("sample_rate", 8000))
        self.window_s: int = int(audio_cfg.get("window_s", 10))
        self.music_thresh: float = float(audio_cfg.get("music_suppress_threshold", 0.90))
        self.music_dur_s: int = int(audio_cfg.get("music_suppress_duration_s", 30))

        # 16-bit mono = 2 bytes per sample
        self.window_bytes = self.sample_rate * 2 * self.window_s
        self.running = True
        self._high_count = 0

    def run(self) -> None:
        logger.info("Audio RMS worker started (window=%ds, rate=%dHz)", self.window_s, self.sample_rate)
        window_idx = 0

        while self.running and self.pipe:
            try:
                buf = b""
                # Read until exactly window_bytes or EOF
                while len(buf) < self.window_bytes and self.running:
                    chunk = self.pipe.read(self.window_bytes - len(buf))
                    if not chunk:
                        break
                    buf += chunk

                if not buf:
                    break

                rms = rms_from_pcm(buf)

                # Music / sustained blast suppression heuristic:
                # If audio is maxed out constantly for 3+ windows, it's soundtrack music or static
                if rms > self.music_thresh:
                    self._high_count += 1
                else:
                    self._high_count = 0

                dur_windows = max(1, self.music_dur_s // self.window_s)
                if self._high_count >= dur_windows:
                    rms = 0.0  # zero-out signal contribution so constant music doesn't trigger false clips

                self.rms_queue.append((window_idx, round(rms, 4)))
                window_idx += 1
            except Exception as exc:
                if self.running:
                    logger.debug("Audio RMS pipe read error: %s", exc)
                break

        logger.info("Audio RMS worker finished.")

    def stop(self) -> None:
        self.running = False
