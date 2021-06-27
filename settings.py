"""Local JSON settings with single-writer transactions and optimistic revisions."""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3

APP_ID = 134650011

@contextmanager
def transaction(path, timeout=1.5):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size == 0:
        raise ValueError("Empty settings file")
    db = sqlite3.connect(path, timeout=timeout, isolation_level=None)
    try:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        ident = db.execute("PRAGMA application_id").fetchone()[0]
        if not version and not ident and not db.execute("SELECT 1 FROM sqlite_schema").fetchone():
            db.execute("CREATE TABLE config(id INTEGER PRIMARY KEY CHECK(id=1), rev INTEGER NOT NULL, data TEXT NOT NULL) STRICT")
            db.execute(f"PRAGMA application_id={APP_ID}")
            db.execute("PRAGMA user_version=1")
        elif version != 1 or ident != APP_ID:
            raise ValueError("Unsupported settings store")
        if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("Invalid settings store")
        yield db
        db.commit()
    finally:
        db.close()


def load(path, defaults):
    with transaction(path) as db:
        row = db.execute("SELECT rev,data FROM config WHERE id=1").fetchone()
    if row is None:
        return 0, defaults.copy()
    obj = json.loads(row[1])
    if not isinstance(obj, dict) or obj.keys() != defaults.keys() or any(type(obj[k]) is not type(v) for k,v in defaults.items()):
        raise ValueError("Unexpected settings")
    return row[0], obj


def save(path, revision, data):
    raw = json.dumps(data, allow_nan=False, sort_keys=True)
    with transaction(path) as db:
        current = db.execute("SELECT rev FROM config WHERE id=1").fetchone()
        if revision != (current[0] if current else 0):
            raise ValueError("Stale settings")
        db.execute("INSERT OR REPLACE INTO config VALUES (1,?,?)", (revision+1,raw))
    return revision+1
