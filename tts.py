"""
Text-to-speech for InterviewGPT, using Piper (local, offline TTS).

Piper needs a voice model (two files) that are NOT bundled with the
`piper-tts` pip package — you download them once:

    python -m piper.download_voices en_US-lessac-medium

That drops `en_US-lessac-medium.onnx` and `en_US-lessac-medium.onnx.json`
into the current folder. Put both in a `voices/` folder next to this file
(or point PIPER_MODEL_PATH at wherever you keep them).

Every question the AI generates is synthesized into a WAV file under
`audio/`, which FastAPI serves as static files (see main.py). The
frontend gets back an `audio_url` it can just drop into an <audio> tag.
"""

import os
import uuid
import wave
from pathlib import Path

from piper import PiperVoice

# Where the voice model lives. Override with an env var if you keep
# voices somewhere else.
MODEL_PATH = os.getenv("PIPER_MODEL_PATH", "voices/en_US-lessac-medium.onnx")
CONFIG_PATH = os.getenv("PIPER_CONFIG_PATH", f"{MODEL_PATH}.json")

AUDIO_DIR = Path("audio")
AUDIO_DIR.mkdir(exist_ok=True)

# Loaded lazily so the server can still start (and the rest of the app
# still work) even if the voice model hasn't been downloaded yet.
_voice: PiperVoice | None = None


def _get_voice() -> PiperVoice:
    global _voice
    if _voice is None:
        if not Path(MODEL_PATH).exists():
            raise FileNotFoundError(
                f"Piper voice model not found at '{MODEL_PATH}'. Run "
                f"'python -m piper.download_voices en_US-lessac-medium' "
                f"and place the .onnx/.onnx.json files there, or set "
                f"PIPER_MODEL_PATH."
            )
        _voice = PiperVoice.load(MODEL_PATH, config_path=CONFIG_PATH)
    return _voice


def synthesize_to_file(text: str) -> str:
    """Turn `text` into speech and return the filename (inside AUDIO_DIR).

    Raises if Piper / the voice model isn't available — callers should
    catch this and degrade gracefully (text-only question, no audio).
    """
    voice = _get_voice()

    filename = f"{uuid.uuid4().hex}.wav"
    filepath = AUDIO_DIR / filename

    with wave.open(str(filepath), "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)

    return filename
