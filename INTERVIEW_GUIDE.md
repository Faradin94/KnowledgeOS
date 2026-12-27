# KnowledgeOS interview practice

Use the introduction and timed walkthroughs in DEMO_SCRIPT.md. Try each question aloud before reading the answer. Use the core answer, one code reference and one limitation. Adapt each answer to what you have personally verified.

## 30 project questions

### 1. What business problem does KnowledgeOS solve?

It helps employees find evidence in scattered company documents. A user can inspect which version supports a claim before acting on it.

### 2. Why choose RAG over fine-tuning?

Policy facts change frequently. Replacing a document and rebuilding its vectors is straightforward and preserves citations. Fine-tuning is useful for changing model behavior, but it does not by itself supply current sources or permission checks.

### 3. What happens during ingestion?

The app checks the file, extracts text with locators, normalizes whitespace, forms overlapping passages and embeds them. A database transaction commits the new version and its search index together.

### 4. Which file types work?

PDF, DOCX, UTF-8 CSV with headers and UTF-8 TXT. CSV columns are paired with values so a row still makes sense in isolation. DOCX tables use row references.

### 5. How do scanned PDFs work?

If PyMuPDF finds no text on a page, the server renders a bounded grayscale image and calls English Tesseract. A scan with a small existing text layer can escape this fallback. Always check extracted text.

### 6. What is an embedding?

It is a numerical representation of text learned by a model. The MiniLM encoder creates 384 values. Similar meanings often point in similar directions.

### 7. How does vector search work?

Embed the question with the document encoder. Compare its vector to authorized passage vectors. Rank by similarity. The local path uses normalized dot products and the PostgreSQL path uses pgvector cosine distance.

### 8. How does chunk size affect retrieval?

Small passages isolate details but can lose exceptions. Large passages retain context but dilute the matching signal. A 130-word default is a starting hypothesis. I would compare several sizes on long documents.

### 9. Why overlap chunks?

Rules can straddle a boundary. Repeating 24 words reduces that risk and increases storage and duplicate evidence. Here overlap stays inside a locator.

### 10. What is the difference between semantic and keyword retrieval?

Semantic retrieval can connect “airfare” to “flights.” Keyword matching highlights an exact product code. The keyword strategy here is normalized term coverage, a simpler method than BM25.

### 11. How does hybrid scoring work?

The initial score combines 66% cosine and 34% lexical coverage. The shortlist then blends that score with a cross-encoder signal. These weights are tunable engineering choices.

### 12. Why rerank?

An embedding is computed separately for each text. A cross-encoder sees the pair together. The extra computation is manageable on a shortlist and helped harder paraphrases in these tests.

### 13. What is a transformer?

A neural network that learns relationships among tokens through attention. This project uses encoder models for matching. A connected generative model can also produce structured text one token at a time.

### 14. How does the app detect unsupported answers?

It checks retrieval strength, ambiguity, some question-specific evidence requirements and quote provenance. No acceptable evidence yields an abstention. The rules can miss subtle mismatches.

### 15. What makes a citation verifiable?

The app stores a stable document ID, version number, location and text. It compares the quote against the authorized version before display and constructs its own viewer link.

### 16. What if an old policy conflicts with a new one?

Only the active version's chunks compete in search. Old versions remain readable for previous citations. Conflicts between two separate active documents still require human judgment.

### 17. How do you answer a question spanning several documents?

The ranker splits common compound questions, retrieves evidence per clause and interleaves the results. Ask about learning funds and paid sick days to see two citations. Complex dependencies remain difficult.

### 18. What happens without an API key?

Both local transformer models still run. The answer is selected from real passages. There is no table of prewritten answers and no generative API call.

### 19. What changes with a connected LLM?

The adapter sends the question and eligible text to a streaming chat endpoint. It accepts only exact source selections. This constrains rewriting and reduces the risk of unsupported prose.

### 20. What is a context window?

A model can process a limited number of tokens at once. Too much context can cause truncation or extra cost. The service narrows context through retrieval before generation.

### 21. How do you prevent unauthorized retrieval?

The server resolves the account and adds workspace and role conditions to SQL before ranking. It applies access checks again on direct reads, history and citation verification. UI visibility alone cannot secure content.

### 22. How are passwords and sessions handled?

The service uses Argon2id for passwords. It gives the browser a random HttpOnly cookie and stores its digest and expiry on the server. Logout deletes that session.

### 23. What is prompt injection here?

A document may contain instructions aimed at the model. The service filters common patterns, labels evidence as data, offers no action tools and checks outputs. A novel instruction or misleading source still needs review.

### 24. Why PostgreSQL and pgvector?

They let the system keep metadata, permissions, transactions and vector operations together. SQLite is an easier laptop option. Both implementations currently scan authorized passages.

### 25. Why FastAPI?

It integrates Python inference code, request validation, dependency-based authorization, generated API schemas and streaming responses. Heavy OCR should move to a worker under concurrent load.

### 26. Why React and TypeScript?

Multiple views share user, document and chat state. Typed API objects catch mismatched properties at build time. Browser tests still verify real network and rendering behavior.

### 27. How do you handle duplicates?

The backend computes a digest of file bytes and enforces uniqueness inside a workspace. Re-exporting identical text can change the bytes. Detecting near-duplicates would need normalized text or similarity checks.

### 28. How did you test accuracy?

I would show the 68 core and 12 challenge cases, the expected facts and the per-case predictions. Recall, emitted citation precision, answer correctness and correct abstention tell different parts of the story. Both sets guided development.

### 29. How do you measure latency and cost?

A monotonic timer measures retrieval and total query work. A provider can return token usage. Estimated cost uses input and output counts multiplied by their respective per-million prices. Missing counters stay unavailable.

### 30. What is the largest remaining weakness?

The assistant sometimes finds strong evidence and declines. It missed three harder paraphrases. I would label more unseen cases and test answerability before adjusting thresholds.

## 10 advanced questions

### 31. How would you scale to thousands of users?

Measure load first. Queue ingestion, pool connections and introduce indexed dense and lexical candidate retrieval constrained by workspace. Batch reranking, use shared quotas and load-test p95 latency and permission isolation.

### 32. How would you migrate the embedding model?

Build a second index with a new model identifier and dimensions. Backfill documents, compare recall and failure rates, then atomically switch both query and document encoding. Retain the old path for rollback.

### 33. Why might approximate vector search hurt tenant isolation or recall?

A global shortlist followed by filtering can contain too few authorized results. Keep permissions in the retrieval query, evaluate tenant-aware partitioning and increase candidate breadth only after measuring recall. Never expose raw global candidates.

### 34. What alternative can combine incompatible retrieval scores?

Reciprocal rank fusion adds a contribution based on position in each ranking. It avoids directly comparing incompatible score scales. Test it against the current weighted scheme using the same candidate and latency budget.

### 35. How would you calibrate abstention?

Label answerable and unanswerable examples separately. Plot the trade-off between false answers and missed answers across thresholds. Select a point based on business consequences, then evaluate once on an untouched set.

### 36. How can Recall@5 be perfect while answers fail?

Recall credits a correct snippet anywhere in the first five. The answer stage may choose the wrong top result or reject all evidence. The harder set demonstrates that distinction directly.

### 37. How would you prevent stale cache leaks?

Include workspace, authorized identity or role, permission revision, document index version, strategy and model version in the key. Recheck permissions on hits and invalidate on changes. The current app intentionally does not cache answers.

### 38. How would you handle concurrent updates?

Use row locks or optimistic version comparisons, unique constraints and a transaction. PostgreSQL locks the document on replacement. At scale I would build the new index separately and swap the active pointer only after validation.

### 39. What would you change for multilingual retrieval?

Choose a multilingual embedding model and reranker, rebuild vectors, add language-specific OCR data and evaluate across language pairs. A multilingual chat model cannot recover a source that retrieval never found.

### 40. How would you evaluate a freer generative answer?

Split answers into factual claims. Have reviewers label each claim as supported, contradicted or missing in its cited sources. Measure completeness separately. Compare automated judgments against people before relying on them.

## 10 debugging scenarios

### 41. A PDF opens normally but returns no text. What do you inspect?

Check whether it is a scan, encrypted or over the page limit. Confirm English OCR data and inspect the page extraction. Reproduce with a one-page scan and the OCR unit test.

### 42. The latest policy still gives an old answer. Where do you start?

Check whether the user opened an old conversation. Inspect the cited version, the active document version and the filename. A renamed upload may have become a second active document.

### 43. A reader can see a restricted file. What is your first action?

Contain exposure and suspend the affected route. Check whether the session is the shared demo administrator. Trace SQL access checks including history, assess affected records and add a regression test before reopening access.

### 44. Costs appear blank after several questions. Is billing broken?

Check the current mode. Local extraction has no provider usage. In connected mode confirm the provider returned counters, STREAM_USAGE is supported and both price settings are populated.

### 45. A model replies but the UI declines. Why?

Check candidate eligibility, then inspect the structured output using synthetic inputs. A wrong index, changed whitespace in a quote, malformed JSON or nonexistent locator can make verification fail.

### 46. A question is fast locally but slow after deployment. How do you isolate it?

Compare retrieval and total timing. Measure database query and model service time separately. Verify network distance, CPU saturation, connection setup and whether a reverse proxy buffers streaming responses.

### 47. Duplicate files appear under different names. Why?

Compare their byte digests and workspace IDs. A file export can change timestamps or metadata. Decide whether a normalized text digest should warn the user without erasing legitimate versions.

### 48. Keyword search succeeds but semantic search misses an acronym. What next?

Inspect tokenization, embedding truncation and exact term coverage. Try hybrid search. Add a business-approved acronym expansion and measure its effect on unrelated queries before adopting it.

### 49. A correct passage ranks first but no answer appears. What next?

Inspect the per-clause acceptance flags, ambiguity rules and reranking margin. Compare the observed values with a labeled positive and negative example. Lowering one global threshold can create unsupported answers elsewhere.

### 50. A release passes unit tests but uploads fail in the browser. How do you investigate?

Inspect HTTP status, multipart field names, custom headers and proxy size limits. Run the browser upload test against the built assets. Compare the deployed version and server OCR dependencies with the test environment.

## Three résumé bullets

Use these after you can demonstrate the work. Describe AI assistance accurately and include only contributions you understand and can defend.

- Built an AI-assisted document search portfolio project using React, FastAPI, PostgreSQL and pgvector, with versioned citations across PDF, DOCX, CSV and TXT inputs.
- Compared semantic and reranked hybrid retrieval on 80 fictional cases. Hybrid answered 5 of 8 difficult positive cases versus 1 of 8 for the semantic baseline on the development challenge set.
- Verified document processing, access restrictions and end-to-end workflows with 30 passing automated tests, including three browser tests and an OCR check.
