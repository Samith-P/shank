import sqlite3, hashlib
from contextlib import contextmanager
from . import VAR

DB = VAR / "assistant.db"


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


@contextmanager
def connection():
    c = sqlite3.connect(DB, timeout=12, check_same_thread=False)
    c.row_factory = sqlite3.Row
    try:
        with c:
            yield c
    finally:
        c.close()


def rows(c, sql, *args):
    return [dict(x) for x in c.execute(sql, args)]
