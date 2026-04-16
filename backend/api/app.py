import os
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.api.auth import (
    authenticate,
    create_user,
    delete_user,
    get_current_user,
    list_users,
    require_admin,
)
from backend.api.models import CreateUserRequest, LoginRequest, QueryRequest, QueryResponse
from backend.ingestion.config import DIR_TO_COLLECTION, ROLE_ACCESSIBLE_COLLECTIONS
from backend.pipeline.chain import query as run_query

app = FastAPI(title="FinBot API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = os.getenv("DATA_DIR", "data")


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

@app.post("/auth/login")
def login(req: LoginRequest):
    token, user_data = authenticate(req.username, req.password)
    return {
        "token": token,
        "user": {
            "username":               user_data["username"],
            "role":                   user_data["role"],
            "accessible_collections": ROLE_ACCESSIBLE_COLLECTIONS[user_data["role"]],
        },
    }


@app.get("/auth/me")
def me(current_user: dict = Depends(get_current_user)):
    return {
        "username":               current_user["username"],
        "role":                   current_user["role"],
        "accessible_collections": ROLE_ACCESSIBLE_COLLECTIONS[current_user["role"]],
    }


# ---------------------------------------------------------------------------
# Query
# ---------------------------------------------------------------------------

@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest, current_user: dict = Depends(get_current_user)):
    return run_query(
        user_query=req.query,
        user_role=current_user["role"],
        session_id=current_user["session_id"],
    )


# ---------------------------------------------------------------------------
# Admin — user management
# ---------------------------------------------------------------------------

@app.get("/admin/users")
def admin_list_users(admin: dict = Depends(require_admin)):
    return list_users()


@app.post("/admin/users", status_code=201)
def admin_create_user(req: CreateUserRequest, admin: dict = Depends(require_admin)):
    return create_user(req.username, req.password, req.role)


@app.delete("/admin/users/{username}", status_code=204)
def admin_delete_user(username: str, admin: dict = Depends(require_admin)):
    delete_user(username)


# ---------------------------------------------------------------------------
# Admin — document management
# ---------------------------------------------------------------------------

@app.get("/admin/documents")
def admin_list_documents(admin: dict = Depends(require_admin)):
    docs = []
    for dir_name, collection in DIR_TO_COLLECTION.items():
        dir_path = Path(DATA_DIR) / dir_name
        if dir_path.exists():
            for f in dir_path.iterdir():
                if f.is_file() and not f.name.startswith("."):
                    docs.append({
                        "filename":   f.name,
                        "directory":  dir_name,
                        "collection": collection,
                        "size_kb":    round(f.stat().st_size / 1024, 1),
                    })
    return docs


@app.post("/admin/ingest", status_code=202)
def admin_ingest(background_tasks: BackgroundTasks, admin: dict = Depends(require_admin)):
    """Trigger a full re-ingestion of all documents in the background."""
    from backend.ingestion.ingest import ingest_all
    background_tasks.add_task(ingest_all, DATA_DIR)
    return {"message": "Ingestion started in background"}


@app.delete("/admin/documents/{directory}/{filename}", status_code=204)
def admin_delete_document(
    directory: str,
    filename: str,
    admin: dict = Depends(require_admin),
):
    if directory not in DIR_TO_COLLECTION:
        raise HTTPException(status_code=400, detail=f"Unknown directory '{directory}'")
    file_path = Path(DATA_DIR) / directory / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"File '{filename}' not found")
    file_path.unlink()
    return
