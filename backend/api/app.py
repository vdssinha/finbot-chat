import os
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.api.auth import (
    authenticate,
    create_collection,
    create_role,
    create_user,
    delete_collection,
    delete_role,
    delete_user,
    get_current_user,
    get_role_accessible_collections,
    list_collections_db,
    list_roles_db,
    list_users,
    require_admin,
    update_collection,
    update_role,
    update_user,
)
from backend.api.models import (
    CreateCollectionRequest,
    CreateRoleRequest,
    CreateUserRequest,
    LoginRequest,
    QueryRequest,
    QueryResponse,
    UpdateCollectionRequest,
    UpdateRoleRequest,
    UpdateUserRequest,
)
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
    role_collections = get_role_accessible_collections()
    return {
        "token": token,
        "user": {
            "username":               user_data["username"],
            "role":                   user_data["role"],
            "accessible_collections": role_collections.get(user_data["role"], []),
        },
    }


@app.get("/auth/me")
def me(current_user: dict = Depends(get_current_user)):
    role_collections = get_role_accessible_collections()
    return {
        "username":               current_user["username"],
        "role":                   current_user["role"],
        "accessible_collections": role_collections.get(current_user["role"], []),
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


@app.patch("/admin/users/{username}")
def admin_update_user(username: str, req: UpdateUserRequest, admin: dict = Depends(require_admin)):
    return update_user(username, req.username, req.role)


@app.delete("/admin/users/{username}", status_code=204)
def admin_delete_user(username: str, admin: dict = Depends(require_admin)):
    delete_user(username)


# ---------------------------------------------------------------------------
# Admin — role management
# ---------------------------------------------------------------------------

@app.get("/admin/roles")
def admin_list_roles(admin: dict = Depends(require_admin)):
    return list_roles_db()


@app.post("/admin/roles", status_code=201)
def admin_create_role(req: CreateRoleRequest, admin: dict = Depends(require_admin)):
    return create_role(req.name, req.accessible_collections)


@app.patch("/admin/roles/{name}")
def admin_update_role(name: str, req: UpdateRoleRequest, admin: dict = Depends(require_admin)):
    return update_role(name, req.accessible_collections)


@app.delete("/admin/roles/{name}", status_code=204)
def admin_delete_role(name: str, admin: dict = Depends(require_admin)):
    delete_role(name)


# ---------------------------------------------------------------------------
# Admin — collection management
# ---------------------------------------------------------------------------

@app.get("/admin/collections")
def admin_list_collections(admin: dict = Depends(require_admin)):
    return list_collections_db()


@app.post("/admin/collections", status_code=201)
def admin_create_collection(req: CreateCollectionRequest, admin: dict = Depends(require_admin)):
    return create_collection(req.name, req.accessible_by_roles)


@app.patch("/admin/collections/{name}")
def admin_update_collection(name: str, req: UpdateCollectionRequest, admin: dict = Depends(require_admin)):
    return update_collection(name, req.accessible_by_roles)


@app.delete("/admin/collections/{name}", status_code=204)
def admin_delete_collection(name: str, admin: dict = Depends(require_admin)):
    delete_collection(name)


# ---------------------------------------------------------------------------
# Admin — document management
# ---------------------------------------------------------------------------

@app.get("/admin/documents")
def admin_list_documents(admin: dict = Depends(require_admin)):
    docs = []
    for coll in list_collections_db():
        dir_path = Path(DATA_DIR) / coll["name"]
        if dir_path.exists():
            for f in dir_path.iterdir():
                if f.is_file() and not f.name.startswith("."):
                    docs.append({
                        "filename":   f.name,
                        "directory":  coll["name"],
                        "collection": coll["name"],
                        "size_kb":    round(f.stat().st_size / 1024, 1),
                    })
    return docs


@app.post("/admin/ingest", status_code=202)
def admin_ingest(background_tasks: BackgroundTasks, admin: dict = Depends(require_admin)):
    from backend.ingestion.ingest import ingest_all
    background_tasks.add_task(ingest_all, DATA_DIR)
    return {"message": "Ingestion started in background"}


@app.post("/admin/documents/{directory}", status_code=201)
async def admin_upload_document(
    directory: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    admin: dict = Depends(require_admin),
):
    known_collections = {c["name"] for c in list_collections_db()}
    if directory not in known_collections:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown directory '{directory}'. Must be one of {sorted(known_collections)}",
        )

    allowed_extensions = {".pdf", ".md", ".docx", ".csv"}
    suffix = Path(file.filename).suffix.lower()
    if suffix not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Allowed: {sorted(allowed_extensions)}",
        )

    dir_path = Path(DATA_DIR) / directory
    dir_path.mkdir(parents=True, exist_ok=True)
    file_path = dir_path / file.filename

    content = await file.read()
    file_path.write_bytes(content)

    from backend.ingestion.ingest import ingest_file
    background_tasks.add_task(ingest_file, str(file_path), directory)

    return {
        "filename":   file.filename,
        "directory":  directory,
        "collection": directory,
        "size_kb":    round(len(content) / 1024, 1),
    }


@app.delete("/admin/documents/{directory}/{filename}", status_code=204)
def admin_delete_document(
    directory: str,
    filename: str,
    admin: dict = Depends(require_admin),
):
    known_collections = {c["name"] for c in list_collections_db()}
    if directory not in known_collections:
        raise HTTPException(status_code=400, detail=f"Unknown directory '{directory}'")
    file_path = Path(DATA_DIR) / directory / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"File '{filename}' not found")
    file_path.unlink()
    return
