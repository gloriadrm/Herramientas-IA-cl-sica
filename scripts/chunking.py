# Importamos las librerías necesarias

import re
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_core.documents import Document


# --------- NORMALIZE TEXT ---------

BULLETS = r"[•·●◦▪■◆▶▸▹]"

# --- Checkbox/iconos unicode (los tiramos) ---
CHECKBOX_CHECKED   = r"[☒☑✓✔]"
CHECKBOX_UNCHECKED = r"[☐□■]"
CHECKBOX_OTHER     = r"[✗✘×]"
CHECKBOX_ANY       = rf"(?:{CHECKBOX_CHECKED}|{CHECKBOX_UNCHECKED}|{CHECKBOX_OTHER})"


def normalize_text(text: str) -> str:
    # 1. Saltos de linea uniformes
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 2. Marcadores Azure (por si queda alguno)
    text = re.sub(r":(selected|unselected):", "", text)

    # 3. *** NUEVO: tirar checkboxes/iconos unicode ***
    text = re.sub(CHECKBOX_ANY, "", text)

    # 4. Figuras: quitar las decorativas (texto corto), conservar contenido si tienen mucho
    def _figure(m):
        inner = m.group(1).strip()
        return "" if len(inner) < 80 else inner
    text = re.sub(r"<figure>(.*?)</figure>", _figure, text, flags=re.DOTALL)

    # 5. Tags HTML residuales
    text = re.sub(r"</?[a-zA-Z][^>]*>", "", text)

    # 6. Bullets exoticos -> guion markdown estandar
    text = re.sub(rf"\s*{BULLETS}\s*", "\n- ", text)

    # 7. Letras sueltas que el OCR leyo como icono (V, Y, O, U, !, x...)
    # 7a. Letras-icono seguidas de texto (en mayuscula)
    text = re.sub(r"(?m)^\s*[YOVUJ!×]\s+(?=[A-ZÁÉÍÓÚÑ¿])", "- ", text)
    # 7b. Letras-icono solas en su propia linea
    text = re.sub(r"(?m)^\s*[YOVUJj!×]\s*$", "", text)
    # # 7c. Lineas con 1-2 chars no-bullet (artefactos OCR)
    # text = re.sub(r"(?m)^\s*[A-Za-zÁÉÍÓÚÑ¿!@]{1,2}\s*$", "", text)

    # 8. Limpieza final
    text = re.sub(r"[ \t]+\n", "\n", text)        # espacios al final de linea
    text = re.sub(r"\n{3,}", "\n\n", text)        # max 2 saltos seguidos
    text = re.sub(r"[ \t]{2,}", " ", text)        # espacios multiples
    text = re.sub(r"\s+([,.;:])", r"\1", text)    # espacios antes de signos

    return text.strip()


# --------- PROMOTE IPID QUESTIONS TO HEADINGS ---------

IPID_QUESTIONS = [
    "¿En qué consiste este tipo de seguro?",
    "¿Qué se asegura?",
    "¿Qué no está asegurado?",
    "¿Qué no se asegura?",
    "¿Existen restricciones en lo que respecta a la cobertura?",
    "¿Dónde estoy cubierto?",
    "¿Cuáles son mis obligaciones?",
    "¿Cuándo y cómo tengo que efectuar los pagos?",
    "¿Cuándo comienza y finaliza la cobertura?",
    "¿Cómo puedo rescindir el contrato?",
]

def promote_ipid_headings(text: str) -> str:
    """Pone ## delante de cada pregunta IPID que esta sola en una linea
    y aun no es heading."""
    for q in IPID_QUESTIONS:
        text = re.sub(
            rf"(?m)^(?!#+\s){re.escape(q)}\s*$",
            f"## {q}",
            text,
        )
    return text


# --------- CHUNKING CON METADATA DE PAGINA ---------

MD_SPLITTER = MarkdownHeaderTextSplitter(
    headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")],
    strip_headers=False,
)

CHAR_SPLITTER = RecursiveCharacterTextSplitter(
    chunk_size=2200,
    chunk_overlap=200,
    separators=["\n\n## ", "\n\n### ", "\n\n", "\n- ", "\n* ", "\n", ". ", " ", ""],
    add_start_index=True,
)

PAGE_RE = re.compile(r"--- PAGINA (\d+) ---\s*(.*?)(?=--- PAGINA \d+ ---|\Z)", re.DOTALL)

def split_by_page(full_text: str) -> list[tuple[int, str]]:
    return [(int(m.group(1)), m.group(2).strip()) for m in PAGE_RE.finditer(full_text)]

def chunk_markdown_with_page_metadata(full_text: str, source: str) -> list[Document]:

    # Normalizamos 
    full_text = normalize_text(full_text) 
    # Promovemos preguntas IPID a headings para mejorar el chunking
    full_text = promote_ipid_headings(full_text)

    docs = []
    for page_number, page_text in split_by_page(full_text):
        if not page_text:
            continue

        # 1) Partir por headings
        sections = MD_SPLITTER.split_text(page_text)

        # 2) Limitar tamaño y enriquecer metadata
        for sec in sections:
            for i, sub in enumerate(CHAR_SPLITTER.split_text(sec.page_content)):
                meta = {**sec.metadata, "page": page_number,
                        "chunk_index": i, "source": source}
                docs.append(Document(page_content=sub, metadata=meta))
    return docs


if __name__ == "__main__":
    from pathlib import Path

    text = Path("../data/anonymized/seguro_completo_anon.txt").read_text(encoding="utf-8")
    docs = chunk_markdown_with_page_metadata(text, source="seguro_completo_anon.txt")

    print(f"Total chunks: {len(docs)}")
    print(f"Metadata del primer chunk: {docs[0].metadata}")

    for i, chunk in enumerate(docs[5:10]):  # Imprime chunks para inspección
        print(f"Chunk {i}")
        print(f"Chunk content:\n{chunk.page_content}\n{'-'*80}\n")