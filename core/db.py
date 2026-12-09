"""SQLite access and safe, versioned migrations.

Migrations live in /migrations as numbered .sql files. Before the first
pending migration is applied to a database that already contains data, a
timestamped backup copy is written next to it (the original is never deleted).
"""
import os
import re
import shutil
import sqlite3
from datetime import datetime

from flask import g, current_app

from .config import ROOT

MIGRATIONS_DIR = os.path.join(ROOT, "migrations")
_ADD_COL = re.compile(r"ALTER\s+TABLE\s+(\w+)\s+ADD\s+COLUMN\s+(\w+)", re.I)


def connect(path):
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows


def scalar(sql, args=()):
    row = get_db().execute(sql, args).fetchone()
    return row[0] if row else 0


def execute(sql, args=()):
    conn = get_db()
    cur = conn.execute(sql, args)
    conn.commit()
    return cur.lastrowid


def log_activity(user_id, action, detail=""):
    try:
        execute("INSERT INTO activity_log(user_id, action, detail) VALUES(?,?,?)", (user_id, action, detail[:300]))
    except sqlite3.Error:
        pass


# ---------------------------------------------------------------- migrations
def _split_statements(sql):
    lines = [l for l in sql.splitlines() if not l.strip().startswith("--")]
    return [s.strip() for s in "\n".join(lines).split(";") if s.strip()]


def _columns(conn, table):
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def _table_exists(conn, table):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


def pending_migrations(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations(version TEXT PRIMARY KEY, applied_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    done = {r[0] for r in conn.execute("SELECT version FROM schema_migrations")}
    files = sorted(f for f in os.listdir(MIGRATIONS_DIR) if f.endswith(".sql"))
    return [f for f in files if f[:-4] not in done]


def backup_database(path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(os.path.dirname(path), "backups")
    os.makedirs(dest, exist_ok=True)
    target = os.path.join(dest, f"{os.path.basename(path)}.{stamp}.bak")
    shutil.copy2(path, target)
    return target


def migrate(path):
    """Apply pending migrations. Returns list of applied versions."""
    existed = os.path.exists(path) and os.path.getsize(path) > 0
    conn = connect(path)
    try:
        pending = pending_migrations(conn)
        if not pending:
            return []
        has_data = existed and _table_exists(conn, "users")
        if has_data:
            backup_database(path)
        applied = []
        for fname in pending:
            with open(os.path.join(MIGRATIONS_DIR, fname), encoding="utf-8") as fh:
                statements = _split_statements(fh.read())
            for stmt in statements:
                m = _ADD_COL.match(stmt)
                if m and m.group(2) in _columns(conn, m.group(1)):
                    continue  # column already exists — safe to skip
                if stmt.upper().startswith("DROP TABLE IF EXISTS TEXTBOOKS"):
                    if _table_exists(conn, "textbooks"):
                        n = conn.execute("SELECT COUNT(*) FROM textbooks").fetchone()[0]
                        if n:
                            # keep a copy of the catalogue rows inside the backup before removal
                            backup_database(path)
                conn.execute(stmt)
            conn.execute("INSERT INTO schema_migrations(version) VALUES(?)", (fname[:-4],))
            conn.commit()
            applied.append(fname[:-4])
        return applied
    finally:
        conn.close()
