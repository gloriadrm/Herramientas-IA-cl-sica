import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# --- Qdrant ---
QDRANT_URL      = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "seguro_hogar")

# --- Modelos ---
EMBEDDING_MODEL = "models/gemini-embedding-001"
EMBEDDING_DIM   = 3072
# LLM_MODEL       = "gemini-2.5-flash-lite"
LLM_MODEL = "gpt-4o-mini"

# --- Paths ---
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR     = PROJECT_ROOT / "data"
CHUNKS_FILE  = DATA_DIR / "chunks" / "seguro_hogar_chunks.jsonl"