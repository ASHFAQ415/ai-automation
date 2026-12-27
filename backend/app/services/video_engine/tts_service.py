"""Video TTS Service.

Provides async neural text-to-speech synthesis using Microsoft Edge-TTS with
word-level timestamp extraction, SRT composition, and offline synthetic fallback.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import io
import logging
from pathlib import Path
import re
import struct
import tempfile
import wave
from typing import Any

import edge_tts
from edge_tts import SubMaker

logger = logging.getLogger("video_engine.tts")

DEFAULT_VOICE = "en-US-ChristopherNeural"
POPULAR_VOICES = {
    "en-us-male": "en-US-ChristopherNeural",
    "en-us-female": "en-US-JennyNeural",
    "en-gb-male": "en-GB-RyanNeural",
    "en-gb-female": "en-GB-SoniaNeural",
    "hi-in-male": "hi-IN-MadhurNeural",
    "hi-in-female": "hi-IN-SwaraNeural",
    "en-in-male": "en-IN-PrabhatNeural",
    "en-in-female": "en-IN-NeerjaNeural",
}


@dataclass
class WordCue:
    word: str
    start_sec: float
    end_sec: float


@dataclass
class PhraseCue:
    text: str
    start_sec: float
    end_sec: float


class VideoTTSService:
    """Zero-cost neural TTS generation with word/phrase timestamps."""

    def __init__(self, voice: str = DEFAULT_VOICE, rate: str = "+0%", pitch: str = "+0Hz"):
        self.voice = POPULAR_VOICES.get(voice.lower(), voice)
        self.rate = rate
        self.pitch = pitch

    async def synthesize(
        self,
        text: str,
        voice: str | None = None,
        rate: str | None = None,
        pitch: str | None = None,
        output_dir: Path | str | None = None,
    ) -> tuple[Path, list[PhraseCue], str]:
        """Synthesize text to audio MP3 and produce synchronized phrase-level SRT subtitles.

        Returns:
            (audio_path, phrase_cues, srt_content)
        """
        clean_text = self._clean_text(text)
        if not clean_text:
            raise ValueError("Cannot synthesize empty text.")

        active_voice = POPULAR_VOICES.get((voice or self.voice).lower(), (voice or self.voice))
        active_rate = rate or self.rate
        active_pitch = pitch or self.pitch

        out_path = Path(output_dir) if output_dir else Path(tempfile.gettempdir()) / "video_engine"
        out_path.mkdir(parents=True, exist_ok=True)
        timestamp_prefix = f"tts_{int(asyncio.get_event_loop().time() * 1000)}"
        audio_file = out_path / f"{timestamp_prefix}.mp3"
        srt_file = out_path / f"{timestamp_prefix}.srt"

        try:
            phrase_cues, srt_content = await asyncio.wait_for(
                self._synthesize_edge_tts(
                    clean_text, active_voice, active_rate, active_pitch, audio_file
                ),
                timeout=5.0,
            )
        except Exception as exc:
            logger.warning(
                "Edge-TTS synthesis failed or offline (%s). Using procedural speech fallback.",
                exc,
            )
            phrase_cues, srt_content = self._synthesize_procedural_fallback(clean_text, audio_file)

        # Write SRT file
        srt_file.write_text(srt_content, encoding="utf-8")
        logger.info("Synthesized audio to %s and subtitles to %s", audio_file, srt_file)
        return audio_file, phrase_cues, srt_content

    async def _synthesize_edge_tts(
        self,
        text: str,
        voice: str,
        rate: str,
        pitch: str,
        audio_file: Path,
    ) -> tuple[list[PhraseCue], str]:
        """Perform network synthesis via edge-tts."""
        communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
        sub_maker = SubMaker()
        word_cues: list[WordCue] = []

        with open(audio_file, "wb") as f:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    sub_maker.feed(chunk)
                    offset_us = chunk["offset"] / 10.0  # 100ns units to microseconds
                    duration_us = chunk["duration"] / 10.0
                    start_sec = offset_us / 1_000_000.0
                    end_sec = (offset_us + duration_us) / 1_000_000.0
                    word = chunk["text"]
                    word_cues.append(WordCue(word=word, start_sec=start_sec, end_sec=end_sec))

        # Group words into viral Reels/Shorts subtitle phrases (approx 3 to 6 words)
        phrase_cues = self._group_words_to_phrases(word_cues, fallback_text=text)
        srt_content = self._build_srt(phrase_cues)
        return phrase_cues, srt_content

    def _synthesize_procedural_fallback(
        self,
        text: str,
        audio_file: Path,
    ) -> tuple[list[PhraseCue], str]:
        """Offline synthetic audio generator (produces valid silent/soft tone WAV renamed as MP3)."""
        words = text.split()
        words_per_sec = 2.8  # Average spoken words per second
        total_duration = max(1.5, len(words) / words_per_sec)

        # Generate a soft ambient 44.1kHz mono WAV
        sample_rate = 44100
        num_samples = int(sample_rate * total_duration)
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, "wb") as wav_out:
            wav_out.setnchannels(1)
            wav_out.setsampwidth(2)
            wav_out.setframerate(sample_rate)
            # Create quiet soft tone
            frames = bytearray(num_samples * 2)
            for i in range(num_samples):
                val = int(200.0 * (i % 100) / 100.0)
                struct.pack_into("<h", frames, i * 2, val)
            wav_out.writeframes(frames)

        audio_file.write_bytes(wav_buffer.getvalue())

        # Create timed cues
        word_cues: list[WordCue] = []
        cur_time = 0.0
        word_dur = total_duration / max(1, len(words))
        for w in words:
            word_cues.append(WordCue(word=w, start_sec=cur_time, end_sec=cur_time + word_dur))
            cur_time += word_dur

        phrase_cues = self._group_words_to_phrases(word_cues, fallback_text=text)
        srt_content = self._build_srt(phrase_cues)
        return phrase_cues, srt_content

    def _group_words_to_phrases(
        self, word_cues: list[WordCue], fallback_text: str, words_per_chunk: int = 5
    ) -> list[PhraseCue]:
        """Group word timestamps into punchy, readable phrases for video captions."""
        if not word_cues:
            words = fallback_text.split()
            dur_per_word = 0.35
            return [
                PhraseCue(
                    text=" ".join(words[i : i + words_per_chunk]),
                    start_sec=i * dur_per_word,
                    end_sec=min((i + words_per_chunk) * dur_per_word, len(words) * dur_per_word),
                )
                for i in range(0, len(words), words_per_chunk)
            ]

        phrases: list[PhraseCue] = []
        cur_words: list[str] = []
        start_sec = word_cues[0].start_sec

        for i, cue in enumerate(word_cues):
            cur_words.append(cue.word)
            # Split if phrase reaches target length or ends with sentence punctuation
            has_punct = cue.word.endswith((".", "!", "?", ",", ";", ":", "—", "-"))
            if len(cur_words) >= words_per_chunk or has_punct or i == len(word_cues) - 1:
                phrases.append(
                    PhraseCue(
                        text=" ".join(cur_words),
                        start_sec=start_sec,
                        end_sec=cue.end_sec,
                    )
                )
                cur_words = []
                if i + 1 < len(word_cues):
                    start_sec = word_cues[i + 1].start_sec

        if cur_words:
            phrases.append(
                PhraseCue(
                    text=" ".join(cur_words),
                    start_sec=start_sec,
                    end_sec=word_cues[-1].end_sec,
                )
            )

        return phrases

    def _build_srt(self, phrases: list[PhraseCue]) -> str:
        """Compose SRT standard format string."""
        lines = []
        for idx, phrase in enumerate(phrases, start=1):
            s_hours, s_rem = divmod(phrase.start_sec, 3600)
            s_mins, s_secs = divmod(s_rem, 60)
            s_milli = int((s_secs - int(s_secs)) * 1000)

            e_hours, e_rem = divmod(phrase.end_sec, 3600)
            e_mins, e_secs = divmod(e_rem, 60)
            e_milli = int((e_secs - int(e_secs)) * 1000)

            start_str = f"{int(s_hours):02d}:{int(s_mins):02d}:{int(s_secs):02d},{s_milli:03d}"
            end_str = f"{int(e_hours):02d}:{int(e_mins):02d}:{int(e_secs):02d},{e_milli:03d}"

            lines.append(f"{idx}\n{start_str} --> {end_str}\n{phrase.text}\n")

        return "\n".join(lines)

    def _clean_text(self, text: str) -> str:
        """Strip markdown, pause tags, and clean whitespace."""
        cleaned = re.sub(r"\[pause:[^\]]+\]", "", text)
        cleaned = re.sub(r"[*_`#~]", "", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned
