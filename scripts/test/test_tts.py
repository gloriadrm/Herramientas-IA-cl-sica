"""Prueba del TTS."""

from src.services.tts import synthesize_to_file, play_audio_file


TEXTO = (
    "Sí, la rotura de vitrocerámica está cubierta por tu póliza, "
    "siempre que no se trate de rayaduras o daños estéticos."
)


def main() -> None:
    print("Sintetizando...")
    mp3_path = synthesize_to_file(TEXTO)
    print(f"Audio generado: {mp3_path}")

    print("Reproduciendo...")
    play_audio_file(mp3_path)
    print("Done.")


if __name__ == "__main__":
    main()