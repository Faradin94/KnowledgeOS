"""Parse original bytes once. Keep normalized sections and current index separately."""

import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import threading
import time
import zipfile
from pathlib import Path

import pymupdf
from docx import Document
from fastapi import HTTPException

from .db import fail, get_doc, key
from .vectors import embed

MAX = 10 * 1024 * 1024
SIZE = int(os.getenv("CHUNK_WORDS", "130"))
OVERLAP = int(os.getenv("OVERLAP", "24"))
if not 0 <= OVERLAP < SIZE <= 200:
    raise ValueError("Choose 0 <= OVERLAP < CHUNK_WORDS <= 200")
PDF_LOCK = threading.Lock()
CATEGORIES = ["People", "IT & Security", "Product", "Finance", "Operations", "Other"]


def pdf_parts(raw):
    with PDF_LOCK, pymupdf.open(stream=raw, filetype="pdf") as pdf:
        if pdf.needs_pass or len(pdf) > 100:
            fail("Use an unlocked PDF with at most 100 pages.")
        for i, page in enumerate(pdf):
            text = page.get_text().strip()
            if not text:
                if not shutil.which("tesseract"):
                    fail("Scanned page detected. Install Tesseract with English data.")
                zoom = min(2.5, 2600 / max(page.rect.width, page.rect.height))
                pix = page.get_pixmap(
                    matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csGRAY
                )
                text = subprocess.run(
                    ["tesseract", "stdin", "stdout", "-l", "eng"],
                    input=pix.tobytes("png"),
                    capture_output=True,
                    timeout=20,
                    check=True,
                ).stdout.decode()
            yield f"Page {i + 1}", text


def extract(name, raw):
    ext = Path(name).suffix.lower()
    if not raw or len(raw) > MAX:
        fail("Select a nonempty file up to 10 MB.", 413)
    if not re.fullmatch(r"[^/\\\x00-\x1f]{1,140}", name) or ext not in (
        ".docx",
        ".pdf",
        ".txt",
        ".csv",
    ):
        fail("Use a valid PDF, DOCX, CSV or TXT filename.")
    try:
        if ext == ".pdf":
            if not raw.startswith(b"%PDF-"):
                fail("Invalid PDF.")
            parts = list(pdf_parts(raw))
        elif ext == ".docx":
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if (
                    len(z.infolist()) > 1500
                    or sum(i.file_size for i in z.infolist()) > 35 * 1024**2
                    or any("vbaproject" in i.filename.lower() for i in z.infolist())
                ):
                    fail("Unsupported or oversized Word archive.")
            doc = Document(io.BytesIO(raw))
            parts = [
                (f"Paragraph {i}", p.text) for i, p in enumerate(doc.paragraphs, 1)
            ]
            for t, table in enumerate(doc.tables, 1):
                parts.extend(
                    (f"Table {t}, row {n}", " | ".join(cell.text for cell in row.cells))
                    for n, row in enumerate(table.rows, 1)
                )
        else:
            text = raw.decode("utf-8-sig")
            if "\x00" in text or text.startswith(("%PDF-", "PK\x03\x04")):
                fail("Invalid text file.")
            if ext == ".csv":
                rows = csv.reader(io.StringIO(text), strict=True)
                head = next(rows)
                if len(head) < 2 or len(head) > 100:
                    fail("CSV needs a header with 2–100 columns.")
                parts = []
                for i, row in enumerate(rows, 2):
                    if len(row) != len(head):
                        fail("CSV column count does not match its header.")
                    parts.append(
                        (f"Row {i}", ", ".join(f"{h}: {v}" for h, v in zip(head, row)))
                    )
                    if len(parts) > 1000:
                        fail("Limit CSV uploads to 1,000 data rows.")
            else:
                parts = [
                    (f"Section {i}", s)
                    for i, s in enumerate(re.split(r"\n\s*\n", text), 1)
                ]
    except HTTPException:
        raise
    except Exception:
        fail(
            "Unable to read the file. Check its format, encoding or OCR installation.",
            422,
        )
    clean = [
        dict(ref=ref, text=" ".join(t.replace("\0", "").split()))
        for ref, t in parts
        if t.strip()
    ]
    if not clean or len(clean) > 1000 or sum(len(p["text"]) for p in clean) > 500000:
        fail("No usable text, or more than 1,000 sections or 500,000 characters.")
    return clean


def chunks(parts):
    for p in parts:
        words = p["text"].split()
        for i in range(0, len(words), SIZE - OVERLAP):
            yield p["ref"], " ".join(words[i : i + SIZE])
            if i + SIZE >= len(words):
                break


def index(c, doc, parts):
    rows = list(chunks(parts))
    if len(rows) > 1200:
        fail("Too many passages. Split the document.")
    c.run("delete from chunks where doc=?", doc)
    for i in range(0, len(rows), 16):
        batch = rows[i : i + 16]
        vectors = embed([s for _, s in batch])
        for (ref, body), vec in zip(batch, vectors):
            c.run(
                "insert into chunks values(?,?,?,?,?)",
                key(),
                doc,
                ref,
                body,
                json.dumps(vec.tolist()),
            )


def save(c, u, name, raw, category, restricted=False, parent=""):
    if u["role"] != "admin":
        fail("Administrator required.", 403)
    if category not in CATEGORIES:
        fail("Choose a valid category.")
    digest = hashlib.sha256(raw).hexdigest()
    if c.one("select doc from versions where space=? and digest=?", u["space"], digest):
        fail("This content is already indexed in your workspace.", 409)
    parts = extract(name, raw)
    doc = parent or key()
    if parent:
        old = get_doc(c, u, doc, lock=True)
        if old["name"] != name:
            fail("Use the original filename for new versions.")
        version = old["version"] + 1
        c.run("update documents set version=? where id=?", version, doc)
    else:
        version = 1
        c.run(
            "insert into documents values(?,?,?,?,?)",
            doc,
            u["space"],
            name,
            int(restricted),
            1,
        )
    c.run(
        "insert into versions values(?,?,?,?,?,?,?,?)",
        doc,
        version,
        u["space"],
        digest,
        category,
        time.time(),
        len(raw),
        json.dumps(parts),
    )
    index(c, doc, parts)
    return dict(id=doc, version=version)
