"""KnowledgeOS HTTP API and same-origin web UI."""

import hashlib
import json
import logging
import os
import secrets
import shutil
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Literal

from argon2.exceptions import VerificationError
from fastapi import Depends, FastAPI, Form, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import rag, vectors
from .db import (
    FROM_DOCS,
    PH,
    ROOT,
    VISIBLE,
    access,
    add_user,
    connect,
    fail,
    get_doc,
    key,
)
from .ingest import MAX, index, save
from .seed import setup


@asynccontextmanager
async def lifespan(app):
    setup()
    yield


app = FastAPI(title="KnowledgeOS", lifespan=lifespan, docs_url="/api/reference")
log = logging.getLogger("knowledgeos")
DEMO = os.getenv("DEMO", "1") == "1"
SECURE = os.getenv("SECURE_COOKIE") == "1"
LIMITS = defaultdict(deque)
lock = threading.Lock()
DUMMY = PH.hash(secrets.token_hex(24))


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Login(BaseModel):
    email: str = Field(max_length=160)
    password: str = Field(max_length=256)


class Member(Login):
    name: str = Field(min_length=1, max_length=60)
    role: Literal["admin", "reader"]


class Profile(Input):
    name: str = Field(min_length=1, max_length=60)
    workspace: str = Field(min_length=1, max_length=60)


class Query(Input):
    question: str = Field(min_length=1, max_length=800)
    strategy: Literal["hybrid", "keyword", "semantic"] = "hybrid"
    category: str = Field(default="", max_length=60)
    doc_id: str = Field(default="", max_length=50)
    thread: str = Field(default="", max_length=50)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {"detail": "Invalid or missing fields. Check lengths, file and field types."},
        422,
    )


@app.middleware("http")
async def boundary(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and request.method != "GET":
        if (
            request.headers.get("x-knowledgeos") != "1"
            or request.headers.get("sec-fetch-site") == "cross-site"
        ):
            return JSONResponse({"detail": "Same-origin API request required."}, 403)
        size = request.headers.get("content-length", "")
        if size and (not size.isdigit() or int(size) > MAX + 65536):
            return JSONResponse({"detail": "Request too large."}, 413)
        bucket = "login" if path in ["/api/login", "/api/demo"] else "write"
        with lock:
            hits = LIMITS[(request.client.host if request.client else "", bucket)]
            now = time.monotonic()
            while hits and hits[0] < now - 60:
                hits.popleft()
            if len(hits) >= (12 if bucket == "login" else 60):
                return JSONResponse(
                    {"detail": "Too many requests. Retry in one minute."}, 429
                )
            hits.append(now)
    try:
        r = await call_next(request)
    except Exception as exc:
        log.error("request failure %s", type(exc).__name__)
        return JSONResponse(
            {"detail": "Service unavailable. Check server configuration."}, 503
        )
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
        if path != "/api/reference"
        else "frame-ancestors 'none'"
    )
    if path.startswith("/api"):
        r.headers["Cache-Control"] = "no-store"
    return r


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def lookup(c, uid):
    u = c.one(
        "select u.id,u.space,u.role,u.name,u.email,s.name as workspace from users u join spaces s on s.id=u.space where u.id=?",
        uid,
    )
    if u:
        u.update(
            demo=u["space"] == "demo",
            mode="LLM · verified quotes" if rag.MODEL else "Offline",
        )
    return u


def session(c, res, uid):
    token = secrets.token_urlsafe(32)
    c.run("delete from sessions where expires<?", time.time())
    c.run(
        "insert into sessions values(?,?,?)",
        token_hash(token),
        uid,
        time.time() + 28800,
    )
    res.set_cookie(
        "kos", token, max_age=28800, secure=SECURE, httponly=True, samesite="strict"
    )
    return lookup(c, uid)


@app.get("/api/me")
def me(request: Request):
    with connect() as c:
        s = c.one(
            "select uid from sessions where token=? and expires>?",
            token_hash(request.cookies.get("kos", "")),
            time.time(),
        )
        if s:
            u = lookup(c, s["uid"])
            if u and (DEMO or not u["demo"]):
                return u
    return None


def user(u=Depends(me)):
    if not u:
        fail("Please sign in.", 401)
    return u


def admin(u=Depends(user)):
    if u["role"] != "admin":
        fail("Administrator required.", 403)
    return u


@app.get("/api/config")
def config():
    return {"demo": DEMO}


@app.post("/api/demo")
def demo(response: Response):
    if not DEMO:
        fail("Demo is disabled.", 403)
    with connect() as c:
        return session(c, response, "demo-admin")


@app.post("/api/login")
def login(info: Login, response: Response):
    with connect() as c:
        row = c.one("select * from users where email=?", info.email.strip().lower())
        try:
            PH.verify(row["password"] if row else DUMMY, info.password)
        except VerificationError:
            fail("Invalid email or password.", 401)
        if not row or (row["space"] == "demo" and not DEMO):
            fail("Invalid email or password.", 401)
        return session(c, response, row["id"])


@app.post("/api/logout")
def logout(request: Request, response: Response):
    with connect() as c:
        c.run(
            "delete from sessions where token=?",
            token_hash(request.cookies.get("kos", "")),
        )
    response.delete_cookie("kos")
    return True


@app.post("/api/profile")
def profile(data: Profile, u=Depends(user)):
    with connect() as c:
        c.run("update users set name=? where id=?", data.name, u["id"])
        if u["role"] == "admin":
            c.run("update spaces set name=? where id=?", data.workspace, u["space"])
        return lookup(c, u["id"])


@app.post("/api/members")
def members(info: Member, u=Depends(admin)):
    with connect() as c:
        add_user(c, u["space"], info.email, info.name, info.password, info.role)
    return True


@app.get("/api/docs")
def library(u=Depends(user)):
    with connect() as c:
        return c.all(
            "select d.id,d.name,d.restricted,d.version,v.category,v.created,v.size,(select count(*) from chunks x where x.doc=d.id) as count "
            + FROM_DOCS
            + " where "
            + VISIBLE
            + " order by v.created desc",
            *access(u),
        )


@app.post("/api/docs")
def upload(
    file: UploadFile,
    category: str = Form(...),
    restricted: bool = Form(False),
    parent: str = Form(""),
    u=Depends(admin),
):
    with connect() as c:
        return save(
            c,
            u,
            file.filename or "",
            file.file.read(MAX + 1),
            category,
            restricted,
            parent,
        )


@app.get("/api/docs/{doc}")
def view(doc: str, version: int | None = None, u=Depends(user)):
    with connect() as c:
        row = get_doc(c, u, doc)
        info = c.one(
            "select category,version,created,size,parts from versions where doc=? and version=?",
            doc,
            version or row["version"],
        )
        if not info:
            fail("Version not found.", 404)
        row.update(info)
        row["parts"] = json.loads(row["parts"])
        row["versions"] = [
            v["version"]
            for v in c.all(
                "select version from versions where doc=? order by version desc", doc
            )
        ]
        return row


@app.post("/api/docs/{doc}/reindex")
def reindex(doc: str, u=Depends(admin)):
    with connect() as c:
        row = get_doc(c, u, doc, lock=True)
        parts = c.one(
            "select parts from versions where doc=? and version=?", doc, row["version"]
        )
        index(c, doc, json.loads(parts["parts"]))
    return True


@app.delete("/api/docs/{doc}")
def remove(doc: str, u=Depends(admin)):
    with connect() as c:
        get_doc(c, u, doc)
        c.run(
            "delete from turns where id in (select turn from evidence where doc=?)", doc
        )
        c.run("delete from documents where id=?", doc)
    return True


@app.post("/api/search")
def search(q: Query, u=Depends(user)):
    with connect() as c:
        return [
            p for p, _ in rag.rank(c, u, q.question, q.strategy, q.category, q.doc_id)
        ]


@app.get("/api/history")
def history(u=Depends(user)):
    with connect() as c:
        rows = c.all(
            """select t.payload from turns t where t.uid=? and not exists (
  select 1 from evidence e join documents d on e.doc=d.id where e.turn=t.id and not ("""
            + VISIBLE
            + """)) order by t.created""",
            u["id"],
            *access(u),
        )
        return [json.loads(r["payload"]) for r in rows]


def line(**payload):
    return json.dumps(payload) + "\n"


def source_exists(c, u, p):
    row = c.one(
        "select v.parts from documents d join versions v on v.doc=d.id where d.id=? and v.version=? and "
        + VISIBLE,
        p["id"],
        p["version"],
        *access(u),
    )
    return bool(
        row
        and any(
            part["ref"] == p["ref"] and p["text"] in part["text"]
            for part in json.loads(row["parts"])
        )
    )


def record(c, u, q, start, rt, sources, usage, failed, checks=0):
    tokens, cost = rag.metering(usage)
    c.run(
        "insert into events values(?,?,?,?,?,?,?,?,?,?,?)",
        u["space"],
        time.time(),
        q.strategy,
        rag.elapsed(start),
        rt,
        int(failed),
        int(not sources and not failed),
        len(sources),
        checks,
        tokens,
        cost,
    )


@app.post("/api/ask")
def ask(q: Query, u=Depends(user)):
    def events():
        start = time.perf_counter()
        rt = None
        usage = {}
        checks = 0
        sources = []
        try:
            yield line(status="Searching authorized passages…")
            with connect() as c:
                ranked = rag.rank(c, u, q.question, q.strategy, q.category, q.doc_id)
            rt = rag.elapsed(start)
            passages = [p for p, _ in ranked]
            yield line(status="Checking evidence…")
            sources = []
            for p in rag.answer(q.question, ranked, usage):
                checks += 1
                with connect() as check:
                    if p not in passages or not source_exists(check, u, p):
                        continue
                sources.append(p)
                yield line(status=rag.render(sources))
            turn = dict(
                question=q.question,
                thread=q.thread or key(),
                mode=u["mode"],
                answer=rag.render(sources),
                ms=rag.elapsed(start),
                sources=sources,
                passages=passages,
            )
            with connect() as c:
                tid = key()
                c.run(
                    "insert into turns values(?,?,?,?)",
                    tid,
                    u["id"],
                    time.time(),
                    json.dumps(turn),
                )
                for doc in {p["id"] for p in passages}:
                    get_doc(c, u, doc)
                    c.run("insert into evidence values(?,?)", tid, doc)
                record(c, u, q, start, rt, sources, usage, False, checks)
            yield line(turn=turn)
        except Exception as exc:
            log.error("answer failed %s", type(exc).__name__)
            with connect() as c:
                record(c, u, q, start, rt, sources, usage, True, checks)
            yield line(
                error="Could not verify an answer. Check the model connection and retry."
            )

    return StreamingResponse(
        events(), media_type="application/x-ndjson", headers={"X-Accel-Buffering": "no"}
    )


@app.get("/api/metrics")
def metrics(u=Depends(user)):
    with connect() as c:
        rows = library(u)
        m = c.one(
            """select count(*) as queries,coalesce(sum(failed),0) failed,coalesce(sum(abstained),0) abstained,
   avg(ms) as ms,avg(retrieval) as retrieval,sum(tokens) as tokens,sum(cost) as cost,
   100.0*sum(valid)/nullif(sum(cited),0) as valid from events where space=?""",
            u["space"],
        )
        for field in ["ms", "retrieval", "valid", "cost"]:
            if m[field] is not None:
                m[field] = round(float(m[field]), 8 if field == "cost" else 1)
        m["comparisons"] = c.all(
            "select strategy,count(*) as queries,cast(avg(ms) as integer) as mean_ms,sum(abstained) as abstentions,sum(failed) as failures from events where space=? group by strategy",
            u["space"],
        )
        report = ROOT / "data/results.json"
        m.update(
            indexed=len(rows),
            chunks=sum(r["count"] for r in rows),
            evaluation=json.loads(report.read_text()) if report.exists() else [],
        )
        return m


@app.get("/api/status")
def status(u=Depends(user)):
    vectors.model()
    vectors.model("rerank")
    with connect() as c:
        c.one("select 1 as ok")
        return {
            "Database": "Connected",
            "Vector store": "PostgreSQL + pgvector" if c.pg else "SQLite + NumPy",
            "Embedding model": "MiniLM · 384 dimensions · loaded",
            "Hybrid reranker": "MS MARCO MiniLM · loaded",
            "PDF OCR": "Tesseract installed"
            if shutil.which("tesseract")
            else "Unavailable",
            "Answer engine": u["mode"]
            + (" · configured, not probed" if rag.MODEL else " · extractive"),
            "Workspace": "Shared demo · fictional data only"
            if u["demo"]
            else "Private",
        }


if (ROOT / "web/dist").exists():
    app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True), name="frontend")
