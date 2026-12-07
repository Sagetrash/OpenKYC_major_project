# noqa: EXE002
"""Server-side speech-to-text with faster-whisper (open-source Whisper on CTranslate2).

This is the primary transcriber for the AI call. Browser speech recognition only works
in Google Chrome (other Chromium builds such as Brave/Chromium on Linux expose the API
but fail with a 'network' error, and Firefox has none), so answers are recorded and
transcribed here instead -- locally, on CPU, at no cost, identically in every browser.
"""
import logging
import threading

import numpy as np

from backend.core.config import settings
from backend.services.voice_service import decode_wav

logger = logging.getLogger(__name__)

_model = None
_lock = threading.Lock()

# Nudges Whisper towards the vocabulary of the challenge questions.
_PROMPT = "Answers may contain years, months, digits, letters, country names and document types."


def get_model():
    global _model
    if _model is None:
        with _lock:
            if _model is None:
                from faster_whisper import WhisperModel

                logger.info("Loading Whisper model %s ...", settings.STT_MODEL_NAME)
                _model = WhisperModel(settings.STT_MODEL_NAME, device="cpu", compute_type="int8")
    return _model


def transcribe_samples(wav: np.ndarray) -> str:
    segments, _info = get_model().transcribe(
        wav, language="en", beam_size=1, vad_filter=True, initial_prompt=_PROMPT,
    )
    return " ".join(s.text.strip() for s in segments).strip()


def transcribe_wav_bytes(audio_bytes: bytes) -> str | None:
    """Transcribe a WAV clip; returns None when disabled, unreadable or on failure."""
    if not settings.STT_ENABLED:
        return None
    wav = decode_wav(audio_bytes)  # 16 kHz mono float32, None if < 1 s
    if wav is None:
        return None
    try:
        return transcribe_samples(wav)
    except Exception as e:
        logger.warning("Whisper transcription failed: %s: %s", type(e).__name__, str(e)[:200])
        return None
