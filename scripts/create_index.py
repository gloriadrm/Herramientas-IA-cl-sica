"""JSONL de chunks -> embeddings Gemini -> coleccion Qdrant."""

import time
import json
from pathlib import Path
from uuid import uuid4

from langchain_core.documents import Document
from qdrant_client.models import Distance, VectorParams

from src.config import COLLECTION_NAME, EMBEDDING_DIM
from src.services.embeddings import embeddings_model_langchain
from src.services.vector_store import qdrant_client
from langchain_qdrant import QdrantVectorStore

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHUNKS_FILE = PROJECT_ROOT / "data" / "chunks" / "seguro_hogar_chunks.jsonl"


def load_chunks() -> list[Document]:
    docs = []
    with CHUNKS_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            docs.append(Document(
                page_content=obj["page_content"],
                metadata=obj["metadata"],
            ))
    return docs


def main() -> None:
    # 1) Cargar chunks
    docs = load_chunks()
    print(f"Cargados {len(docs)} chunks")

    # 2) Recrear coleccion limpia
    if qdrant_client.collection_exists(COLLECTION_NAME):
        qdrant_client.delete_collection(COLLECTION_NAME)
    qdrant_client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
    )

    # 3) Vector store + insercion
    vector_store = QdrantVectorStore(
        client=qdrant_client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings_model_langchain,
    )

    # Omitimos insercion por lotes para evitar saturar el modelo de embeddings
    # ids = [str(uuid4()) for _ in docs]
    # vector_store.add_documents(documents=docs, ids=ids)

    for i, d in enumerate(docs, 1):
        vector_store.add_documents(documents=[d], ids=[str(uuid4())])
        if i % 25 == 0:
            print(f"  {i}/{len(docs)}")
        time.sleep(1)   # ~85 req/min, con holgura sobre el limite de 100

    print(f"OK  Indexados {len(docs)} chunks en '{COLLECTION_NAME}'")


if __name__ == "__main__":
    main()