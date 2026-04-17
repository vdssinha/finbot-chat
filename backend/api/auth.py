import sqlite3
import uuid
from contextlib import contextmanager

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.ingestion.config import COLLECTION_ACCESS_ROLES, DB_PATH, ROLE_ACCESSIBLE_COLLECTIONS

VALID_ROLES = set(ROLE_ACCESSIBLE_COLLECTIONS.keys())  # kept for backward compat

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
            CREATE TABLE IF NOT EXISTS collections (
                name TEXT PRIMARY KEY
            );
            CREATE TABLE IF NOT EXISTS roles (
                name TEXT PRIMARY KEY
            );
            CREATE TABLE IF NOT EXISTS role_collection_access (
                role_name       TEXT NOT NULL,
                collection_name TEXT NOT NULL,
                PRIMARY KEY (role_name, collection_name),
                FOREIGN KEY (role_name)       REFERENCES roles(name)       ON DELETE CASCADE,
                FOREIGN KEY (collection_name) REFERENCES collections(name) ON DELETE CASCADE
            );
        """)

        existing = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing == 0:
            conn.executemany(
                "INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)",
                _DEMO_USERS,
            )

        if conn.execute("SELECT COUNT(*) FROM collections").fetchone()[0] == 0:
            for collection in COLLECTION_ACCESS_ROLES:
                conn.execute("INSERT OR IGNORE INTO collections (name) VALUES (?)", (collection,))

        if conn.execute("SELECT COUNT(*) FROM roles").fetchone()[0] == 0:
            for role in ROLE_ACCESSIBLE_COLLECTIONS:
                conn.execute("INSERT OR IGNORE INTO roles (name) VALUES (?)", (role,))

        if conn.execute("SELECT COUNT(*) FROM role_collection_access").fetchone()[0] == 0:
            for role, colls in ROLE_ACCESSIBLE_COLLECTIONS.items():
                for coll in colls:
                    conn.execute(
                        "INSERT OR IGNORE INTO role_collection_access (role_name, collection_name) VALUES (?, ?)",
                        (role, coll),
                    )


_init_db()


# ---------------------------------------------------------------------------
# RBAC lookups — DB-backed
# ---------------------------------------------------------------------------

def get_collection_access_roles() -> dict[str, list[str]]:
    with _db() as conn:
        rows = conn.execute(
            "SELECT collection_name, role_name FROM role_collection_access ORDER BY collection_name, role_name"
        ).fetchall()
    result: dict[str, list[str]] = {}
    for row in rows:
        result.setdefault(row["collection_name"], []).append(row["role_name"])
    return result


def get_role_accessible_collections() -> dict[str, list[str]]:
    with _db() as conn:
        rows = conn.execute(
            "SELECT role_name, collection_name FROM role_collection_access ORDER BY role_name, collection_name"
        ).fetchall()
    result: dict[str, list[str]] = {}
    for row in rows:
        result.setdefault(row["role_name"], []).append(row["collection_name"])
    return result


# ---------------------------------------------------------------------------
# Role management
# ---------------------------------------------------------------------------

def list_roles_db() -> list[dict]:
    with _db() as conn:
        roles = conn.execute("SELECT name FROM roles ORDER BY name").fetchall()
        access_rows = conn.execute("SELECT role_name, collection_name FROM role_collection_access").fetchall()
    role_collections: dict[str, list[str]] = {}
    for row in access_rows:
        role_collections.setdefault(row["role_name"], []).append(row["collection_name"])
    return [
        {"name": r["name"], "accessible_collections": sorted(role_collections.get(r["name"], []))}
        for r in roles
    ]


def create_role(name: str, accessible_collections: list[str]) -> dict:
    with _db() as conn:
        known = {r["name"] for r in conn.execute("SELECT name FROM collections").fetchall()}
    unknown = set(accessible_collections) - known
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown collections: {sorted(unknown)}")
    try:
        with _db() as conn:
            conn.execute("INSERT INTO roles (name) VALUES (?)", (name,))
            for coll in accessible_collections:
                conn.execute(
                    "INSERT INTO role_collection_access (role_name, collection_name) VALUES (?, ?)",
                    (name, coll),
                )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=f"Role '{name}' already exists")
    return {"name": name, "accessible_collections": sorted(accessible_collections)}


def update_role(name: str, accessible_collections: list[str]) -> dict:
    with _db() as conn:
        if not conn.execute("SELECT 1 FROM roles WHERE name = ?", (name,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Role '{name}' not found")
        known = {r["name"] for r in conn.execute("SELECT name FROM collections").fetchall()}
    unknown = set(accessible_collections) - known
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown collections: {sorted(unknown)}")
    with _db() as conn:
        conn.execute("DELETE FROM role_collection_access WHERE role_name = ?", (name,))
        for coll in accessible_collections:
            conn.execute(
                "INSERT INTO role_collection_access (role_name, collection_name) VALUES (?, ?)",
                (name, coll),
            )
    return {"name": name, "accessible_collections": sorted(accessible_collections)}


def delete_role(name: str) -> None:
    with _db() as conn:
        affected = conn.execute("DELETE FROM roles WHERE name = ?", (name,)).rowcount
    if affected == 0:
        raise HTTPException(status_code=404, detail=f"Role '{name}' not found")


# ---------------------------------------------------------------------------
# Collection management
# ---------------------------------------------------------------------------

def list_collections_db() -> list[dict]:
    with _db() as conn:
        collections = conn.execute("SELECT name FROM collections ORDER BY name").fetchall()
        access_rows = conn.execute("SELECT collection_name, role_name FROM role_collection_access").fetchall()
    collection_roles: dict[str, list[str]] = {}
    for row in access_rows:
        collection_roles.setdefault(row["collection_name"], []).append(row["role_name"])
    return [
        {"name": c["name"], "accessible_by_roles": sorted(collection_roles.get(c["name"], []))}
        for c in collections
    ]


def create_collection(name: str, accessible_by_roles: list[str]) -> dict:
    with _db() as conn:
        known = {r["name"] for r in conn.execute("SELECT name FROM roles").fetchall()}
    unknown = set(accessible_by_roles) - known
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown roles: {sorted(unknown)}")
    try:
        with _db() as conn:
            conn.execute("INSERT INTO collections (name) VALUES (?)", (name,))
            for role in accessible_by_roles:
                conn.execute(
                    "INSERT INTO role_collection_access (role_name, collection_name) VALUES (?, ?)",
                    (role, name),
                )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=f"Collection '{name}' already exists")
    return {"name": name, "accessible_by_roles": sorted(accessible_by_roles)}


def update_collection(name: str, accessible_by_roles: list[str]) -> dict:
    with _db() as conn:
        if not conn.execute("SELECT 1 FROM collections WHERE name = ?", (name,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Collection '{name}' not found")
        known = {r["name"] for r in conn.execute("SELECT name FROM roles").fetchall()}
    unknown = set(accessible_by_roles) - known
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown roles: {sorted(unknown)}")
    with _db() as conn:
        conn.execute("DELETE FROM role_collection_access WHERE collection_name = ?", (name,))
        for role in accessible_by_roles:
            conn.execute(
                "INSERT INTO role_collection_access (role_name, collection_name) VALUES (?, ?)",
                (role, name),
            )
    return {"name": name, "accessible_by_roles": sorted(accessible_by_roles)}


def delete_collection(name: str) -> None:
    with _db() as conn:
        affected = conn.execute("DELETE FROM collections WHERE name = ?", (name,)).rowcount
    if affected == 0:
        raise HTTPException(status_code=404, detail=f"Collection '{name}' not found")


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
    role_collections = get_role_accessible_collections()
    with _db() as conn:
        rows = conn.execute("SELECT username, role FROM users ORDER BY username").fetchall()
    return [
        {
            "username": r["username"],
            "role": r["role"],
            "accessible_collections": role_collections.get(r["role"], []),
        }
        for r in rows
    ]


def create_user(username: str, password: str, role: str) -> dict:
    valid_roles = {r["name"] for r in list_roles_db()}
    if role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of {sorted(valid_roles)}")
    try:
        with _db() as conn:
            conn.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, password, role),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=f"User '{username}' already exists")
    role_collections = get_role_accessible_collections()
    return {"username": username, "role": role, "accessible_collections": role_collections.get(role, [])}


def update_user(old_username: str, new_username: str, new_role: str) -> dict:
    valid_roles = {r["name"] for r in list_roles_db()}
    if new_role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of {sorted(valid_roles)}")
    with _db() as conn:
        if not conn.execute("SELECT 1 FROM users WHERE username = ?", (old_username,)).fetchone():
            raise HTTPException(status_code=404, detail=f"User '{old_username}' not found")
        if new_username != old_username:
            if conn.execute("SELECT 1 FROM users WHERE username = ?", (new_username,)).fetchone():
                raise HTTPException(status_code=409, detail=f"Username '{new_username}' already taken")
        # Defer FK checks to commit so we can rename username in both tables atomically.
        # Without this, changing users.username would break the tokens FK before tokens is updated.
        conn.execute("PRAGMA defer_foreign_keys = ON")
        conn.execute(
            "UPDATE users SET username = ?, role = ? WHERE username = ?",
            (new_username, new_role, old_username),
        )
        conn.execute(
            "UPDATE tokens SET username = ?, role = ? WHERE username = ?",
            (new_username, new_role, old_username),
        )
    role_collections = get_role_accessible_collections()
    return {"username": new_username, "role": new_role, "accessible_collections": role_collections.get(new_role, [])}


def delete_user(username: str) -> None:
    with _db() as conn:
        affected = conn.execute("DELETE FROM users WHERE username = ?", (username,)).rowcount
    if affected == 0:
        raise HTTPException(status_code=404, detail=f"User '{username}' not found")
