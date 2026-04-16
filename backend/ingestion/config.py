COLLECTION_ACCESS_ROLES = {
    "general":     ["employee", "finance", "engineering", "marketing", "c_level"],
    "finance":     ["finance", "c_level"],
    "engineering": ["engineering", "c_level"],
    "marketing":   ["marketing", "c_level"],
}

# Maps data directory names to their logical collection name.
# Add any new source directories here.
DIR_TO_COLLECTION = {
    "general":     "general",
    "hr":          "general",   # HR data lives under the general collection
    "finance":     "finance",
    "engineering": "engineering",
    "marketing":   "marketing",
}

ROLE_ACCESSIBLE_COLLECTIONS = {
    "employee":    ["general"],
    "finance":     ["general", "finance"],
    "engineering": ["general", "engineering"],
    "marketing":   ["general", "marketing"],
    "c_level":     ["general", "finance", "engineering", "marketing"],
}

QDRANT_COLLECTION = "finbot_documents"
EMBEDDING_MODEL   = "text-embedding-3-small"
EMBEDDING_DIM     = 1536
EMBED_BATCH_SIZE  = 100
LLM_MODEL         = "gpt-4o-mini"
