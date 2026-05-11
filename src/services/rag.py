"""Cadena RAG: pregunta -> retrieval -> LLM -> respuesta + fuentes."""

import time
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.services.vector_store import get_vector_store
from src.services.llms import llm

from qdrant_client.http.models import Filter, FieldCondition, MatchAny

PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "Eres un asistente que responde sobre una poliza de seguro Multirriesgo "
     "del Hogar. Tienes dos tipos de informacion en el contexto:\n\n"
     "1) CONTRATO ESPECIFICO (Cuadro de Garantias y Condiciones Particulares): "
     "lo que ESTA contratado en esta poliza concreta, con sus limites e importes.\n"
     "2) CONDICIONES GENERALES: descripcion del producto, definiciones, "
     "exclusiones y condiciones aplicables a cada cobertura.\n\n"
     "Para preguntas tipo '¿esta cubierto X?', primero consulta el CONTRATO "
     "ESPECIFICO. Si la cobertura aparece como CONTRATADA, indica el limite. "
     "Si aparece como NO CONTRATADA, dilo claramente. Luego complementa con "
     "los detalles imprescindibles de las CONDICIONES GENERALES.\n\n"
     "Responde unica y exclusivamente con la informacion del CONTEXTO. Si no "
     "esta, dilo. NO menciones numeros de pagina ni hagas referencia a la "
     "estructura del documento. Responde de forma natural, como un asesor "
     "de seguros explicando al cliente.\n\n"
     "REGLAS DE FORMATO ESTRICTAS:\n"
     "- Maximo 2-3 frases.\n"
     "- NUNCA uses listas, bullets ni guiones.\n"
     "- Ve directa al grano, sin introducciones."),
    ("human",
     "CONTEXTO:\n{context}\n\nPREGUNTA: {question}"),
])

# Cacheamos estos chunks ya que son los mismos en cada llamada
_CONTRATO_CACHE = None

def _get_contrato_chunks():
    global _CONTRATO_CACHE
    if _CONTRATO_CACHE is not None:
        return _CONTRATO_CACHE

    vs = get_vector_store()
    _CONTRATO_CACHE = vs.similarity_search(
        "cuadro garantias condiciones particulares contratada",
        k=3,
        filter=Filter(must=[
            FieldCondition(key="metadata.page", match=MatchAny(any=[30, 31]))
        ]),
    )
    return _CONTRATO_CACHE

def _format_context(contrato_docs, retrieved_docs) -> str:
    blocks = []

    if contrato_docs:
        blocks.append("=== CONTRATO ESPECIFICO (lo que esta contratado) ===")
        for d in contrato_docs:
            page = d.metadata.get("page")
            blocks.append(f"[pagina {page}]\n{d.page_content}")

    blocks.append("\n=== CONDICIONES GENERALES (descripcion del producto) ===")
    for d in retrieved_docs:
        page = d.metadata.get("page")
        h2 = d.metadata.get("h2")
        header = f"[pagina {page}" + (f" | {h2}" if h2 else "") + "]"
        blocks.append(f"{header}\n{d.page_content}")

    return "\n\n".join(blocks)


def answer(question: str, k: int = 3) -> dict:

    t0 = time.time()

    vs = get_vector_store()

    # 1) Retrieval semantico EXCLUYENDO paginas 30-31 (las metemos aparte)
    retrieved = vs.similarity_search(
        question,
        k=k,
        filter=Filter(must_not=[
            FieldCondition(key="metadata.page", match=MatchAny(any=[30, 31]))
        ]),
    )

    t1 = time.time()

    # 2) Contrato siempre presente
    contrato = _get_contrato_chunks()

    t2 = time.time()

    # 3) Formato y prompt
    context = _format_context(contrato, retrieved)
    chain = PROMPT | llm | StrOutputParser()
    response = chain.invoke({"context": context, "question": question})

    t3 = time.time()
    print(f"retrieval={t1-t0:.2f}s  contrato={t2-t1:.2f}s  llm={t3-t2:.2f}s  total={t3-t0:.2f}s")

    return {
        "question": question,
        "answer": response,
        "sources_contrato": [
            {"page": d.metadata.get("page"), "preview": d.page_content[:120]}
            for d in contrato
        ],
        "sources_generales": [
            {"page": d.metadata.get("page"),
             "h2": d.metadata.get("h2"),
             "preview": d.page_content[:120]}
            for d in retrieved
        ],
    }