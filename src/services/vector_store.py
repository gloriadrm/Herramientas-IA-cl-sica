
from langchain_qdrant import QdrantVectorStore
from src.config import QDRANT_URL, COLLECTION_NAME
from src.services.embeddings import embeddings_model_langchain
from qdrant_client import QdrantClient

qdrant_client = QdrantClient(url=QDRANT_URL)

def get_vector_store(collection_name: str = COLLECTION_NAME) -> QdrantVectorStore:
    return QdrantVectorStore.from_existing_collection(
        embedding=embeddings_model_langchain,
        collection_name=collection_name,
        url=QDRANT_URL,
    )
