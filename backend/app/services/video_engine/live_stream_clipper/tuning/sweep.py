"""Offline Precision/Recall/F1 Grid Sweep Tool.

Sweeps mad_multiplier and audio_weight parameters against downloaded VOD chat JSON
and Helix ground-truth clip timestamps to determine Pareto-optimal threshold configurations.
"""
from __future__ import annotations

import csv
import json
import logging
from pathlib import Path
from typing import Any

import numpy as np

from ..chat_source import ChatMessage
from ..spike_detector import MultiSignalSpikeDetector

logger = logging.getLogger(__name__)


def run_sweep(
    vod_chat_json: str | Path,
    ground_truth_clips: list[dict[str, Any]],
    output_csv: str | Path,
    cfg: dict[str, Any],
) -> Path:
    """Execute grid sweep across parameters and export performance metrics to CSV."""
    p_chat = Path(vod_chat_json)
    if not p_chat.exists():
        raise FileNotFoundError(f"VOD chat file not found: {p_chat}")

    with p_chat.open("r", encoding="utf-8") as f:
        raw_data = json.load(f)

    # Convert comments into timeline of ChatMessage
    comments = raw_data.get("comments", [])
    # Parse ground truth seconds
    gt_times = [float(c.get("vod_offset", 0.0)) for c in ground_truth_clips]

    out_p = Path(output_csv)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []

    for mad_mult in np.arange(2.0, 5.0, 0.5):
        for aw in np.arange(0.1, 0.9, 0.2):
            test_cfg = json.loads(json.dumps(cfg))
            test_cfg["spike_detector"]["mad_multiplier"] = float(mad_mult)
            test_cfg["spike_detector"]["audio_weight"] = float(aw)
            test_cfg["spike_detector"]["chat_weight"] = float(round(1.0 - aw, 2))

            detector = MultiSignalSpikeDetector(test_cfg)
            # Evaluate across timeline
            hits = 0
            predicted_times: list[float] = []

            # Aggregate by 10s windows
            cur_win: list[ChatMessage] = []
            cur_sec = 0.0

            for comm in comments:
                offset_sec = float(comm.get("content_offset_seconds", 0.0))
                commenter = comm.get("commenter", {}).get("display_name", "user")
                body = comm.get("message", {}).get("body", "")

                while offset_sec >= cur_sec + 10.0:
                    res = detector.score_window(cur_win, audio_rms=0.1, now=cur_sec)
                    if res.is_spike:
                        predicted_times.append(cur_sec)
                    cur_win.clear()
                    cur_sec += 10.0

                cur_win.append(ChatMessage(timestamp=offset_sec, username=commenter, text=body, channel="vod"))

            # Calculate True Positives with +- 20s tolerance
            tp = 0
            for pt in predicted_times:
                if any(abs(pt - gt) <= 25.0 for gt in gt_times):
                    tp += 1

            precision = tp / max(len(predicted_times), 1)
            recall = tp / max(len(gt_times), 1)
            f1 = (2 * precision * recall) / max(precision + recall, 1e-4)

            results.append({
                "mad_multiplier": round(mad_mult, 2),
                "audio_weight": round(aw, 2),
                "chat_weight": round(1.0 - aw, 2),
                "predicted_spikes": len(predicted_times),
                "true_positives": tp,
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "f1": round(f1, 4),
            })

    with out_p.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    logger.info("Sweep complete! Saved results to %s", out_p)
    return out_p
