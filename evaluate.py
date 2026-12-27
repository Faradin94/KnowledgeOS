"""Rebuild a clean, isolated in-memory benchmark. No connection to live workspaces."""

import csv
import json
import statistics
import time

from app.db import ROOT, connect, migrate
from app.rag import answer, rank, render
from app.seed import seed


def label(p):
    return f"{p['name']}@{p['ref']}@{p['version']}"


def run(c, strategy, suite="cases"):
    details = []
    with (ROOT / f"data/{suite}.psv").open(encoding="utf-8") as stream:
        cases = csv.reader(stream, delimiter="|")
        next(cases)
        for kind, q, facts, gold in cases:
            expected = set(gold.split("~")) if gold else set()
            start = time.perf_counter()
            ranked = rank(c, dict(space="demo", role="reader"), q, strategy, k=5)
            docs = [label(p) for p, _ in ranked]
            src = list(answer(q, ranked, {}, online=False))
            response = render(src)
            ms = round(1000 * (time.perf_counter() - start), 3)
            if kind == "unauthorized":
                assert not any("Executive Forecast" in name for name in docs)
            cited = [label(p) for p in src]
            correct = (
                all(f.lower() in response.lower() for f in facts.split("~"))
                if expected
                else not src
            )
            details.append(
                dict(
                    kind=kind,
                    question=q,
                    expected=gold,
                    retrieved=docs,
                    recall=len(expected.intersection(docs)) / len(expected)
                    if expected
                    else None,
                    cited=cited,
                    correct_cites=sum(n in expected for n in cited),
                    answer=response,
                    correct=correct,
                    ms=ms,
                )
            )

    def pct(x):
        return str(round(100 * x, 1)) + "%"

    negative = [d for d in details if not d["expected"]]
    positive = [d for d in details if d["expected"]]
    report = {
        "dataset": suite,
        "strategy": strategy,
        "cases": len(details),
        "recall@5": pct(statistics.mean(d["recall"] for d in positive)),
        "citations": pct(
            sum(d["correct_cites"] for d in details)
            / max(1, sum(len(d["cited"]) for d in details))
        ),
        "answers": pct(statistics.mean(d["correct"] for d in positive)),
        "abstention": pct(statistics.mean(d["correct"] for d in negative)),
        "mean ms": round(statistics.mean(d["ms"] for d in details), 2),
    }
    print(report)
    for d in details:
        if not d["correct"] or d["correct_cites"] != len(d["cited"]):
            print(d["question"], d["cited"])
    return report, details


if __name__ == "__main__":
    summaries = []
    with connect(":memory:") as c:
        migrate(c)
        seed(c)
        for suite in ("cases", "challenge"):
            for strategy in ("semantic", "hybrid"):
                summary, details = run(c, strategy, suite)
                summaries.append(summary)
                (ROOT / f"data/{suite}-{strategy}.json").write_text(
                    json.dumps(details, indent=2), encoding="utf-8"
                )
    (ROOT / "data/results.json").write_text(
        json.dumps(summaries, indent=2), encoding="utf-8"
    )
