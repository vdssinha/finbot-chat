import os

from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# LLM provider — change LLM_PROVIDER here to switch the entire backend.
# Supported values: "groq" | "openai"
# Update LLM_MODEL to match a model name offered by that provider.
# ---------------------------------------------------------------------------
LLM_PROVIDER = "groq"
LLM_MODEL    = "llama-3.3-70b-versatile"

_PROVIDER_SETTINGS = {
    "groq":   {"base_url": "https://api.groq.com/openai/v1", "api_key_env": "GROQ_API_KEY"},
    "openai": {"base_url": "https://api.openai.com/v1",      "api_key_env": "OPENAI_API_KEY"},
}
LLM_BASE_URL = _PROVIDER_SETTINGS[LLM_PROVIDER]["base_url"]
LLM_API_KEY  = os.getenv(_PROVIDER_SETTINGS[LLM_PROVIDER]["api_key_env"])

# ---------------------------------------------------------------------------
# Embedding model — local FastEmbed, no API key required.
# ---------------------------------------------------------------------------
EMBEDDING_MODEL  = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM    = 384
EMBED_BATCH_SIZE = 100

# ---------------------------------------------------------------------------
# SQLite user/token store
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("DB_PATH", "finbot.db")

# ---------------------------------------------------------------------------
# Qdrant vector store
# ---------------------------------------------------------------------------
QDRANT_URL        = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_COLLECTION = "finbot_documents"

# ---------------------------------------------------------------------------
# Role & collection access mappings
# ---------------------------------------------------------------------------
COLLECTION_ACCESS_ROLES = {
    "general":     ["employee", "finance", "engineering", "marketing", "hr", "c_level"],
    "finance":     ["finance", "c_level"],
    "engineering": ["engineering", "c_level"],
    "marketing":   ["marketing", "c_level"],
    "hr":          ["hr", "c_level"],
}

DIR_TO_COLLECTION = {
    "general":     "general",
    "hr":          "hr",
    "finance":     "finance",
    "engineering": "engineering",
    "marketing":   "marketing",
}

ROLE_ACCESSIBLE_COLLECTIONS = {
    "employee":    ["general"],
    "finance":     ["general", "finance"],
    "engineering": ["general", "engineering"],
    "marketing":   ["general", "marketing"],
    "hr":          ["general", "hr"],
    "c_level":     ["general", "finance", "engineering", "marketing", "hr"],
}
