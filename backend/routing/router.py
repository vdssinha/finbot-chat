import logging

from semantic_router import SemanticRouter
from semantic_router.encoders import FastEmbedEncoder

from backend.api.auth import get_role_accessible_collections
from backend.routing.routes import ALL_ROUTES

logging.basicConfig(level=logging.INFO, format="%(asctime)s [ROUTER] %(message)s")
_log = logging.getLogger(__name__)

# Collections targeted by each route (None = all accessible collections)
_ROUTE_COLLECTIONS: dict[str, list[str] | None] = {
    "finance_route":          ["finance"],
    "engineering_route":      ["engineering"],
    "marketing_route":        ["marketing"],
    "hr_general_route":       ["hr", "general"],   # hr role searches both; others restricted by RBAC filter
    "cross_department_route": None,
}

# FastEmbedEncoder runs locally — no API key required for routing
_router = SemanticRouter(encoder=FastEmbedEncoder(), routes=ALL_ROUTES)
_router.sync("local")


def route_query(query: str, user_role: str) -> dict:
    """
    Classify a query and intersect the result with the user's role.

    Returns a dict with:
        route       - matched route name or None
        collections - list of collections to search, or None if access denied
        allowed     - True if user may access the routed collection
        message     - polite refusal string when allowed is False
    """
    result = _router(query)
    route_name: str | None = result.name

    _log.info("query=%r role=%s route=%s", query, user_role, route_name)

    role_collections = get_role_accessible_collections()

    # No route matched — fall back to all accessible collections
    if route_name is None or route_name == "cross_department_route":
        accessible = role_collections.get(user_role, [])
        return {"route": route_name, "collections": accessible, "allowed": True, "message": None}

    targeted = _ROUTE_COLLECTIONS[route_name]           # e.g. ["finance"]
    accessible = set(role_collections.get(user_role, []))
    allowed_targets = [c for c in targeted if c in accessible]

    if not allowed_targets:
        department = route_name.replace("_route", "").replace("_", " ")
        message = (
            f"Your query appears to be about {department} information, "
            f"but your role ({user_role}) does not have access to {department} documents. "
            "Please contact your manager if you need access."
        )
        _log.info("role=%s denied access to route=%s", user_role, route_name)
        return {"route": route_name, "collections": None, "allowed": False, "message": message}

    # Always include general collection alongside any department collection
    if "general" in accessible and "general" not in allowed_targets:
        allowed_targets.append("general")

    return {"route": route_name, "collections": allowed_targets, "allowed": True, "message": None}
