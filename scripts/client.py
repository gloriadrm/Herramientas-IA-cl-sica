"""Cliente de voz: micro -> STT -> Dialogflow -> TTS -> altavoz."""

import time

from src.services.stt import record_until_enter, transcribe
from src.services.tts import synthesize_to_file, play_audio_file
from src.services.dialogflow_client import detect_intent, reset_session


def speak(text: str) -> None:
    mp3_path = synthesize_to_file(text)
    play_audio_file(mp3_path)


def listen_and_transcribe() -> str:
    audio_path = record_until_enter()
    return transcribe(audio_path, language="es")


def conversational_loop() -> None:
    print("=" * 60)
    print("ASISTENTE DE VOZ - SEGURO HOGAR")
    print("=" * 60)
    print("Pulsa Ctrl+C para salir. Di 'reset' para empezar de nuevo.\n")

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

            if text.strip().lower() in {"reset", "reiniciar"}:
                reset_session()
                speak("Empezamos una conversación nueva. ¿En qué te ayudo?")
                continue

            t0 = time.time()
            result = detect_intent(text)

            elapsed = time.time() - t0
            print(f"    intent: {result['intent']}  ({result['confidence']:.2f})  ({elapsed:.1f}s)")

            response = result["fulfillment_text"]
            print(f"<<< {response}\n")
            speak(response)
            
            if result["intent"] == "DESPEDIDA":
                break


        except KeyboardInterrupt:
            print("\nHasta luego!")
            speak("Hasta luego.")
            break
        except Exception as e:
            print(f"Error: {e}")
            speak("Lo siento, ha habido un problema.")


if __name__ == "__main__":
    conversational_loop()