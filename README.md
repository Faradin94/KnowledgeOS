[![KnowledgeOS — Trace an answer to the exact document version. Difficult questions answered correctly, 1 of 8 with semantic search and 5 of 8 with hybrid search and reranking.](overview-card.svg)](#results-at-a-glance)

![FastAPI](https://img.shields.io/badge/FastAPI-00796B?style=flat&logo=fastapi&logoColor=white) ![React](https://img.shields.io/badge/React-15253E?style=flat&logo=react&logoColor=white) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-345779?style=flat&logo=postgresql&logoColor=white) ![pgvector](https://img.shields.io/badge/pgvector-5C4BA4?style=flat) ![Python](https://img.shields.io/badge/Python-244C78?style=flat&logo=python&logoColor=white)

**Which policy is current, and where does it say that?** KnowledgeOS searches documents a reader can access and opens the exact version and passage behind an answer. The included Acme Labs workspace uses fictional data.

[Results](#results-at-a-glance) · [Product tour](#demo-in-under-three-minutes) · [Run locally](#start-here) · [Architecture](#architecture) · [Testing](#development-and-checks) · [Limits](#limits-and-next-steps)

[![KnowledgeOS dashboard with search, recently indexed documents and workspace activity](docs/screenshots/dashboard-light.webp)](docs/screenshots/dashboard-light.webp)

*The demo workspace contains 14 documents. A reader can check a policy, follow its citation and inspect the earlier rule without searching through a shared drive.*

## Results at a glance

**On eight difficult questions, hybrid retrieval with reranking answered five correctly. Semantic search alone answered one.** Both strategies found the required sources in the top five results every time. The remaining challenge was deciding which passages justified an answer.

| Development benchmark | Semantic search | Hybrid + reranking |
| --- | ---: | ---: |
| Core answers correct | 52 / 53 | 53 / 53 |
| Unsupported core questions declined | 15 / 15 | 15 / 15 |
| Challenging answers correct | 1 / 8 | 5 / 8 |
| Unsupported challenge questions declined | 3 / 4 | 4 / 4 |
| Mean challenge pipeline time | 6.06 ms | 15.38 ms |

Hybrid retrieval combines keyword and vector search. Reranking, question splitting and evidence checks changed together. The comparison cannot isolate the effect of any one change. The additional processing also increased local pipeline time. Timings exclude networking, persistence, UI rendering and optional generation.

Both collections guided development. See the [scoring method and three missed answers](EVALUATION.md) and [recorded results](data/results.json).

## Demo in under three minutes

| Team | Question to try | What to verify |
| --- | --- | --- |
| HR | What’s our remote work policy? | Version 2 allows three days with approval. Version 1 allowed one. |
| People operations | What is the learning budget and how many paid sick days do we get? | Check the $1,200 budget and 10 days against two different sources. |
| IT support | How do I reset my VPN? | Open the cited passage and check the procedure. |
| Finance | What is our stock ticker? | The assistant should decline because the documents lack this information. |

### Document-grounded AI assistant

[![KnowledgeOS answering a VPN reset question with a clickable citation](docs/screenshots/assistant-citation.webp)](docs/screenshots/assistant-citation.webp)

Open a citation to inspect the source, then compare it with the other retrieved passages. For a multi-part question, export the answer with its supporting evidence.

<details>
<summary><strong>More screens</strong> · Analytics, dark mode and mobile</summary>

### Analytics and evaluation

[![Analytics showing response timing, citation validity and development benchmarks](docs/screenshots/analytics.webp)](docs/screenshots/analytics.webp)

Workspace activity and the reproducible evaluation use separate measurements. Live citation validity checks whether a passage exists. Benchmark correctness compares the selected sources against labeled answers.

### Dark mode

[![KnowledgeOS document dashboard in dark mode](docs/screenshots/dashboard-dark.webp)](docs/screenshots/dashboard-dark.webp)

<a href="docs/mobile.png"><img src="docs/mobile.png" width="230" alt="KnowledgeOS mobile workspace"></a>

</details>

[Demo walkthrough](DEMO_SCRIPT.md) · [Architecture and trust boundaries](ARCHITECTURE.md) · [Evaluation report](EVALUATION.md) · [Deployment guide](DEPLOYMENT.md)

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

Use the questions in the [product tour](#demo-in-under-three-minutes), then add a new document.

1. Upload [practice.txt](data/practice.txt) and ask “When does the Juniper pilot begin?” Check the cited section for 15 March.
2. Try uploading the file again. Open the library entry to reindex or delete it.
3. Compare keyword, semantic and hybrid search. Open Analytics to see how your workspace activity differs from the bundled benchmark.

## Architecture

### Design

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

### Engineering decisions

- **Outdated policies.** Only the current version contributes search vectors. Older text remains available to authorized readers for comparison. The server checks the passage, locator and version again before returning a citation.
- **Paraphrases and exact terms.** Hybrid scoring starts with 66% cosine similarity and 34% keyword coverage. A cross-encoder then scores shortlisted passages against the question. The resulting ranking score does not measure the probability that an answer is true.
- **Missing evidence.** The selector may decline even when retrieval succeeds. For “Which system tracks incident reports?” the correct paragraph reached the shortlist, but the assistant declined. Reviewing this failure separately from retrieval makes it easier to decide what to change.
- **Model access.** The default path selects quotations locally. An optional connected model receives the question and selected evidence. Review the provider’s data handling before enabling it.

[Inspect the request flow and storage model](ARCHITECTURE.md) · [Compare the earlier retrieval run](data/pre-rerank.json)

### Technology stack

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

For development, run the API and `npm run dev` from `web` in separate terminals. Vite proxies API requests to port 8000. Restart the backend after a first build if static files were previously absent. The CI workflow is configured to build the frontend, run tests, evaluate both strategies, check pgvector, build a Docker image and upload evaluation JSON. It leaves deployment to the operator.

### Recorded development checks

| Check | Result | What it covers |
| --- | --- | --- |
| Backend | 27 passed | Unit, API and document processing behavior, including OCR |
| Browser | 3 passed | Chromium workflows using Playwright |
| PostgreSQL and pgvector | Separate smoke check passed | Search strategies, current citations, history and metrics |
| Offline evaluation | 80 questions per strategy | 61 answerable questions and 19 missing facts across both sets |
| Optional local model | 3 requests streamed verified quotations | Qwen2.5 0.5B Instruct via llama.cpp |

The 30 automated tests and the 80 evaluation questions measure different things. Hybrid selection correctly declined all 19 unsupported questions and missed three answerable ones. The answer check requires expected phrases and can miss extra claims. Inspect full quotations when reviewing results.

The [evaluation report](EVALUATION.md) documents the Linux development run. Windows launch, Docker execution, hosted deployment and paid inference remain unverified in that report. Running `python evaluate.py` regenerates the evaluation files using a temporary database.

## Limits and next steps

This is a portfolio application. The demo has a shared identity. The private configuration still needs a security review before handling confidential content. Queries scan visible chunks, uploads run synchronously and the rate limiter belongs to one process. The server stores normalized text and chat history, with no built-in encryption at rest. The document viewer displays extracted text. It does not reproduce original formatting.

Offline responses quote retrieved passages. With an LLM configured, the provider generates constrained quote selections. The service checks source IDs, text and version before displaying them. A faithful quote can still be irrelevant or false. Filters for common injection phrases miss novel attacks. See [architecture and risks](ARCHITECTURE.md). The models target English. Unicode is accepted, but cross-language accuracy is untested. History organizes independent questions into threads. Context from prior messages is not sent to inference.

Priority improvements include an independently labeled evaluation set, stronger answerability checks, asynchronous ingestion with resource isolation, enterprise SSO, audited role changes, data retention controls and indexed vector and text candidate search.

## Assets and redistribution

The unmodified quantized ONNX files and tokenizers downloaded by `fetch_models.py` come from [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [MS MARCO MiniLM](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L-6-v2). See `models/LICENSE`, `models/SHA256SUMS` and [third-party notices](THIRD_PARTY.md). Review dependency licenses before distribution.

## Further reading

[Learning guide](LEARNING_GUIDE.md) · [Three-minute demonstration](DEMO_SCRIPT.md)

The public repository includes the application source, compiled UI, fixtures and evaluation results. For a technical walkthrough, ask to compare search results with the final citation checks.

---

[Fardin Awati](https://github.com/Faradin94) · Applied AI engineering · India · [LinkedIn](https://www.linkedin.com/in/mr-fardin-a-47b167175) · [Discuss KnowledgeOS](mailto:fardinawati82@gmail.com?subject=KnowledgeOS%20walkthrough)

<sub>© 2026 Fardin Awati. Third-party materials retain their original licenses.</sub>
