"""
scripts/persist_chunks.py
-------------------------
TXT anonimizado en markdown -> JSONL de chunks listos para indexar.
"""


import json
from pathlib import Path
from scripts.chunking import chunk_markdown_with_page_metadata

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent   # ../  desde scripts/
INPUT  = PROJECT_ROOT / "data" / "anonymized" / "seguro_completo_anon.txt"
OUTPUT = PROJECT_ROOT / "data" / "chunks" / "seguro_hogar_chunks.jsonl"


def main() -> None:
    text = INPUT.read_text(encoding="utf-8")
    docs = chunk_markdown_with_page_metadata(text, source=INPUT.name)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8") as f:
        for d in docs:
            f.write(json.dumps({
                "page_content": d.page_content,
                "metadata": d.metadata,
            }, ensure_ascii=False) + "\n")

    print(f"OK  {len(docs)} chunks -> {OUTPUT}")


if __name__ == "__main__":
    main()