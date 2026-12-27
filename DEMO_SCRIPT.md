# Interview demonstration

## Before the call

Start the server and open the dashboard. Confirm 14 documents and 44 chunks in a fresh admin demo. Open System Status and check the model labels. Use fictional content only. Hide unrelated tabs. Keep the assistant screenshot and data/results.json available in case screen sharing fails. Preinstall packages before attempting an offline demo.

## 60-second introduction

“Imagine finding two versions of the same work policy in a shared folder. A fluent answer is risky if you cannot see which version it came from. KnowledgeOS is my portfolio project for making that source visible. It combines a React interface with a Python API. It extracts text from four file types and searches only documents the current user can access. The default mode works locally using two small transformer models and shows the exact supporting text. I also tested a connected language model that returns verifiable quotations. My favorite result came from harder paraphrases. The system retrieved the right source in every answerable case, but the final hybrid strategy answered only five of eight correctly. That distinction helped me understand why retrieval and answer quality need separate tests. Let me show you how a user checks a citation.”

## Three-minute live demo

| Time | Action and narration |
| --- | --- |
| 0:00–0:25 | Show Acme Labs. “These are fictional documents. The activity numbers change when I use the system. This run uses local extraction.” |
| 0:25–0:55 | Click the remote policy suggestion. Open the citation. “This answer points to page one of version two.” Change to version one and show the older rule. |
| 0:55–1:30 | Return to the assistant. Ask “What is the learning budget and how many paid sick days do we get?” Point to $1,200 and 10 days. Open Retrieved passages. Explain why only two snippets were cited. |
| 1:30–1:55 | Ask “What is our stock ticker?” Explain why declining is useful. Mention that an accurate quote can still be irrelevant. |
| 1:55–2:30 | Upload data/practice.txt. Ask “When does the Juniper pilot begin?” Open the new source and point out Section 1. |
| 2:30–3:00 | Open Analytics and compare the two challenge rows. “The extra reranking time helped the difficult cases. These are development examples. My next step is blind evaluation.” |

If a question fails, show the retrieved evidence first. Explain whether extraction, ranking or final selection failed. A clear diagnosis is more useful than repeatedly refreshing the page.

## Five-minute architecture explanation

### Minute 1 · Identity and data

“React manages the dashboard, document library and assistant. One FastAPI process serves the compiled frontend and the API. That keeps requests on one origin and simplifies cookies. The browser submits a random session token. The server looks up its digest and expiration, then joins the account to its workspace and role. Every document query uses this identity. The API does not trust a workspace ID supplied by the browser. Admins can manage documents. Readers can inspect permitted records. I would demonstrate access rules in private mode because the demo has an intentionally shared administrator.”

Show the SQL visibility predicate in app/db.py and the cross-workspace test.

### Minute 2 · Ingestion

“A document has a stable ID and multiple versions. The server validates bytes and type, checks duplicates per workspace, then extracts PDF pages, Word paragraphs or tables, CSV rows or plain-text sections. A textless PDF page goes through OCR. The default window holds up to 130 words with 24 repeated words between adjacent windows. Staying inside a location makes the citation easy to inspect. Embeddings are calculated in batches. The version and current vectors commit together. If processing fails, an earlier version remains usable.”

Point to the viewer. Explain why replacing a handbook does not break a past citation.

### Minute 3 · Retrieval

“The first transformer produces a 384-number vector per question or passage. After normalization the dot product gives cosine similarity. SQLite uses NumPy locally. PostgreSQL uses its vector distance operator. A separate term score measures overlap. Hybrid retrieval weights those scores and sends the strongest candidates to a cross-encoder. That model sees the question and passage together, so it can evaluate their relationship more closely. It would be too expensive to run it against every page at scale.”

Use “yearly allowance for professional education” to illustrate a paraphrase. Switch between semantic and hybrid answers.

### Minute 4 · Answer integrity

“Retrieval proposes evidence. Separate rules decide whether enough support exists. A compound question can require several documents. In offline mode the selected quotes form the response. If a provider is configured it receives only eligible passages and the question. It streams structured quotes. The server verifies each index, matches the complete text, then reopens the authorized source version and location. The file link is constructed from stored metadata. If the service cannot confirm evidence, it declines. Provider outages are recorded as errors so an infrastructure problem does not inflate abstention statistics.”

Demonstrate the difference between a source that exists and a source that answers the question.

### Minute 5 · Measurement and scale

“I would look at retrieval recall, citation precision, answer completeness, correct abstention and response time together. On the 12 harder cases the two strategies retrieved all expected sources within five results. Semantic selection answered one of eight positives. Hybrid selection answered five. Three useful answers were still withheld. That tells me to work on evidence selection and collect blind labels. For thousands of users I would first measure latency by stage, then move OCR to workers, index both search paths and cache only within a permission boundary. I would repeat the same access and quality tests after every change.”

Finish by naming one change you have personally tried and the result you measured.
