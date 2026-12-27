# Evaluation report

## What was tested

Run `python evaluate.py` from the root. It creates a temporary in-memory SQLite database, constructs real sample files, runs the upload extraction and indexing path, then asks both strategies the same questions as a reader. No live workspace or LLM is used. The report and per-question JSON files in data are regenerated. Timings vary by CPU, model warmup and load.

The core set has 53 answerable and 15 negative cases. The challenge set adds eight answerable paraphrases or combinations and four missing facts. Both collections informed code changes. Treat them as development regression tests. An independent generalization estimate would require new unseen questions.

| Set | Strategy | Recall@5 | Correct citations | Answerable cases correct | Correct abstentions | Mean pipeline time |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Core | Semantic | 100% | 100% | 52/53 | 15/15 | 5.00 ms |
| Core | Hybrid | 100% | 100% | 53/53 | 15/15 | 12.84 ms |
| Challenge | Semantic | 100% | 60% | 1/8 | 3/4 | 6.06 ms |
| Challenge | Hybrid | 100% | 100% | 5/8 | 4/4 | 15.38 ms |

### How to read these numbers

- Each positive case lists a filename, locator and version for each required source. For each question divide the number of required sources found among the first five by the number required. Average over positives for Recall@5. A correct retrieval can still result in an abstention.
- Citation correctness counts emitted citations matching a listed gold source divided by all citations emitted, including citations to unsupported answers. Omissions do not reduce this metric. The separate answer measure catches omissions. The dashboard’s live validity rate checks actual passage existence among candidates sent for final verification. It has no gold labels for user questions.
- Answer correctness requires all expected case-insensitive phrases in the response. Extra claims may escape the check. Human reviewers should examine complete quotes. Negative accuracy is the share of expected abstentions where the assistant returned no quote. Review the three missed positives as over-abstention.
- Mean latency includes local retrieval, reranking if used, selection and formatting. It excludes network, UI, persistence, final HTTP source recheck and optional LLM time. The Analytics page uses timed API work for actual chat requests. Search and benchmark runs do not increment live query volume.
- Local extractive inference uses no generative API. Token totals and dollar costs are unavailable. With a connected model the app stores reported token counts. Costs require both per-million prices and input/output token counts. Missing telemetry remains blank. Local CPU and hosting costs are excluded.

## How the design changed

In the first 68-case run, hybrid answer checks passed 90.6% of answerable cases. Correct abstention was 93.3%. The question “What is the policy?” matched one specific policy. A request to cite the wrong file could also shift retrieval. Adding an ambiguity gate and stripping standalone citation commands improved results. See `data/before.json`.

The next version still got only one of eight harder positive cases right. The correct passages were in the first five, so fetching more passages was unlikely to help. We added a cross-encoder, improved splitting of coordinated phrases and introduced targeted evidence checks. These changes together increased that count to five. This comparison does not isolate one individual change. See `data/pre-rerank.json` and `data/results.json`.

### Three unresolved queries

| Question | Expected | What happened |
| --- | --- | --- |
| What person runs the product design group? | Mina Chen | The design row was retrieved. Evidence confidence stayed too low |
| I am checking in at reception. What identification should I bring? | Photo ID | The visitor policy was present, but the assistant declined |
| Which system tracks incident reports? | Sentinel | The incident paragraph was retrieved but failed selection |

Try “Who leads design?” and “Where do I record security incidents?” to show the distinction between retrieving and accepting a passage. Gather more varied domain phrases and label them independently before changing thresholds again.

## Reproduction and evidence

- Inspect `data/cases.psv` and `data/challenge.psv` with a text editor. Columns use a pipe delimiter. Tildes separate required facts or sources. Blank answers denote expected abstentions. Source labels use filename@locator@version.
- Inspect each `data/cases-*.json` and `data/challenge-*.json` for the predicted answer, expected and retrieved sources, matched citations and timings. Cases include conflicting versions, fake source requests, uploaded instructions and admin-only access. The runner asserts that restricted forecast passages never reach a reader in access cases.
- A fresh Python 3.12 environment installed from requirements-dev.txt passed 30 tests. These comprise 27 backend checks and three Playwright workflows. One Starlette warning concerns future HTTP test client compatibility. Chromium was supplied through CHROME_BIN. A separate local PostgreSQL and pgvector smoke check covered all three strategies, current version citations, history and metrics.
- A real local Qwen2.5 0.5B Instruct model behind llama.cpp streamed verified quotes for VPN reset, learning budget and sick days. The three measured turn times were 1,825, 787 and 640 ms on this machine. Usage counters were unavailable. This checks integration on three questions only. External paid inference, Docker execution, Windows launch and hosted deployment were not verified.

## Next experiment

Freeze the scoring rules. Have another person write 30 novel questions, including changed eligibility, partial matches and malicious content. Ask two reviewers to label the correct supporting passage and whether a complete answer is possible. Compare the two strategies blind. Report the number of unsupported claims and false refusals next to latency and cost. Keep any examples used for tuning out of the final test set.
