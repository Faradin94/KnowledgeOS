"""Use only with a disposable demo database. No tables are dropped."""

import os
import json

assert os.getenv("DATABASE_URL", "").startswith("postgres")
assert os.getenv("DEMO", "1") == "1"
from fastapi.testclient import TestClient
from app.main import app

with TestClient(app, headers={"X-KnowledgeOS": "1"}) as client:
    client.post("/api/demo").raise_for_status()
    status = client.get("/api/status").json()
    assert "pgvector" in status["Vector store"]
    for strategy in ["keyword", "semantic", "hybrid"]:
        res = client.post(
            "/api/ask",
            json={"question": "What is our remote work policy?", "strategy": strategy},
        )
        turn = json.loads(res.text.splitlines()[-1])["turn"]
        assert "three remote days" in turn["answer"]
        assert turn["sources"][0]["version"] == 2
    assert client.get("/api/history").is_success
    assert client.get("/api/metrics").json()["valid"] == 100
    print("PostgreSQL and pgvector smoke test passed")
