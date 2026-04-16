"""
Usage:
    python -m backend.ingestion.ingest                  # ingest all collections
    python -m backend.ingestion.ingest data/raw/general # ingest one directory
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from .config import (
    COLLECTION_ACCESS_ROLES,
    EMBED_BATCH_SIZE,
    EMBEDDING_DIM,
    EMBEDDING_MODEL,
    QDRANT_COLLECTION,
)
from .parser import parse_and_chunk

load_dotenv()

_openai = OpenAI()
_qdrant = QdrantClient(url=os.getenv("QDRANT_URL", "http://localhost:6333"))

SUPPORTED_EXTENSIONS = {".pdf", ".md", ".docx"}


def _ensure_collection() -> None:
    existing = {c.name for c in _qdrant.get_collections().collections}
    if QDRANT_COLLECTION not in existing:
        _qdrant.create_collection(
            collection_name=QDRANT_COLLECTION,
            vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
        )
        print(f"Created Qdrant collection '{QDRANT_COLLECTION}'")


def _embed(texts: list[str]) -> list[list[float]]:
    response = _openai.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return [item.embedding for item in response.data]


def ingest_file(file_path: str, collection: str) -> None:
    access_roles = COLLECTION_ACCESS_ROLES[collection]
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

    _qdrant.upsert(collection_name=QDRANT_COLLECTION, points=points)
    print(f"  Upserted {len(points)} chunks from {Path(file_path).name}")


def ingest_directory(directory: str) -> None:
    path = Path(directory)
    collection = path.name
    if collection not in COLLECTION_ACCESS_ROLES:
        raise ValueError(f"Unknown collection '{collection}'. Must be one of {list(COLLECTION_ACCESS_ROLES)}")

    files = [f for f in path.iterdir() if f.suffix.lower() in SUPPORTED_EXTENSIONS]
    if not files:
        print(f"No supported files found in {path}")
        return

    print(f"Ingesting '{collection}' ({len(files)} files)...")
    for file_path in files:
        ingest_file(str(file_path), collection)


def ingest_all(data_raw_dir: str = "data/raw") -> None:
    _ensure_collection()
    for collection in COLLECTION_ACCESS_ROLES:
        collection_path = Path(data_raw_dir) / collection
        if collection_path.exists():
            ingest_directory(str(collection_path))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        _ensure_collection()
        ingest_directory(sys.argv[1])
    else:
        ingest_all()
