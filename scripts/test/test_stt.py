"""Prueba de STT con micro: Enter empieza grabacion, Enter la termina."""

import sys
import threading
import time
import tempfile
from pathlib import Path

import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write as wav_write
from src.services.stt import transcribe, record_until_enter

SAMPLE_RATE = 16000  # whisper esta entrenado en 16kHz
CHANNELS = 1

def main() -> None:
    audio_path = record_until_enter()

    print("\nTranscribiendo...")
    t0 = time.time()
    texto = transcribe(audio_path, language="es")
    elapsed = time.time() - t0

    print(f"\n[{elapsed:.1f}s]  TRANSCRIPCION:")
    print(f"   {texto}")


if __name__ == "__main__":
    main()