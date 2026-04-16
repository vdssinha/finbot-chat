import uuid
from copy import deepcopy

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.ingestion.config import COLLECTION_ACCESS_ROLES, ROLE_ACCESSIBLE_COLLECTIONS

VALID_ROLES = set(ROLE_ACCESSIBLE_COLLECTIONS.keys())

# Demo user store — seeded with one account per role
_users: dict[str, dict] = {
    "alice": {"password": "password123", "role": "employee"},
    "bob":   {"password": "password123", "role": "finance"},
    "carol": {"password": "password123", "role": "engineering"},
    "dave":  {"password": "password123", "role": "marketing"},
    "eve":   {"password": "password123", "role": "c_level"},
    "frank": {"password": "password123", "role": "hr"},
}

# In-memory token store: token → {username, role, session_id}
_tokens: dict[str, dict] = {}

_bearer = HTTPBearer()


def authenticate(username: str, password: str) -> dict:
    user = _users.get(username)
    if not user or user["password"] != password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = str(uuid.uuid4())
    _tokens[token] = {"username": username, "role": user["role"], "session_id": str(uuid.uuid4())}
    return token, _tokens[token]


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(_bearer)) -> dict:
    user = _tokens.get(creds.credentials)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "c_level":
        raise HTTPException(status_code=403, detail="Admin access requires c_level role")
    return user


# --- User management (admin only) ---

def list_users() -> list[dict]:
    return [
        {"username": u, "role": d["role"], "accessible_collections": ROLE_ACCESSIBLE_COLLECTIONS[d["role"]]}
        for u, d in _users.items()
    ]


def create_user(username: str, password: str, role: str) -> dict:
    if role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of {sorted(VALID_ROLES)}")
    if username in _users:
        raise HTTPException(status_code=409, detail=f"User '{username}' already exists")
    _users[username] = {"password": password, "role": role}
    return {"username": username, "role": role, "accessible_collections": ROLE_ACCESSIBLE_COLLECTIONS[role]}


def delete_user(username: str) -> None:
    if username not in _users:
        raise HTTPException(status_code=404, detail=f"User '{username}' not found")
    del _users[username]
    # Invalidate any active tokens for this user
    for token, data in list(_tokens.items()):
        if data["username"] == username:
            del _tokens[token]
