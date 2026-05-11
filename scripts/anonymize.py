"""
anonymize.py
------------
TXT OCR -> TXT anonimizado.

Detecta y sustituye datos sensibles (nombre, DNI, email, telefono,
direccion, CP/poblacion, IBAN, BIC) en el texto OCR usando expresiones
regulares. Tras anonimizar, valida que ningun patron original quede
en el texto final.

Patrones y sustituciones se definen como constantes en este modulo,
para que sea facil adaptarlas a otro documento.

IMPORTANTE: Los patrones PATTERNS_TO_DETECT estan con valores genericos a modo
de plantilla. Antes de ejecutar este script, reemplaza cada regex con los
datos reales del documento que vas a anonimizar (nombre, DNI, IBAN, etc.).
Los valores reales NO deben commitearse.

Uso (CLI):
    python scripts/anonymize.py \\
        --input data/ocr_output/seguro_completo_ocr.txt \\
        --output data/anonymized/seguro_completo_anon.txt
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Dict, List, Set


 
# --------- PATRONES DE DETECCION ---------
# Plantilla: reemplaza con los datos reales antes de ejecutar.
 
PATTERNS_TO_DETECT: Dict[str, str] = {
    "NOMBRE":       r"\bNOMBRE\s+DEL\s+TOMADOR\b",
    "DNI":          r"\b00000000A\b",
    "EMAIL":        r"\bcorreo_real@dominio\.com\b",
    "TELEFONO":     r"\b000000000\b",
    "DIRECCION":    r"\bCL\s*/?\s*CALLE_REAL\s*,?\s*0\b",
    "CP_POBLACION": r"\(?00000\)?\s*-?\s*LOCALIDAD(?:-Provincia)?",
    "IBAN":         r"\bES00\s?0000\s?0000\s?0000\s?0000\s?0000\b",
    "BIC":          r"\bBANKESMM000\b",
}

 
# --------- VALORES FICTICIOS DE SUSTITUCION ---------
 
REPLACEMENTS: Dict[str, str] = {
    "NOMBRE":       "PEPE PEREZ PEREZ",
    "DNI":          "12345678A",
    "EMAIL":        "correo_ficticio@dominio.com",
    "TELEFONO":     "123456789",
    "DIRECCION":    "CL/CALLEJUELA, 1",
    "CP_POBLACION": "(00000) LOCALIDAD FICTICIA",
    "IBAN":         "ES12 3456 7890 1234 5678 9012",
    "BIC":          "FICTESMM000",
}

# Paginas con datos personales (anexos finales del documento).
SENSITIVE_PAGES: Set[int] = {29, 31, 33}
 
# --------- UTILIDADES ---------
 
def extract_page_text(full_text: str, page_number: int) -> str:
    """Devuelve el bloque de texto correspondiente a `--- PAGINA N ---`."""
    pattern = rf"--- PAGINA {page_number} ---\s*(.*?)(?=--- PAGINA \d+ ---|$)"
    match = re.search(pattern, full_text, flags=re.DOTALL)
    if not match:
        return ""
    return match.group(1).strip()

 
# --------- DETECCION ---------
 
def detect_sensitive(
    text: str,
    pages: Set[int] = SENSITIVE_PAGES,
    patterns: Dict[str, str] = PATTERNS_TO_DETECT,
    verbose: bool = True,
) -> List[dict]:
    """Cuenta detecciones de datos sensibles por pagina y etiqueta."""
    detections: List[dict] = []

    for page_number in pages:
        page_text = extract_page_text(text, page_number)

        if verbose:
            print(f"\nPagina sensible {page_number} ({len(page_text)} chars)")

        for label, pattern in patterns.items():
            matches = re.findall(pattern, page_text, flags=re.IGNORECASE)
            detections.append({
                "page": page_number,
                "label": label,
                "count": len(matches),
                "matches": matches,
            })
            if verbose:
                print(f"  {label}: {len(matches)}")

    return detections



# --------- ANONIMIZACION ---------

def anonymize_text(
    text: str,
    patterns: Dict[str, str] = PATTERNS_TO_DETECT,
    replacements: Dict[str, str] = REPLACEMENTS,
) -> str:
    """Aplica las sustituciones regex sobre todo el texto."""
    out = text
    for label, pattern in patterns.items():
        replacement = replacements.get(label)
        if replacement is None:
            continue
        out = re.sub(pattern, replacement, out, flags=re.IGNORECASE)
    return out



# --------- VALIDACION ---------

def validate_anonymization(
    text: str,
    patterns: Dict[str, str] = PATTERNS_TO_DETECT,
    verbose: bool = True,
) -> bool:
    """Comprueba que no quede ningun match de los patrones originales.

    Devuelve True si la anonimizacion es completa.
    """
    if verbose:
        print("\n" + "=" * 50)
        print("VALIDACION FINAL ANONIMIZACION")
        print("=" * 50)

    ok = True
    for label, pattern in patterns.items():
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        if verbose:
            print(f"{label}: {len(matches)} -> {matches}")
        if matches:
            ok = False

    return ok



# --------- PIPELINE COMPLETO ---------

def run_anonymize(input_txt: Path, output_txt: Path) -> Path:
    """Ejecuta el pipeline TXT OCR -> TXT anonimizado.

    1. Detecta datos sensibles en las paginas marcadas.
    2. Sustituye los patrones por valores ficticios.
    3. Guarda el TXT anonimizado.
    4. Valida que no quede ningun patron original.

    Devuelve la ruta del fichero anonimizado.
    """
    text = input_txt.read_text(encoding="utf-8")

    # 1. Detectar (informativo)
    detect_sensitive(text)

    # 2. Sustituir
    anonymized = anonymize_text(text)

    # 3. Guardar
    output_txt.parent.mkdir(parents=True, exist_ok=True)
    output_txt.write_text(anonymized, encoding="utf-8")
    print(f"\nOK  Texto anonimizado guardado en: {output_txt}")

    # 4. Validar
    ok = validate_anonymization(anonymized)
    if not ok:
        raise SystemExit("ERROR: quedaron coincidencias sin anonimizar.")

    return output_txt


# --------- CLI---------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Anonimiza el TXT generado por el OCR."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/ocr_output/seguro_completo_ocr.txt"),
        help="TXT con el OCR de entrada.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/anonymized/seguro_completo_anon.txt"),
        help="TXT anonimizado de salida.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_anonymize(args.input, args.output)


if __name__ == "__main__":
    main()
