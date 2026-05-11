"""Prueba del cliente Dialogflow."""

from src.services.dialogflow_client import detect_intent

PREGUNTAS = [
    "hola",
    "qué puedes hacer",
    "está cubierto el robo de joyas",
    "se me ha roto la vitrocerámica",
    "ayer",   # follow-up del siniestro - reutiliza misma sesion automaticamente
]


def main() -> None:
    for p in PREGUNTAS:
        print(f"\nQ: {p}")
        r = detect_intent(p)
        print(f"  intent: {r['intent']}  ({r['confidence']:.2f})")
        print(f"  resp:   {r['fulfillment_text'][:200]}")


if __name__ == "__main__":
    main()