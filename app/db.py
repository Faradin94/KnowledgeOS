"""One transaction per operation. Every content read uses the caller's space and role."""

import os
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path

import psycopg
from argon2 import PasswordHasher
from dotenv import load_dotenv
from fastapi import HTTPException
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DB = os.getenv("DATABASE_URL", "knowledge.db")
PH = PasswordHasher()


def key():
    return uuid.uuid4().hex


def fail(msg, status=400):
    raise HTTPException(status, msg)


class Connection:
    def __init__(self, dsn):
        self.pg = dsn.startswith(("postgres://", "postgresql://"))
        if self.pg:
            self.raw = psycopg.connect(dsn, row_factory=dict_row)
        else:
            self.raw = sqlite3.connect(dsn, timeout=20, check_same_thread=False)
            self.raw.row_factory = sqlite3.Row
            self.raw.execute("pragma foreign_keys=on")

    def run(self, sql, *args):
        try:
            return self.raw.execute(sql.replace("?", "%s") if self.pg else sql, args)
        except (sqlite3.IntegrityError, psycopg.IntegrityError):
            fail(
                "Duplicate or conflicting record. Refresh the workspace and check the file or email.",
                409,
            )

    def one(self, sql, *args):
        row = self.run(sql, *args).fetchone()
        return dict(row) if row else None

    def all(self, sql, *args):
        return [dict(r) for r in self.run(sql, *args)]


@contextmanager
def connect(dsn=None):
    c = Connection(dsn or DB)
    try:
        yield c
        c.raw.commit()
    except BaseException:
        c.raw.rollback()
        raise
    finally:
        c.raw.close()


def migrate(c):
    if c.pg:
        c.run("CREATE EXTENSION IF NOT EXISTS vector")
    else:
        c.run("pragma journal_mode=WAL")
    c.run("CREATE TABLE IF NOT EXISTS schema_versions(name TEXT PRIMARY KEY)")
    for file in sorted((ROOT / "migrations").glob("*.sql")):
        if c.one("select name from schema_versions where name=?", file.name):
            continue
        sql = file.read_text().replace("VECTOR_TYPE", "vector(384)" if c.pg else "TEXT")
        for cmd in sql.split(";"):
            if cmd.strip():
                c.run(cmd)
        c.run("insert into schema_versions values(?)", file.name)


def add_user(c, space, email, name, password, role="admin", uid=None):
    if len(password) < 12 or not name.strip() or "@" not in email:
        fail("Enter a name, email and at least 12 password characters.")
    c.run(
        "insert into users values(?,?,?,?,?,?)",
        uid or key(),
        space,
        email.strip().lower(),
        name.strip(),
        role,
        PH.hash(password),
    )


FROM_DOCS = (
    """ FROM documents d JOIN versions v ON d.id=v.doc AND v.version=d.version """
)
VISIBLE = """ d.space=? AND (d.restricted=0 OR ?=1) """


def access(u):
    return (u["space"], int(u["role"] == "admin"))


def get_doc(c, u, doc, lock=False):
    row = c.one(
        "select d.* from documents d where d.id=? AND "
        + VISIBLE
        + (" for update" if lock and c.pg else ""),
        doc,
        *access(u),
    )
    if not row:
        fail("Document not found.", 404)
    return row
