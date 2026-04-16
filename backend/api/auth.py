import sqlite3
import uuid
from contextlib import contextmanager

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.ingestion.config import COLLECTION_ACCESS_ROLES, DB_PATH, ROLE_ACCESSIBLE_COLLECTIONS

VALID_ROLES = set(ROLE_ACCESSIBLE_COLLECTIONS.keys())

_DEMO_USERS = [
    ("alice", "password123", "employee"),
    ("bob",   "password123", "finance"),
    ("carol", "password123", "engineering"),
    ("dave",  "password123", "marketing"),
    ("eve",   "password123", "c_level"),
    ("frank", "password123", "hr"),
]

_bearer = HTTPBearer()


@contextmanager
def _db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _init_db() -> None:
    with _db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                role     TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tokens (
                token      TEXT PRIMARY KEY,
                username   TEXT NOT NULL,
                role       TEXT NOT NULL,
                session_id TEXT NOT NULL,
                FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
            );
        """)
        existing = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing == 0:
            conn.executemany(
                "INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)",
                _DEMO_USERS,
            )


_init_db()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def authenticate(username: str, password: str) -> tuple[str, dict]:
    with _db() as conn:
        row = conn.execute(
            "SELECT password, role FROM users WHERE username = ?", (username,)
        ).fetchone()
    if not row or row["password"] != password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = str(uuid.uuid4())
    session_id = str(uuid.uuid4())
    with _db() as conn:
        conn.execute(
            "INSERT INTO tokens (token, username, role, session_id) VALUES (?, ?, ?, ?)",
            (token, username, row["role"], session_id),
        )
    return token, {"username": username, "role": row["role"], "session_id": session_id}


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(_bearer)) -> dict:
    with _db() as conn:
        row = conn.execute(
            "SELECT username, role, session_id FROM tokens WHERE token = ?",
            (creds.credentials,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return dict(row)


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "c_level":
        raise HTTPException(status_code=403, detail="Admin access requires c_level role")
    return user


def list_users() -> list[dict]:
    with _db() as conn:
        rows = conn.execute("SELECT username, role FROM users ORDER BY username").fetchall()
    return [
        {
            "username": r["username"],
            "role": r["role"],
            "accessible_collections": ROLE_ACCESSIBLE_COLLECTIONS[r["role"]],
        }
        for r in rows
    ]


def create_user(username: str, password: str, role: str) -> dict:
    if role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of {sorted(VALID_ROLES)}")
    try:
        with _db() as conn:
            conn.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, password, role),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=f"User '{username}' already exists")
    return {"username": username, "role": role, "accessible_collections": ROLE_ACCESSIBLE_COLLECTIONS[role]}


def delete_user(username: str) -> None:
    with _db() as conn:
        affected = conn.execute("DELETE FROM users WHERE username = ?", (username,)).rowcount
    if affected == 0:
        raise HTTPException(status_code=404, detail=f"User '{username}' not found")
