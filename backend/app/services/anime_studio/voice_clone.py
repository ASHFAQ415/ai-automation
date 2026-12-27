"""
Zero-shot Voice Cloning engine using Coqui XTTS v2 for Anime characters.

Features:
- Lazy singleton model initialization with caching.
- Direct reuse of cached local XTTS v2 weights (~1.8 GB).
- Native Windows support: PyTorch 2.6+ unpickle fix and torchaudio soundfile patching.
- Precomputed speaker latents (.pt) support for instant synthesis.
- Multi-language support: English ('en'), Japanese ('ja'), and 15+ others.
- Fine-tunable generation parameters (pitch dynamics, speed, temperature, clarity).
"""
from __future__ import annotations

import io
import logging
import os
from pathlib import Path
from threading import Lock
from typing import Optional, Union

logger = logging.getLogger("anime.voice.voice_clone")

# Root directory of the anime project
ANIME_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ANIME_ROOT / "models" / "tts"
SAMPLES_DIR = ANIME_ROOT / "voice" / "samples"
DEFAULT_FEMALE_REF = SAMPLES_DIR / "female" / "female_voice.wav"
DEFAULT_FEMALE_LATENTS = SAMPLES_DIR / "female" / "female_latents.pt"

# Singleton instance & thread lock
_tts_instance = None
_tts_lock = Lock()
_latents_cache: dict[str, dict] = {}


def _apply_runtime_patches() -> None:
    """Apply essential compatibility patches for Windows, PyTorch 2.6+, and torchaudio."""
    # Point Coqui TTS directly to anime/models/tts if present
    if MODELS_DIR.exists():
        os.environ["COQUI_TTS_HOME"] = str(MODELS_DIR)

    # Agree to Coqui CPML terms
    os.environ["COQUI_TOS_AGREED"] = "1"
    os.environ["COQUI_TTS_AGREED"] = "1"

    # PyTorch 2.6+ changed torch.load default to weights_only=True which breaks
    # Coqui XTTS config unpickling. Patch torch.load to default weights_only=False.
    try:
        import torch
        _orig_load = torch.load

        def _patched_load(*args, **kwargs):
            if "weights_only" not in kwargs:
                kwargs["weights_only"] = False
            return _orig_load(*args, **kwargs)

        torch.load = _patched_load
    except Exception as exc:
        logger.debug("Could not patch torch.load: %s", exc)

    # torchaudio 2.5+ attempts torchcodec backend which may fail on Windows.
    # Fallback cleanly to soundfile.
    try:
        import soundfile as sf
        import torch
        import torchaudio

        _orig_audio_load = torchaudio.load

        def _patched_audio_load(filepath, *args, **kwargs):
            try:
                data, sr = sf.read(str(filepath), dtype="float32")
                t = torch.from_numpy(data)
                if t.ndim == 1:
                    t = t.unsqueeze(0)
                else:
                    t = t.t()
                return t, sr
            except Exception:
                return _orig_audio_load(filepath, *args, **kwargs)

        torchaudio.load = _patched_audio_load
    except Exception as exc:
        logger.debug("Could not patch torchaudio.load: %s", exc)


def get_tts_engine(use_gpu: Optional[bool] = None):
    """
    Return the singleton Coqui XTTS v2 model instance.
    Loads lazily on first access.
    """
    global _tts_instance
    if _tts_instance is not None:
        return _tts_instance

    with _tts_lock:
        if _tts_instance is not None:
            return _tts_instance

        _apply_runtime_patches()

        try:
            from TTS.api import TTS
        except ImportError:
            logger.error(
                "Coqui TTS is not installed in the active environment. "
                "Ensure you run with the configured Python venv (pip install TTS)."
            )
            return None

        logger.info("Initializing Coqui XTTS v2 voice cloning model...")
        try:
            tts = TTS(
                model_name="tts_models/multilingual/multi-dataset/xtts_v2",
                progress_bar=False,
            )

            # Determine GPU vs CPU
            import torch
            should_use_gpu = (
                use_gpu if use_gpu is not None
                else (os.environ.get("ANIME_TTS_GPU", "0").strip() == "1" or torch.cuda.is_available())
            )

            if should_use_gpu and torch.cuda.is_available():
                try:
                    tts.to("cuda")
                    logger.info("Coqui XTTS v2 successfully placed on GPU (CUDA).")
                except Exception as e:
                    logger.warning("Failed to place model on CUDA: %s. Using CPU.", e)
            else:
                logger.info("Coqui XTTS v2 running on CPU.")

            _tts_instance = tts
            return _tts_instance
        except Exception as exc:
            logger.error("Failed to load Coqui XTTS v2: %s", exc)
            return None


def generate_voice_wav(
    text: str,
    speaker: Optional[Union[str, Path]] = None,
    language: str = "en",
    output_path: Optional[Union[str, Path]] = None,
    speed: float = 1.05,
    temperature: float = 0.72,
    repetition_penalty: float = 2.8,
    top_p: float = 0.85,
    top_k: int = 50,
) -> Optional[bytes]:
    """
    Synthesize speech in the cloned voice of the given speaker reference.
    
    Args:
        text: Text to synthesize (e.g. English line or Japanese romaji/kanji).
        speaker: Path to reference audio (.wav/.m4a/.mp3) OR path to precomputed .pt latents.
                 If None, defaults to voice/samples/female/female_voice.wav (or female_latents.pt).
        language: Language code ('en', 'ja', 'es', 'fr', 'de', 'zh-cn', etc.). Default 'en'.
        output_path: Optional destination to save output .wav file directly.
        speed: Speech tempo multiplier (1.0 = normal, 1.1 = brisk/anime pace).
        temperature: Pitch and emotional dynamics (default 0.72).
        repetition_penalty: Repetition penalty (default 2.8).
        top_p: Sampling top-p (default 0.85).
        top_k: Sampling top-k (default 50).
        
    Returns:
        Raw WAV bytes (16-bit PCM, 24,000 Hz) or None on failure.
    """
    tts = get_tts_engine()
    if tts is None:
        logger.error("TTS engine not available.")
        return None

    import numpy as np
    import soundfile as sf
    import torch

    # Resolve speaker reference
    if speaker is None:
        if DEFAULT_FEMALE_LATENTS.exists():
            speaker_path = DEFAULT_FEMALE_LATENTS
        else:
            speaker_path = DEFAULT_FEMALE_REF
    else:
        speaker_path = Path(speaker)

    # Check for accompanying .pt latents if a .wav was provided
    latents_path = None
    if speaker_path.suffix.lower() == ".pt":
        latents_path = speaker_path
    else:
        candidate_pt = speaker_path.parent / f"{speaker_path.stem}_latents.pt"
        if candidate_pt.exists():
            latents_path = candidate_pt
        elif (speaker_path.parent / "female_latents.pt").exists() and "female" in str(speaker_path).lower():
            latents_path = speaker_path.parent / "female_latents.pt"

    model = tts.synthesizer.tts_model

    try:
        # 1. Fast path: precomputed latents
        if latents_path and latents_path.exists():
            cache_key = str(latents_path.resolve())
            if cache_key not in _latents_cache:
                logger.info("Loading precomputed speaker latents from: %s", latents_path.name)
                _latents_cache[cache_key] = torch.load(str(latents_path), map_location=model.device)

            latents = _latents_cache[cache_key]
            with torch.no_grad():
                out = model.inference(
                    text=text,
                    language=language,
                    gpt_cond_latent=latents["gpt_cond_latent"],
                    speaker_embedding=latents["speaker_embedding"],
                    temperature=temperature,
                    repetition_penalty=repetition_penalty,
                    top_p=top_p,
                    top_k=top_k,
                    speed=speed,
                    enable_text_splitting=True,
                )
                wav_arr = out["wav"]
                if not isinstance(wav_arr, np.ndarray):
                    wav_arr = wav_arr.cpu().numpy()

        # 2. Reference audio path: compute latents on the fly
        else:
            if not speaker_path.exists():
                logger.error("Speaker reference file does not exist: %s", speaker_path)
                return None

            logger.info("Cloning voice from reference clip: %s", speaker_path.name)
            wav_array = tts.tts(
                text=text,
                speaker_wav=str(speaker_path),
                language=language,
                speed=speed,
            )
            wav_arr = np.array(wav_array, dtype=np.float32)

        sample_rate = 24000  # Coqui XTTS v2 native sample rate

        # Serialize to WAV
        buf = io.BytesIO()
        sf.write(buf, wav_arr, sample_rate, format="WAV", subtype="PCM_16")
        buf.seek(0)
        wav_bytes = buf.read()

        if output_path:
            out_file = Path(output_path)
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_bytes(wav_bytes)
            logger.info("Saved generated voice WAV to %s (%.1f KB)", out_file, len(wav_bytes) / 1024)

        return wav_bytes

    except Exception as exc:
        logger.error("Error during XTTS v2 synthesis: %s", exc, exc_info=True)
        return None
