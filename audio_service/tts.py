import os
import io
import wave
import time
import logging

from pathlib import Path
from threading import Lock

from piper import PiperVoice
from speech_policy import prepare_spoken_text

logger = logging.getLogger("interview-tts")

VOICE_MODEL = Path(
    os.getenv(
        "PIPER_VOICE_MODEL",
        str(
            Path.home()
            / "Desktop/interview-ai-audio"
            / "voices/en_US-lessac-medium.onnx"
        )
    )
).expanduser()

MAX_TEXT_LENGTH = 2000

voice = None
tts_lock = Lock()


def load_voice():
    global voice

    if not VOICE_MODEL.is_file():
        raise FileNotFoundError(
            f"Piper model not found: {VOICE_MODEL}"
        )

    logger.info(
        "Loading Piper voice: %s",
        VOICE_MODEL.name
    )

    voice = PiperVoice.load(str(VOICE_MODEL))

    logger.info("Piper voice ready")


def voice_loaded():
    return voice is not None


def unload_voice():
    global voice
    voice = None


def synthesize(text: str) -> bytes:
    if voice is None:
        raise RuntimeError("Piper voice unavailable")

    text = text.strip()

    if not text:
        raise ValueError("Text cannot be empty")

    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError("Text exceeds 2000 characters")

    text = prepare_spoken_text(text)

    if not text or len(text) > MAX_TEXT_LENGTH:
        raise ValueError("Invalid spoken text")

    start = time.perf_counter()

    buffer = io.BytesIO()

    with tts_lock:
        with wave.open(buffer, "wb") as wav_file:
            voice.synthesize_wav(text, wav_file)

    audio = buffer.getvalue()

    if len(audio) <= 44:
        raise RuntimeError("Invalid generated audio")

    logger.info(
        "Speech generated in %.2f seconds",
        time.perf_counter() - start
    )

    return audio
