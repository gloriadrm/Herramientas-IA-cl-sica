"""Cliente de voz: micro -> STT -> Dialogflow -> TTS -> altavoz, en bucle."""

import time

from pydub import AudioSegment
from pydub.playback import play

from scripts.tests.test_stt import record_until_enter
from src.services.stt import transcribe
from src.services.tts import synthesize_to_file
from src.services.dialogflow_client import detect_intent, reset_session


def speak(text: str) -> None:
    """Sintetiza y reproduce un texto."""
    mp3_path = synthesize_to_file(text)
    audio = AudioSegment.from_mp3(mp3_path)
    play(audio)


def listen_and_transcribe() -> str:
    """Graba del micro y devuelve el texto."""
    audio_path = record_until_enter()
    return transcribe(audio_path, language="es")


def conversational_loop() -> None:
    print("=" * 60)
    print("ASISTENTE DE VOZ - SEGURO HOGAR")
    print("=" * 60)
    print("Pulsa Ctrl+C para salir. Escribe 'reset' para empezar conversacion nueva.\n")

    # Mensaje de bienvenida hablado
    welcome = ("Hola, soy tu asistente del seguro multirriesgo del hogar. "
               "¿En qué puedo ayudarte?")
    speak(welcome)

    while True:
        try:
            text = listen_and_transcribe()
            print(f"\n>>> {text}")

            if not text.strip():
                speak("No te he oído. ¿Puedes repetir?")
                continue

            if text.strip().lower() in {"reset", "reiniciar", "empezar de nuevo"}:
                reset_session()
                speak("Empezamos una conversación nueva. ¿En qué te ayudo?")
                continue

            t0 = time.time()
            result = detect_intent(text)
            print(f"    intent: {result['intent']}  ({result['confidence']:.2f})  "
                  f"({time.time() - t0:.1f}s)")

            response = result["fulfillment_text"]
            print(f"<<< {response}\n")

            speak(response)

        except KeyboardInterrupt:
            print("\nHasta luego!")
            speak("Hasta luego.")
            break
        except Exception as e:
            print(f"Error: {e}")
            speak("Lo siento, ha habido un problema. Inténtalo de nuevo.")


if __name__ == "__main__":
    conversational_loop()