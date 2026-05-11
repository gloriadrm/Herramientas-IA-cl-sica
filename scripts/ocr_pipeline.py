"""
ocr_pipeline.py
---------------
Pipeline PDF -> OCR -> TXT usando Azure Document Intelligence.

Pasos:
    1. Divide el PDF de entrada en bloques de N paginas (chunk_size).
    2. Envia cada bloque al servicio Azure Document Intelligence
       (modelo `prebuilt-layout` por defecto).
    3. Concatena el contenido extraido pagina a pagina con
       separadores `--- PAGINA N ---`.
    4. Guarda todo en un unico fichero .txt.

Variables de entorno requeridas (en `.env`):
    AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT
    AZURE_DOCUMENT_INTELLIGENCE_KEY

Uso (CLI):
    python scripts/ocr_pipeline.py \\
        --input data/raw/seguro_completo.pdf \\
        --output data/ocr_output/seguro_completo_ocr.txt \\
        --chunk-size 1
"""

from __future__ import annotations

import argparse
import os
import re
import time
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from pypdf import PdfReader, PdfWriter

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeResult
from azure.core.credentials import AzureKeyCredential


  
# CLIENTE AZURE
  
def load_azure_client() -> DocumentIntelligenceClient:
    """Crea el cliente de Azure Document Intelligence a partir de .env."""
    load_dotenv()

    endpoint = os.getenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT")
    key = os.getenv("AZURE_DOCUMENT_INTELLIGENCE_KEY")

    if not endpoint:
        raise ValueError("Falta AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT en el .env")
    if not key:
        raise ValueError("Falta AZURE_DOCUMENT_INTELLIGENCE_KEY en el .env")

    return DocumentIntelligenceClient(
        endpoint=endpoint,
        credential=AzureKeyCredential(key),
    )


  
# DIVISION DEL PDF
  
def split_pdf(input_pdf: Path, output_dir: Path, chunk_size: int = 1) -> List[Path]:
    """Divide un PDF en bloques de `chunk_size` paginas.

    Devuelve la lista de PDFs generados, en orden.
    Los nombres siguen el patron:
        - chunk_size == 1 -> {stem}_pagina_{n}.pdf
        - chunk_size  > 1 -> {stem}_paginas_{ini}_{fin}.pdf
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    reader = PdfReader(input_pdf)

    page_files: List[Path] = []
    stem = input_pdf.stem

    for start in range(0, len(reader.pages), chunk_size):
        end = min(start + chunk_size, len(reader.pages))

        writer = PdfWriter()
        for page_num in range(start, end):
            writer.add_page(reader.pages[page_num])

        if chunk_size == 1:
            out = output_dir / f"{stem}_pagina_{start + 1}.pdf"
        else:
            out = output_dir / f"{stem}_paginas_{start + 1}_{end}.pdf"

        with open(out, "wb") as f:
            writer.write(f)

        page_files.append(out)
        print(f"OK  Creado: {out}")

    return page_files


def extract_page_number(file_path: Path) -> int:
    """Extrae el numero final del nombre del archivo.

    Ejemplos:
        seguro_pagina_29.pdf       -> 29
        seguro_paginas_31_31.pdf   -> 31
    """
    match = re.search(r"_(\d+)\.pdf$", file_path.name)
    if not match:
        raise ValueError(f"No se pudo extraer el numero de pagina de: {file_path.name}")
    return int(match.group(1))


  
# OCR (AZURE DOCUMENT INTELLIGENCE)
  
def analyze_pdf(
    client: DocumentIntelligenceClient,
    file_path: Path,
    model_id: str = "prebuilt-layout",
) -> AnalyzeResult:
    """Envia un PDF a Azure Document Intelligence y devuelve el resultado.

    model_id (mas usados):
        - "prebuilt-layout"   : layout detallado (tablas, secciones)
        - "prebuilt-document" : documento general
        - "prebuilt-read"     : solo OCR (extraccion de texto)
    """
    print(f"--> Analizando: {file_path}  (modelo={model_id})")

    with open(file_path, "rb") as f:
        document_bytes = f.read()

    poller = client.begin_analyze_document(
        model_id=model_id,
        body=document_bytes,
        content_type="application/pdf",
    )
    return poller.result()


  
# PIPELINE COMPLETO
  
def run_ocr(
    input_pdf: Path,
    output_txt: Path,
    chunk_size: int = 1,
    model_id: str = "prebuilt-layout",
    split_dir: Optional[Path] = None,
) -> Path:
    """Ejecuta el pipeline completo PDF -> OCR -> TXT.

    Devuelve la ruta del .txt generado.
    """
    if split_dir is None:
        split_dir = input_pdf.parent

    page_files = split_pdf(input_pdf, split_dir, chunk_size=chunk_size)

    client = load_azure_client()

    all_text = ""
    total_pages = 0
    start_time = time.time()

    for file_path in page_files:
        reader = PdfReader(file_path)
        total_pages += len(reader.pages)

        result = analyze_pdf(client, file_path, model_id=model_id)

        page_number = extract_page_number(file_path)
        all_text += f"\n\n--- PAGINA {page_number} ---\n\n"
        all_text += result.content or ""

    elapsed = time.time() - start_time

    output_txt.parent.mkdir(parents=True, exist_ok=True)
    output_txt.write_text(all_text, encoding="utf-8")

    print(f"\nOK  OCR guardado en: {output_txt}")
    print(f"    Tiempo total: {elapsed:.2f}s")
    if total_pages:
        print(f"    Tiempo medio por pagina: {elapsed / total_pages:.2f}s")
    print(f"    Total paginas procesadas: {total_pages}")

    return output_txt


  
# CLI
  
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pipeline PDF -> OCR -> TXT con Azure Document Intelligence."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/raw/seguro_completo.pdf"),
        help="PDF de entrada.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/ocr_output/seguro_completo_ocr.txt"),
        help="TXT de salida con el OCR concatenado.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=1,
        help="Paginas por bloque al dividir el PDF (default 1).",
    )
    parser.add_argument(
        "--model-id",
        default="prebuilt-layout",
        help="Modelo de Azure Document Intelligence (default prebuilt-layout).",
    )
    parser.add_argument(
        "--split-dir",
        type=Path,
        default=None,
        help="Carpeta donde guardar los PDFs partidos (por defecto: misma del input).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_ocr(
        input_pdf=args.input,
        output_txt=args.output,
        chunk_size=args.chunk_size,
        model_id=args.model_id,
        split_dir=args.split_dir,
    )


if __name__ == "__main__":
    main()
