# Learn KnowledgeOS by changing it

Start with a local fictional workspace. Keep the application and a second terminal open in the project folder. The fastest way to learn the system is to predict a result, try it, then explain why you were right or wrong.

## 1. Follow a question

Ask “What’s the learning budget?” The answer should contain $1,200. Open the source. The precise locator is paragraph 1 of Learning Benefits.docx.

1. The browser sends a POST request to /api/ask. A REST-style API uses addresses for resources and verbs for actions. GET reads a catalog, POST accepts a new query or file, and DELETE removes a resource. This chat route streams one JSON object per line.
2. FastAPI reads your session. The server finds the user and workspace. A database is a collection of related tables. A primary key identifies one row. A foreign key connects it to a parent. A join follows that relationship. A transaction makes a group of changes succeed or fail together.
3. The server turns your question into an embedding, compares it with authorized document embeddings and combines the result with a keyword score. A second model examines the top candidates more closely.
4. The assistant selects supporting text. With an LLM configured, the service asks for exact quotes. The server checks that the quoted words appear at the specified location in the version you can access. The browser turns that locator into a button.

**Try it.** Open the browser’s Network panel, ask again and find /api/ask. Identify the question, strategy, status messages, source text and version. Never share cookies or network captures from real accounts.

## 2. Understand the AI

**Chunking** divides text into passages that can be searched independently. A 220-word page with a 130-word window and 24-word overlap yields words 1–130 and 107–220. Overlap protects facts near the boundary but repeats work. Here a chunk cannot cross a page or paragraph. If the rule and exception live on separate pages, retrieval may miss one.

**Transformers** use attention to let each token borrow context from nearby and distant tokens. A token is a piece of text, sometimes only part of a word. In “bank account” and “river bank,” surrounding words help distinguish the meaning. The local encoder produces a vector for each token. We sum non-padding vectors and normalize the result into one 384-number embedding.

**Cosine similarity** compares directions. Imagine tiny vectors (1,0), (0.8,0.6) and (0,1). All have length one. Taking a dot product with the first gives 1, 0.8 and 0. The second points more nearly the same way. A similarity of 0.8 is not an 80% probability of truth.

**Vector storage** keeps those numbers beside passage IDs. SQLite persists arrays as JSON and NumPy compares them. PostgreSQL can store typed vectors and calculate distances in the database. The current code examines all visible passages. An approximate nearest-neighbor index would trade some recall for speed.

**Hybrid retrieval** combines a meaning score with exact term overlap. A product code benefits from matching spelling. A paraphrase benefits from semantic similarity. With cosine 0.60 and term coverage 0.50, the initial hybrid score is 0.66 × 0.60 + 0.34 × 0.50 = 0.566. The reranker then reads a question and passage together. This costs more per pair, so it only sees a shortlist.

**RAG** means retrieval-augmented generation. Retrieve evidence first, then use it while producing an answer. The local mode stops at verified extraction. The optional generative model produces a structured selection of quotes. This makes citations easy to audit but limits natural explanation and synthesis.

**Context windows** limit how many tokens a model can read and generate at once. An embedding encoder and a chat model each have their own limit. Adding every file wastes context and risks sending unrelated data. KnowledgeOS limits candidates and retains only eligible evidence for the optional generation call.

**Hallucinations** are plausible statements without adequate support. Rejecting invented quote text removes one failure mode. A real quotation about the Pro plan can still be a poor answer to a question about price. Source validity, relevance and answer completeness are separate checks.

## 3. Find each module

| Code | Job and trade-off | Failure and first debugging step | At larger scale |
| --- | --- | --- | --- |
| web/src/main.tsx and ui.tsx | React manages page, message and form state. Server-rendered pages would reduce client code but need a different streaming flow | If a button seems stuck, inspect the network response and console | Split by route, load history in pages, add accessibility automation |
| web/src/api.ts | A fetch wrapper sends the custom header and decodes streamed lines. A single JSON response is easier but hides progress | If a stream ends abruptly, compare curl -N and proxy buffering | Add cancellation, timeouts and bounded retries for safe reads |
| app/main.py | FastAPI validates schemas and resolves the session before retrieval. Managed identity would simplify recovery and federation | Compare /api/me with the expected role. Inspect 401, 403 and 422 separately | Use SSO, a shared limiter and trace IDs |
| app/db.py and migrations | SQL transactions preserve links from document to versions. A separate vector service adds synchronization work | Check the active database, migration table and visibility predicate | Add connection pooling, backups, tenant-aware indexes and database policies |
| app/ingest.py | Format-specific parsers preserve locators. OCR helps image-only scans but is slower and imperfect | Inspect the normalized viewer, file limits and installed OCR languages | Use isolated workers with a queue, retries and a resource budget |
| app/vectors.py | ONNX runs compact transformers on CPU. A larger hosted encoder may improve language coverage while adding latency and privacy review | Confirm shape, finite values and normalization. Test related and unrelated sentences | Batch embeddings, version model IDs and rebuild indexes in parallel |
| app/rag.py | Visible passages are scored, reranked and checked. A more flexible generator would need stronger factual verification | Compare retrieved and cited passages. A missing candidate is a retrieval issue. A present candidate with no answer points to gating | Measure recall and p95, then introduce bounded indexed candidate search |
| app/seed.py and evaluate.py | Synthetic documents allow repeatable tests without private data. They can overstate real accuracy | Read the per-case JSON, locate the wrong source and reproduce by strategy | Maintain separate development, blind test and production feedback sets |

## 4. Make six small changes

1. **Add a fact.** Upload `data/practice.txt`. Predict the source locator. Ask when Juniper starts and verify Section 1. Duplicate it under a new filename and explain why the digest rejects it.
2. **Change a fact.** Make a copy in another folder with the same name. Change March to April. Open New version in the viewer, upload the copy, and ask again. The new answer should say April. The old turn should still open version 1.
3. **Move a boundary.** Write a 200-word TXT file in one paragraph. Place a rule around word 130. Compare OVERLAP=0 with 24. Restart and reindex after each edit. Count how many chunks contain the complete rule. Keep OVERLAP below CHUNK_WORDS.
4. **Read a vector.** Run the command below. Explain why only a few values are printed and what unit length means.
5. **Evaluate a change.** Save a copy of data/results.json. On a branch, change hybrid weights to 0.50 and 0.50. Run `python evaluate.py` and compare the two tables and missed cases. Restore the weights and regenerate results. Write a paragraph explaining whether the data justify keeping your change.
6. **Test access.** In private mode, add a reader and upload an admin-only document containing a fictional unique phrase. Search as each user and try the document URL directly. Add the scenario to tests/test_backend.py. Run `python -m pytest tests/test_backend.py -q`.

```bash
python -c "from app.vectors import embed; import numpy as np; v=embed(['learning budget'])[0]; print(v.shape,v[:5],np.linalg.norm(v))"
```

## 5. Readiness check

Without looking at the code, draw the path from upload to citation. Name the two models and what each reads. Explain why the harder questions can have perfect top-five recall and incomplete answers. Demonstrate one test you personally modified. Be precise about AI assistance and your own contributions.
