from qdrant_client.models import FieldCondition, Filter, MatchAny, MatchValue

from backend.clients import get_embedder, get_qdrant_client
from backend.ingestion.config import QDRANT_COLLECTION


def _embed(text: str) -> list[float]:
    return list(get_embedder().embed([text]))[0].tolist()


def retrieve(
    query: str,
    user_role: str,
    collections: list[str] | None = None,
    top_k: int = 5,
) -> list[dict]:
    """
    Query Qdrant with RBAC enforcement applied at the filter level.

    The access_roles filter is the security boundary — restricted chunks
    are never surfaced to the caller regardless of query content.
    collections narrows results further when the semantic router has targeted
    a specific department; it is a routing hint, not a security control.
    """
    must = [
        FieldCondition(key="access_roles", match=MatchAny(any=[user_role])),
        FieldCondition(key="is_parent",    match=MatchValue(value=False)),
    ]
    if collections:
        must.append(FieldCondition(key="collection", match=MatchAny(any=collections)))

    result = get_qdrant_client().query_points(
        collection_name=QDRANT_COLLECTION,
        query=_embed(query),
        query_filter=Filter(must=must),
        limit=top_k,
        with_payload=True,
    )

    return [{"score": h.score, **h.payload} for h in result.points]
