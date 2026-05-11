"""Speech-to-Text con faster-whisper local + captura de audio."""

import tempfile
import threading
import time
from pathlib import Path

import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write as wav_write
from faster_whisper import WhisperModel


# --- Modelo Whisper ---
MODEL_SIZE = "small"
_model: WhisperModel | None = None


def get_model() -> WhisperModel:
    """Singleton del modelo. Carga lazy en primer uso."""
    global _model
    if _model is None:
        _model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
    return _model


def transcribe(audio_path: str | Path, language: str = "es") -> str:
    """Transcribe un fichero de audio a texto."""
    model = get_model()
    segments, _info = model.transcribe(
        str(audio_path),
        language=language,
        vad_filter=True,
    )
    return " ".join(seg.text.strip() for seg in segments)


# --- Captura de audio ---
SAMPLE_RATE = 16000
CHANNELS = 1


def record_until_enter() -> Path:
    """Graba audio del micro hasta que el usuario pulsa Enter dos veces."""
    print("Pulsa Enter para empezar a grabar...")
    input()

    print("Grabando... pulsa Enter para parar.")
    frames = []
    stop = threading.Event()

    def callback(indata, _frames, _time, _status):
        if not stop.is_set():
            frames.append(indata.copy())

    stream = sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="int16",
        callback=callback,
    )
    stream.start()

    threading.Thread(target=lambda: (input(), stop.set()), daemon=True).start()
    while not stop.is_set():
        time.sleep(0.05)

    stream.stop()
    stream.close()

    audio = np.concatenate(frames, axis=0)
    out = Path(tempfile.gettempdir()) / "stt_capture.wav"
    wav_write(str(out), SAMPLE_RATE, audio)
    print(f"Audio guardado: {out}  ({len(audio)/SAMPLE_RATE:.1f}s)")
    return out