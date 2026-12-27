# Architecture and trust boundaries

## Trace one request

The browser sends an HttpOnly session cookie to FastAPI. The server looks up the hashed token, expiry, user, current role and workspace. The query schema rejects extra fields, including a user-supplied workspace. The same visibility predicate applies to document lists, retrieval, version reads and citation rechecks.

```mermaid
sequenceDiagram
 participant B as Browser
 participant A as API
 participant D as Database
 participant M as Model
 B->>A: Question and session
 A->>D: Resolve identity and permissions
 A->>M: Embed each clause locally
 A->>D: Read current, authorized candidates
 D-->>A: Text, scores and locators
 A->>M: Rerank small candidate sets locally
 opt Connected model enabled
 A->>M: Question and selected evidence
 M-->>A: Stream quote objects
 end
 A->>D: Verify version, locator and text
 A-->>B: Stream verified quotes or decline
 A->>D: Record turn, evidence and timings
 A-->>B: Final turn
```

Only the optional generation call crosses the model service boundary. Embedding and reranking execute in-process. Search returns candidate snippets and scores directly. Ask applies additional gates and records the result. Conversation history is keyed to the user. The thread identifier only groups messages.

## Storage

| Relation | Invariant |
| --- | --- |
| spaces, users, sessions | A user belongs to one space. Sessions store a token digest and expire after eight hours |
| documents | Stable identifier, workspace, filename, admin-only flag and current version |
| versions | Immutable normalized sections, category, size, digest and timestamp keyed by document and version |
| chunks | Current passages, locator and 384-number vector. The parent document controls visibility |
| turns, evidence | Stored response and all retrieved document IDs, including unused snippets. History checks current permissions again |
| events | Workspace totals and timing inputs. No prompt text or token secrets |
| schema_versions | Applied SQL filenames. Add a new numbered migration for each schema change |

On upload, file validation precedes extraction. PyMuPDF reads pages and sends textless pages to English Tesseract if present. PDF access uses a process lock. Word paragraphs and table rows, CSV rows with headers and blank-line separated text sections keep stable locators. Normalize whitespace, split within each locator, embed batches of 16, then commit the document, version and index together. A failed write rolls back the transaction. Raw source files are discarded. Deletion removes versions, vectors and turns that reference the document. Aggregate events remain. A question that mentions a file without retrieving it may remain in history.

A new version must reuse the same filename and inherit the access flag. Only its vectors are retained. Older text remains available to authorized users through the viewer. Reindexing uses stored extracts. Changing parsers requires reimporting the original data. Changing embedding models requires rebuilding all vectors and checking dimensions.

## Retrieval and generation

- `app/vectors.py` uses token masks, sums contextual token representations and normalizes each vector to unit length. Dividing by token count before normalization would give the same direction. The tokenizer truncates at 256 subword tokens. A long word or code fragment can hit that limit even within 130 words.
- `app/rag.py` removes standalone citation commands, splits up to three question clauses and filters likely injection text. SQLite reads authorized vectors and scores with NumPy. PostgreSQL computes one minus cosine distance with pgvector. Both paths scan eligible rows.
- Semantic mode ranks by cosine. Keyword mode uses the fraction of normalized, non-stopword question terms in the passage. Hybrid mode starts with 0.66 × cosine + 0.34 × term coverage. It reranks a shortlist of at least five where available. The new score blends 75% of that first score with 25% of a clipped, rescaled cross-encoder logit. Scores are ranking signals, not probabilities.
- Clause results are interleaved. A minimum similarity or lexical coverage, ambiguity checks and evidence checks determine eligibility. A strong cross-encoder margin can recover a paraphrase. The guards for pricing and compatibility questions are heuristic. Read `rank` for the exact conditions. The answer generally uses one passage per supported clause. With any unsupported parsed clause it declines. A single clause containing “and” can add evidence for missing terms.
- `answer` offers one generator interface. Offline selection yields stored passages. The HTTP adapter asks for newline-delimited JSON over server-sent events. A model can select exact quotations by index. It cannot supply a filename, arbitrary URL, SQL command or tool call. Unknown indexes, changed quotes and malformed outputs are dropped. The API rereads the permitted source version and checks the locator and text before streaming. The final message adds deterministic citation numbers. A provider outage returns an explicit error and increments failures.

## Security review

Passwords are Argon2id hashes. Session cookies are HttpOnly and SameSite Strict, with a configurable Secure attribute. State changes require a custom header. The server rejects cross-site browser writes, uses parameterized SQL and renders source content as text. The process applies separate rolling login and write limits by client address. The 10 MB file cap and archive, page and section limits reduce accidental overload. Uploaded content is always untrusted.

An attacker can phrase instructions in an unfamiliar way or insert false statements. A regex cannot recognize every language or an instruction spanning chunks. A verifier confirms provenance, not the truth or applicability of the source. Treat an important decision as a reason to inspect the original policy and consult the owner. Add source approval, adversarial tests and human review for sensitive use cases.

The demo account is intentionally shared and grants administrator privileges. Workspace metrics are visible to all members and can reveal aggregate activity. Private mode removes anonymous demo access. Team onboarding is a basic admin-set password flow. No SSO, MFA, recovery, automatic secret rotation or independent security audit is included. The server keeps plaintext extracts and chat payloads in the database. Internal logs use error types only. Disable proxy body logging. See DEPLOYMENT.md.

## Scaling sequence

Measure candidate counts, queue depth and p95 latency before redesigning. Move parsing and OCR into isolated jobs with idempotent tasks. Keep the previous version live until its replacement is complete. Pool PostgreSQL connections. Build separate indexed dense and lexical candidate queries with tenant restrictions inside each. Combine bounded candidates, rerank a small set and verify recall. Cache only with workspace, permission generation and index version in the cache key. Use shared quotas, audited changes and independent evaluation before broad deployment.
