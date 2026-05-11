"""Backend API para el RAG sobre la poliza del hogar."""

from fastapi import FastAPI
from pydantic import BaseModel
from src.services.rag import answer
from src.services.rag import _get_contrato_chunks

app = FastAPI(title="Poliza Hogar RAG", version="0.1")

class ChatRequest(BaseModel):
    question: str

class ChatResponse(BaseModel):
    question: str
    answer: str
    sources_contrato: list[dict]
    sources_generales: list[dict]


class DialogflowRequest(BaseModel):
    queryResult: dict

class DialogflowResponse(BaseModel):
    fulfillmentText: str

@app.on_event("startup")
def warmup():
    _get_contrato_chunks()  # carga la cache antes de servir trafico
    print("Warmed-up info contrato en caché.")

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    return answer(req.question)

# endpoint para Dialogflow, que espera un JSON con la estructura de DialogflowRequest y devuelve un DialogflowResponse
@app.post("/dialogflow", response_model=DialogflowResponse)
def dialogflow_webhook(req: DialogflowRequest):
    qr = req.queryResult
    question = qr.get("queryText", "")
    
    # Por ahora ignoramos intent/parameters, pero los dejamos accesibles
    intent = qr.get("intent", {}).get("displayName", "")
    params = qr.get("parameters", {})
    
    print(f"[Dialogflow] intent={intent} params={params} q={question!r}")
    
    result = answer(question)
    return DialogflowResponse(fulfillmentText=result["answer"])