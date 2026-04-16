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
EMBEDDING_MODEL   = "BAAI/bge-small-en-v1.5"   # local FastEmbed model, no API key needed
EMBEDDING_DIM     = 384
EMBED_BATCH_SIZE  = 100
LLM_MODEL         = "llama-3.3-70b-versatile"   # served via Groq
