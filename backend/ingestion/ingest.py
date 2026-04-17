"""
Usage:
    python -m backend.ingestion.ingest                  # ingest all collections
    python -m backend.ingestion.ingest data/general # ingest one directory
"""
import sys
from pathlib import Path

from qdrant_client.models import Distance, PointStruct, VectorParams

from backend.clients import get_embedder, get_qdrant_client
from .config import (
    EMBED_BATCH_SIZE,
    EMBEDDING_DIM,
    QDRANT_COLLECTION,
)
from .parser import parse_and_chunk

SUPPORTED_EXTENSIONS = {".pdf", ".md", ".docx", ".csv"}


def _ensure_collection() -> None:
    qdrant = get_qdrant_client()
    existing = {c.name for c in qdrant.get_collections().collections}
    if QDRANT_COLLECTION not in existing:
        qdrant.create_collection(
            collection_name=QDRANT_COLLECTION,
            vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
        )
        print(f"Created Qdrant collection '{QDRANT_COLLECTION}'")


def _embed(texts: list[str]) -> list[list[float]]:
    return [v.tolist() for v in get_embedder().embed(texts)]


def ingest_file(file_path: str, collection: str) -> None:
    from backend.api.auth import get_collection_access_roles
    access_roles = get_collection_access_roles().get(collection, [])
    chunks = parse_and_chunk(file_path, collection, access_roles)

    points: list[PointStruct] = []
    texts = [c["text"] for c in chunks]

    for i in range(0, len(texts), EMBED_BATCH_SIZE):
        batch_chunks  = chunks[i : i + EMBED_BATCH_SIZE]
        batch_vectors = _embed(texts[i : i + EMBED_BATCH_SIZE])
        for chunk, vector in zip(batch_chunks, batch_vectors):
            points.append(PointStruct(
                id=chunk["id"],
                vector=vector,
                payload={**chunk["metadata"], "text": chunk["text"]},
            ))

    get_qdrant_client().upsert(collection_name=QDRANT_COLLECTION, points=points)
    print(f"  Upserted {len(points)} chunks from {Path(file_path).name}")


def ingest_directory(directory: str) -> None:
    from backend.api.auth import get_collection_access_roles
    path = Path(directory)
    collection = path.name  # directory name == collection name
    if collection not in get_collection_access_roles():
        raise ValueError(f"Unknown collection '{collection}'. Run admin panel to register it first.")

    files = [f for f in path.iterdir() if f.suffix.lower() in SUPPORTED_EXTENSIONS]
    if not files:
        print(f"No supported files found in {path}")
        return

    print(f"Ingesting '{collection}' ({len(files)} files)...")
    for file_path in files:
        ingest_file(str(file_path), collection)


def ingest_all(data_raw_dir: str = "data") -> None:
    from backend.api.auth import get_collection_access_roles
    _ensure_collection()
    for collection_name in get_collection_access_roles():
        dir_path = Path(data_raw_dir) / collection_name
        if dir_path.exists():
            ingest_directory(str(dir_path))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        _ensure_collection()
        ingest_directory(sys.argv[1])
    else:
        ingest_all()
