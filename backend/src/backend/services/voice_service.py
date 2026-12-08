# noqa: EXE002
import hashlib
import io
import logging
import shutil
import urllib.request

import librosa
import numpy as np
import onnxruntime as ort
import soundfile as sf

from backend.core.config import settings
from backend.models.voice import VoiceVerifyResponse

logger = logging.getLogger(__name__)

ASSETS_DIR = settings.ASSETS_DIR
VOICE_MODEL_PATH = ASSETS_DIR / "ecapa-speaker-v1.onnx"
FBANK_PATH = ASSETS_DIR / "fbank-80x201-f32.bin"

# Manifest: 16kHz mono, n_fft=400, win=400, hop=160, n_mels=80, mean norm
SAMPLE_RATE = 16000
N_FFT = 400
HOP = 160
WIN = 400
N_MELS = 80
MIN_DURATION_S = 1.0

_session = None
_fbank = None


# Pinned to one Hugging Face revision and checked by SHA-256, so the weights cannot change silently.
_HF_BASE = (
    "https://huggingface.co/vedk00/ecapa-voxceleb-speaker-embedding-onnx/resolve/"
    "a9cb9321b07b4ee5b0ea47fdd25242d9cacd824a/model/"
)
_VOICE_FILES = {
    VOICE_MODEL_PATH: "f46380bbaeddb929fb3a10ab63a4b1877a50e3d1e5fdd55a1b618d5651d3f64e",
    FBANK_PATH: "024e5073b7cfedee84408dc68dd6bafa02808fc786e67f1314e9c918297f5a63",
}


def _download_verified(path, sha256: str, timeout: int = 30) -> None:
    url = _HF_BASE + path.name
    tmp = path.with_suffix(path.suffix + ".part")
    logger.info(f"Downloading {path.name} from {url}...")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "openkyc"})
        with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp, "wb") as out:
            shutil.copyfileobj(resp, out, 1 << 20)
        h = hashlib.sha256()
        with open(tmp, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != sha256:
            raise RuntimeError(f"checksum mismatch for {path.name}")
        tmp.replace(path)
        logger.info(f"{path.name} downloaded and verified.")
    except Exception as e:
        tmp.unlink(missing_ok=True)
        logger.error(f"Failed to download {path.name}: {e!s}")
        raise RuntimeError(f"ECAPA voice model download failed: {e!s}") from e


def ensure_model_voice():
    """Download the ECAPA-TDNN ONNX model and its fbank matrix on first use if they are missing."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for path, sha in _VOICE_FILES.items():
        if not path.exists():
            _download_verified(path, sha)


def get_embedder():
    global _session
    if _session is None:
        ensure_model_voice()
        _session = ort.InferenceSession(
            str(VOICE_MODEL_PATH), providers=["CPUExecutionProvider"]
        )
    return _session


def get_fbank_matrix() -> np.ndarray:
    global _fbank
    if _fbank is None:
        ensure_model_voice()
        raw = np.fromfile(str(FBANK_PATH), dtype=np.float32)
        _fbank = raw.reshape(N_MELS, N_FFT // 2 + 1)  # 80x201
    return _fbank


def decode_wav(audio_bytes: bytes) -> np.ndarray | None:
    try:
        wav, sr = sf.read(io.BytesIO(audio_bytes), dtype="float32", always_2d=False)
        if wav.ndim > 1:
            wav = wav.mean(axis=1)
        if sr != SAMPLE_RATE:
            wav = librosa.resample(wav, orig_sr=sr, target_sr=SAMPLE_RATE)
        if len(wav) < SAMPLE_RATE * MIN_DURATION_S:
            logger.info("Audio too short: %.2fs", len(wav) / SAMPLE_RATE)
            return None
        return wav.astype(np.float32)
    except Exception as e:
        logger.error(f"Wav decode failed: {e!s}", exc_info=True)  # noqa: G201
        return None


def wav_to_fbank(wav: np.ndarray) -> np.ndarray:
    # Power spectrum: (201, T)
    stft = librosa.stft(
        wav, n_fft=N_FFT, hop_length=HOP, win_length=WIN,
        window="hamming", center=False,
    )
    power = np.abs(stft) ** 2  # (201, T)
    mel = get_fbank_matrix() @ power  # (80, T)
    log_mel = np.log(np.maximum(mel, 1e-10))
    log_mel = log_mel - log_mel.mean(axis=1, keepdims=True)  # sentence mean norm
    return log_mel.T.astype(np.float32)  # (T, 80)


def get_embedding(wav: np.ndarray) -> np.ndarray | None:
    try:
        feats = wav_to_fbank(wav)  # (T, 80)
        feats = np.expand_dims(feats, 0)  # (1, T, 80)
        lens = np.array([1.0], dtype=np.float32)
        emb = get_embedder().run(None, {"features": feats, "feature_lens": lens})[0]
        emb = np.asarray(emb, dtype=np.float32).reshape(-1)
        n = np.linalg.norm(emb)
        if n < 1e-10:
            return None
        return emb / n
    except Exception as e:  # noqa: BLE001
        logger.error(f"Voice embedding failed: {e!s}", exc_info=True)  # noqa: G201
        return None


def embed_from_bytes(audio_bytes: bytes) -> tuple[np.ndarray | None, str | None]:
    wav = decode_wav(audio_bytes)
    if wav is None:
        return None, "invalid or too-short audio (need >=1s wav)"
    emb = get_embedding(wav)
    if emb is None:
        return None, "embedding failed"
    return emb, None


def verify_voices_with_embedding(
    enroll_bytes: bytes, verify_bytes: bytes
) -> tuple[VoiceVerifyResponse, np.ndarray | None]:
    """Like verify_voices, but also returns the enrollment embedding so the
    caller can keep it for continuous speaker checks during the AI call."""
    enroll_emb, enroll_err = embed_from_bytes(enroll_bytes)
    verify_emb, verify_err = embed_from_bytes(verify_bytes)
    response = VoiceVerifyResponse(match=None, similarity=0.0, error=None)
    if enroll_emb is None:
        response.error = enroll_err
        return response, None
    if verify_emb is None:
        response.error = verify_err
        return response, enroll_emb
    sim = float(np.dot(enroll_emb, verify_emb))  # both L2-normalized
    response.match = sim >= settings.VOICE_REC_THRESHOLD
    response.similarity = sim
    return response, enroll_emb


def verify_voices(enroll_bytes: bytes, verify_bytes: bytes) -> VoiceVerifyResponse:
    return verify_voices_with_embedding(enroll_bytes, verify_bytes)[0]


def similarity_to_embedding(audio_bytes: bytes, reference: np.ndarray) -> tuple[float | None, str | None]:
    """Cosine similarity between a new clip and a stored (L2-normalized) embedding."""
    emb, err = embed_from_bytes(audio_bytes)
    if emb is None:
        return None, err
    ref = np.asarray(reference, dtype=np.float32).reshape(-1)
    ref = ref / max(float(np.linalg.norm(ref)), 1e-10)
    return float(np.dot(emb, ref)), None
