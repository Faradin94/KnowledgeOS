"""Create fictional files in memory and exercise the same import path as uploads."""

import argparse
import io
import json
import os
import secrets

import pymupdf
from docx import Document

from .db import ROOT, add_user, connect, key, migrate
from .ingest import save


def sample(name, lines):
    if name.endswith(".pdf"):
        with pymupdf.open() as pdf:
            for line in lines:
                page = pdf.new_page()
                page.insert_textbox((48, 65, 545, 780), line, fontsize=13)
            return pdf.tobytes()
    if name.endswith(".docx"):
        doc = Document()
        for line in lines:
            doc.add_paragraph(line)
        out = io.BytesIO()
        doc.save(out)
        return out.getvalue()
    return ("\n" if name.endswith(".csv") else "\n\n").join(lines).encode()


def seed(c):
    if c.one("select id from spaces where id='demo'"):
        return
    c.run("insert into spaces values(?,?)", "demo", "Acme Labs")
    add_user(
        c,
        "demo",
        "alex@acmelabs.example",
        "Alex Morgan",
        secrets.token_urlsafe(32),
        uid="demo-admin",
    )
    seen = {}
    for name, cat, lines, *flags in json.loads((ROOT / "data/corpus.json").read_text()):
        meta = save(
            c,
            dict(space="demo", role="admin"),
            name,
            sample(name, lines),
            cat,
            bool(flags),
            seen.get(name, ""),
        )
        seen[name] = meta["id"]


def setup():
    with connect() as c:
        migrate(c)
        if os.getenv("DEMO", "1") == "1":
            seed(c)
        elif not c.one("select id from users limit 1"):
            if not os.getenv("ADMIN_PASSWORD"):
                raise RuntimeError(
                    "Configure ADMIN_EMAIL and ADMIN_PASSWORD before first boot."
                )
            c.run(
                "insert into spaces values(?,?)",
                "primary",
                os.getenv("WORKSPACE", "My company"),
            )
            add_user(
                c,
                "primary",
                os.environ["ADMIN_EMAIL"],
                "Administrator",
                os.environ["ADMIN_PASSWORD"],
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--workspace",
        help="Create another isolated workspace using ADMIN_EMAIL and ADMIN_PASSWORD",
    )
    args = parser.parse_args()
    if args.workspace:
        with connect() as c:
            migrate(c)
            sid = key()
            c.run("insert into spaces values(?,?)", sid, args.workspace)
            add_user(
                c,
                sid,
                os.environ["ADMIN_EMAIL"],
                "Administrator",
                os.environ["ADMIN_PASSWORD"],
            )
    else:
        setup()
