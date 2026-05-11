"""Cliente para llamar a Dialogflow ES via API."""

import os
import uuid
from dotenv import load_dotenv
from google.cloud import dialogflow_v2 as dialogflow

load_dotenv()

PROJECT_ID = os.getenv("DIALOGFLOW_PROJECT_ID")
if not PROJECT_ID:
    raise ValueError("Falta DIALOGFLOW_PROJECT_ID en el .env")

# Sesion auto-generada al importar el modulo. Se mantiene viva durante toda
# la ejecucion del programa, asi los contextos persisten entre turnos.
_SESSION_ID = str(uuid.uuid4())
_session_client = dialogflow.SessionsClient()


def detect_intent(text: str, language: str = "es") -> dict:
    """Manda texto a Dialogflow. Reusa siempre la misma sesion automaticamente."""
    session_path = _session_client.session_path(PROJECT_ID, _SESSION_ID)
    text_input = dialogflow.TextInput(text=text, language_code=language)
    query_input = dialogflow.QueryInput(text=text_input)

    response = _session_client.detect_intent(
        request={"session": session_path, "query_input": query_input}
    )
    qr = response.query_result

    return {
        "intent": qr.intent.display_name,
        "fulfillment_text": qr.fulfillment_text,
        "parameters": dict(qr.parameters),
        "confidence": qr.intent_detection_confidence,
    }


def reset_session() -> None:
    """Crea una sesion nueva. Util si quieres empezar conversacion desde cero."""
    global _SESSION_ID
    _SESSION_ID = str(uuid.uuid4())