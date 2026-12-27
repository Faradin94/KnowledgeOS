# KnowledgeOS

**Enterprise document intelligence | Retrieval-Augmented Generation (RAG)**

Python · FastAPI · React · TypeScript · PostgreSQL · pgvector · ONNX

A document assistant for teams who need to check the source of a policy before acting on it. Ask about leave, budgets or support procedures and jump directly to the cited version and passage. Acme Labs, the included company, is entirely fictional.

![KnowledgeOS dashboard — light mode](docs/screenshots/dashboard-light.webp)

*Actual KnowledgeOS interface showing a fictional demo workspace, its indexed documents and knowledge-base metrics.*

## Results at a glance

| 30/30 automated tests | 80 evaluation scenarios | 14 fictional documents |
| :---: | :---: | :---: |
| Unit, API, OCR and browser tests | Core and difficult retrieval questions | Multiple file formats and versions |

This project demonstrates document ingestion, local transformer inference, hybrid ranking, versioned citations, role-based access and reproducible evaluation.

| Development benchmark | Semantic | Hybrid + reranking |
| --- | ---: | ---: |
| Core answerable questions | 52/53 | 53/53 |
| Challenging answerable questions | 1/8 | 5/8 |
| Challenging unsupported questions declined | 3/4 | 4/4 |

Both evaluation datasets guided development. See the [full evaluation](EVALUATION.md) for the limitations, per-case results and reproduction steps.

## Demo in under three minutes

### Document-grounded AI assistant

![AI assistant answering a question with a clickable source citation](docs/screenshots/assistant-citation.webp)

The assistant retrieves passages from the indexed document set, answers with references and lets the user inspect supporting sources.

### Analytics and evaluation

![Analytics dashboard showing response timing, citation validity, and development evaluation results](docs/screenshots/analytics.webp)

Workspace activity is shown separately from the reproducible fictional-dataset evaluation. Results are development benchmarks, not independently validated production performance.

### Dark mode

![KnowledgeOS dashboard — dark mode](docs/screenshots/dashboard-dark.webp)

The same responsive workspace supports light and dark themes. [View the mobile layout](docs/mobile.png).

[Architecture](ARCHITECTURE.md) · [Evaluation](EVALUATION.md) · [Demo walkthrough](DEMO_SCRIPT.md) · [Interview preparation](INTERVIEW_GUIDE.md) · [Learning guide](LEARNING_GUIDE.md)

## Start here

This repository includes the compiled UI, full source, test fixtures and results. The first install needs internet for Python packages and the two public transformer models (approximately 48 MB). The download script verifies every model asset against its recorded SHA-256 checksum. Once installed, the default assistant runs locally without API keys. Use Python 3.12 on a 64-bit machine. Development and testing used Linux x86-64.

**Windows** — Clone the repository or extract its Download ZIP archive to a short path such as `C:\Projects`. Open the extracted KnowledgeOS folder and double-click `Start-Windows.cmd`. The launcher calls `py -3.12`, creates an isolated Python environment, installs dependencies, downloads verified models and starts the API. Leave the terminal open. The equivalent manual commands in PowerShell are below.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe fetch_models.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --no-access-log
```

**Linux or macOS** — From the repository root run the following commands.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python fetch_models.py
python -m uvicorn app.main:app --no-access-log
```

Open [KnowledgeOS on localhost](http://127.0.0.1:8000). Stop with Ctrl+C. OCR needs Tesseract with English data on PATH. On Debian or Ubuntu run `sudo apt-get install tesseract-ocr tesseract-ocr-eng`. Other files work without it. For scans on Windows, install Tesseract separately or use Docker.

**Keep the demo on localhost.** Anyone with access to demo mode can open its shared administrator account, including after signing out. Use fictional data and disposable member credentials. Do not use real company data. For an isolated workspace follow [DEPLOYMENT.md](DEPLOYMENT.md) with a fresh database.

## What to try

1. Ask “What’s our remote work policy?” Open the citation. Version 2 gives three remote days with approval. Select version 1 to see the previous one-day rule.
2. Ask “What is the learning budget and how many paid sick days do we get?” Inspect both source documents. Export the answer and its supporting passages.
3. Ask “What is our stock ticker?” Expect an explicit abstention.
4. Upload `data/practice.txt`. Ask “When does the Juniper pilot begin?” Try uploading it a second time. Open its library entry to reindex or delete it.
5. Compare semantic, keyword and hybrid searches. Inspect the Analytics page to separate your activity from the bundled evaluation.

[Mobile layout](docs/mobile.png) · [Architecture](ARCHITECTURE.md) · [Evaluation](EVALUATION.md) · [Interview practice](INTERVIEW_GUIDE.md) · [Demo script](DEMO_SCRIPT.md) · [Learning path](LEARNING_GUIDE.md)

## Design

```mermaid
flowchart TD
  UI["React · TypeScript · Tailwind"] --> API["FastAPI · session and workspace"]
  API --> I["Extract, OCR and chunk"]
  I --> E["MiniLM embeddings"]
  E --> D[("Versions and vectors")]
  API --> R["Authorized retrieval"]
  D --> R
  R --> H["Hybrid scoring and reranking"]
  H --> A{"Answer mode"}
  A --> O["Local extractive selection"]
  A --> M["Streaming LLM"]
  O --> V["Recheck source and version"]
  M --> V
  V --> C["Cited response or abstention"]
```

| Choice | Reason |
| --- | --- |
| React with TypeScript, Tailwind and component CSS | Typed API objects, responsive layouts, accessible controls and local fonts |
| FastAPI and Pydantic | Typed inputs, HTTP API and streaming with the same Python process as inference |
| PostgreSQL with pgvector in Compose | Relational permissions and cosine distance in one query |
| SQLite with NumPy for the quick start | Same schema and local vectors without a database service |
| Custom RAG, ONNX Runtime and two MiniLM models | Inspectable scoring on CPU without a model server |
| PyMuPDF, python-docx, standard CSV reader and Tesseract | Page, paragraph, table and row locators |
| Pytest and Playwright | Verify model behavior, access boundaries and the built UI against an actual server |

## API quick reference

All paths below start with `/api`. Use the same origin, save the `kos` cookie and send `X-KnowledgeOS: 1` on every write including login. The [interactive schema](http://127.0.0.1:8000/api/reference) needs online Swagger assets. Use [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) offline. For writes, use the client or curl with the custom header.

| Method and path | Behavior |
| --- | --- |
| GET /config, /me | Demo availability and current identity |
| POST /demo, /login, /logout | Demo entry, email and password sign-in, session revocation |
| POST /profile, /members | Update name and workspace, or add a member with name, email, password and role |
| GET /docs, /docs/{id}?version=1 | Visible catalog and normalized version text |
| POST /docs | Admin multipart upload with file, category, restricted and optional parent ID for a replacement |
| DELETE /docs/{id}, POST /docs/{id}/reindex | Admin removal or reindexing of current content |
| POST /search, /ask | JSON with question, optional strategy, category, doc_id, thread. Search returns ranked passages. Ask returns newline-delimited JSON with status, then turn or error |
| GET /history, /metrics, /status | Personal turns, workspace activity and bundled results, component checks |

```bash
curl -s -c demo.cookies -X POST -H 'X-KnowledgeOS: 1' http://127.0.0.1:8000/api/demo
curl -N -b demo.cookies -H 'X-KnowledgeOS: 1' -H 'Content-Type: application/json' -d '{"question":"How do I reset my VPN?","strategy":"hybrid"}' http://127.0.0.1:8000/api/ask
```

Keep cookie files private. Delete the temporary cookie file when finished.

## Development and checks

With your Python environment active, install Node 24 for frontend changes. The static bundle is included so ordinary use can skip this step.

```bash
cd web
npm ci
npm run build
cd ..
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m pytest -q
python evaluate.py
```

For development, run the API and `npm run dev` from `web` in separate terminals. Vite proxies API requests to port 8000. Restart the backend after a first build if static files were previously absent. CI builds the frontend, runs tests, evaluates both strategies, checks pgvector and builds the Docker image. The workflow uploads evaluation JSON. It does not publish a server.

**Observed locally** — 30 tests passed, including three Chromium workflows. The PostgreSQL smoke test passed separately. The offline hybrid strategy answered 53/53 answerable core questions and 5/8 harder ones, declining all 19 deliberately unsupported questions. Both sets were used during development. Read [the scoring notes](EVALUATION.md) before interpreting these figures.

## Limits and next steps

This is a portfolio application. The demo has a shared identity. The private configuration still needs a security review before handling confidential content. Queries scan visible chunks, uploads run synchronously and the rate limiter belongs to one process. The server stores normalized text and chat history, with no built-in encryption at rest. The document viewer displays extracted text. It does not reproduce original formatting.

Offline responses are retrieved quotations, never canned answers. With an LLM configured, the provider generates constrained quote selections. The service checks source IDs, text and version before displaying them. A faithful quote can still be irrelevant or false. Filters for common injection phrases miss novel attacks. See [architecture and risks](ARCHITECTURE.md). The models target English. Unicode is accepted, but cross-language accuracy is untested. History organizes independent questions into threads. Context from prior messages is not sent to inference.

Priority improvements include an independently labeled evaluation set, stronger answerability checks, asynchronous ingestion with resource isolation, enterprise SSO, audited role changes, data retention controls and indexed vector and text candidate search.

## Assets and redistribution

The unmodified quantized ONNX files and tokenizers downloaded by `fetch_models.py` come from [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [MS MARCO MiniLM](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L-6-v2). See `models/LICENSE`, `models/SHA256SUMS` and `THIRD_PARTY.md`. Review dependency licenses before distribution.
