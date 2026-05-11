# Asistente Conversacional de Voz para Seguros del Hogar

Sistema de IA Conversacional **end-to-end por voz** sobre una póliza real de Seguro Multirriesgo del Hogar.

El usuario habla al micrófono, el sistema entiende la intención mediante Dialogflow ES, consulta una base de conocimiento vectorial sobre la póliza mediante RAG y responde por voz sintética.

> **Trabajo de evaluación final** — Máster en IA, Cloud Computing y DevOps · Asignatura "Herramientas de IA Clásica" · Pontia.tech

---

## Arquitectura

```
   Usuario (voz)
        │
        ▼
   Whisper local (STT) ─── transcripción ───┐
                                            │
                                            ▼
                                    Dialogflow ES API
                                            │
                                            │ webhook (intents dinámicos)
                                            ▼
                                       FastAPI ── RAG ──┐
                                                        │
                                                  ┌─────┴─────┐
                                              Qdrant     OpenAI LLM
                                              + Gemini   (gpt-4o-mini)
                                              embeddings
                                                        │
   Usuario (voz)  ◄── edge-tts (TTS) ◄── fulfillmentText ◄┘
```

---

## Características

- **Pipeline RAG completo**: OCR (Azure Document Intelligence) → anonimización por regex → chunking estructural por markdown headers → indexación en Qdrant con embeddings Gemini.
- **Agente Dialogflow ES** con 11 intents personalizados, entidades de sistema (`@sys.date`) y regex (`@fecha`), conversaciones multi-turno con contextos, y gestión de interrupciones.
- **Servicios de voz local/gratuito**: Whisper (faster-whisper) para STT y edge-tts para TTS.
- **Backend RAG**: FastAPI sirve el webhook que Dialogflow invoca para intents dinámicos.

---

## Stack

| Componente | Tecnología |
|---|---|
| OCR | Azure Document Intelligence |
| Anonimización | regex Python |
| Chunking | LangChain `MarkdownHeaderTextSplitter` + `RecursiveCharacterTextSplitter` |
| Embeddings | Google Gemini (`gemini-embedding-001`, 3072 dim) |
| Base vectorial | Qdrant (Docker local) |
| LLM (generación) | OpenAI `gpt-4o-mini` |
| Backend API | FastAPI + Uvicorn |
| Exposición pública | ngrok |
| NLU / orquestación | Dialogflow ES |
| STT | faster-whisper (modelo `small`) |
| TTS | edge-tts (voz `es-ES-AlvaroNeural`) |

---

## Requisitos previos

- **Python 3.13** (probado con 3.13)
- **Docker** y **Docker Compose**
- **Homebrew** (macOS) para instalar dependencias del sistema
- **ffmpeg**: `brew install ffmpeg`
- **Google Cloud SDK** (`gcloud`): `brew install --cask google-cloud-sdk`
- **ngrok**: `brew install ngrok` + cuenta gratuita
- **Cuentas y API keys**:
  - Azure Document Intelligence (para regenerar el OCR si fuera necesario)
  - Google Cloud con un proyecto Dialogflow ES creado
  - Google Generative AI (Gemini) API key
  - OpenAI API key

---

## Instalación

### 1. Clonar y entorno virtual

```bash
git clone <REPO_URL>
cd project
python -m venv .venv
source .venv/bin/activate
```

### 2. Dependencias Python

```bash
pip install -r requirements.txt
```

### 3. Variables de entorno

Crea un fichero `.env` en la raíz a partir de `.env.example`:

```bash
cp .env.example .env
```

Y rellena tus credenciales:

```
# OCR (solo si vas a regenerar el OCR)
AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=...
AZURE_DOCUMENT_INTELLIGENCE_KEY=...

# Embeddings
GOOGLE_API_KEY=...

# LLM
OPENAI_API_KEY=...

# Dialogflow
DIALOGFLOW_PROJECT_ID=tu-proyecto-dialogflow

# Qdrant
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION=seguro_hogar
```

### 4. Autenticación con Google Cloud (para Dialogflow API)

```bash
gcloud auth application-default login
gcloud config set project tu-proyecto-dialogflow
```

### 5. Importar el agente de Dialogflow

En la consola de Dialogflow ES, crear un agente nuevo e importar el ZIP:

```
Settings → Export and Import → IMPORT FROM ZIP → exports/dialogflow_agent.zip
```

---

## Ejecución

Se necesita tener **4 procesos corriendo en paralelo**: Qdrant, FastAPI, ngrok y el cliente de voz.

### Terminal 1 — Qdrant

```bash
docker compose up -d
```

Verifica que está vivo:

```bash
curl http://localhost:6333/collections
```

### Terminal 2 — Indexación (solo la primera vez)

> **Nota**: la póliza original es un documento privado y **no se incluye en el repositorio**. Para reproducir el RAG sobre otro documento, sigue estos pasos. Si tienes el JSONL pre-generado (`data/chunks/seguro_hogar_chunks.jsonl`), salta al paso 3.

```bash
# 1. (Opcional) Regenerar OCR sobre tu propio PDF
python scripts/ocr_pipeline.py

# 2. (Opcional) Anonimizar (se debe ajustar la data exacta a omitir en el documento)
python scripts/anonymize.py

# 3. Persistir chunks
python scripts/persist_chunks.py

# 4. Indexar en Qdrant
python -m scripts.create_index
```

### Terminal 3 — Backend FastAPI

```bash
uvicorn src.api.main:app --reload --port 8000
```

### Terminal 4 — ngrok

```bash
ngrok http 8000
```

Copia la URL pública (`https://xxxx.ngrok-free.dev`) y configúrala en la consola de Dialogflow:

```
Fulfillment → Webhook → URL: https://xxxx.ngrok-free.dev/dialogflow → SAVE
```

### Terminal 5 — Cliente de voz

```bash
python -m scripts.voice_client
```

Flujo:
- Pulsa Enter para empezar a grabar.
- Habla tu pregunta.
- Pulsa Enter para parar.
- Escucha la respuesta del bot.
- Repite hasta decir "adiós".

---

## Estructura del proyecto

```
project/
├── data/
│   ├── raw/                       # PDF original (no committed por privacidad)
│   ├── ocr_output/                # TXT markdown (no committed)
│   ├── anonymized/                # TXT anonimizado (committed para reproducibilidad)
│   └── chunks/                    # JSONL chunks indexables (committed)
├── exports/
│   └── dialogflow_project.zip     # export del agente de Dialogflow
├── notebooks/
│   ├── ocr_test.ipynb             # exploración del pipeline OCR (no committed por datos sensibles en outputs)
│   ├── chunking_test.ipynb        # validación del chunking
│   └── retrieval_test.ipynb       # validación de retrieval y RAG
├── qdrant_config/
│   └── config.yaml                # configuración de Qdrant
├── scripts/
│   ├── ocr_pipeline.py            # PDF → OCR markdown (Azure Document Intelligence)
│   ├── anonymize.py               # anonimización de datos sensibles (regex)
│   ├── chunking.py                # normalización + splitter markdown jerárquico
│   ├── persist_chunks.py          # chunks → JSONL
│   ├── create_index.py            # JSONL → embeddings → Qdrant
│   ├── client.py                  # ⭐ CLIENTE DE VOZ END-TO-END (script principal de la demo)
│   └── test/                      # scripts de prueba aislados por componente
│       ├── es_voices.py           # lista voces disponibles de edge-tts
│       ├── test_stt.py            # prueba de captura + transcripción
│       ├── test_tts.py            # prueba de síntesis + reproducción
│       ├── test_dialogflow.py     # prueba del cliente Dialogflow API
│       └── test_client.py         # prueba integrada del cliente completo
├── src/
│   ├── api/
│   │   └── main.py                # FastAPI app + webhook /dialogflow + /chat + /health
│   ├── services/
│   │   ├── embeddings.py          # cliente Gemini embeddings
│   │   ├── llms.py                # cliente OpenAI LLM
│   │   ├── vector_store.py        # cliente Qdrant
│   │   ├── rag.py                 # cadena RAG con boost del Cuadro de Garantías
│   │   ├── stt.py                 # captura de audio + transcripción Whisper
│   │   ├── tts.py                 # síntesis edge-tts + reproducción
│   │   └── dialogflow_client.py   # cliente Dialogflow API (detect_intent)
│   └── config.py                  # constantes del proyecto
├── docker-compose.yml             # Qdrant en local
├── requirements.txt
├── pyproject.toml                 # metadata mínima + config pytest
├── .env.example                   # plantilla de variables de entorno
├── .gitignore
└── README.md
```

---

## Nota sobre los datos

La póliza original utilizada como base de conocimiento es un documento personal real y **no se incluye en el repositorio por motivos de privacidad**. 

Los chunks anonimizados (data/chunks/seguro_hogar_chunks.jsonl) y el TXT anonimizado completo (data/anonymized/seguro_completo_anon.txt) sí se incluyen en el repositorio para facilitar la reproducibilidad. 

---

## Decisiones técnicas relevantes

- **Markdown como formato OCR**: Azure Document Intelligence con `output_content_format="markdown"` preserva la estructura del documento (encabezados, tablas, figuras), lo que permite chunking semántico por secciones.
- **Estrategia de chunking jerárquica**: `MarkdownHeaderTextSplitter` por secciones IPID + `RecursiveCharacterTextSplitter` para limitar tamaño. Promoción manual de preguntas IPID a headings cuando el OCR no las detecta.
- **Boost del Cuadro de Garantías**: en cada consulta de cobertura, los chunks de páginas 30-31 (contrato específico) se inyectan en contexto **siempre**, independientemente del retrieval semántico, para que el bot distinga "cobertura del producto" vs "cobertura contratada".
- **LLM en OpenAI en vez de Gemini**: por latencia (`gemini-2.5-flash-lite` > 5s) y por las cuotas estrictas del free tier de Gemini incompatibles con el timeout de webhook de Dialogflow ES (5s).
- **Embeddings en Gemini**: la indexación es offline y un solo uso, por lo que la cuota no es problema; permite mantener el coste de embeddings en cero.

---

## Autor

Gloria del Río Márquez