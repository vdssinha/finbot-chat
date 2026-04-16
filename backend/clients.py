"""
Singleton factories for LLM client, embedder, and Qdrant client.

All configuration is read from backend.ingestion.config.
To switch providers or models, edit LLM_PROVIDER / LLM_MODEL there —
no other file needs to change.
"""
from __future__ import annotations

from functools import lru_cache

from fastembed import TextEmbedding
from openai import OpenAI
from qdrant_client import QdrantClient

from backend.ingestion.config import (
    EMBEDDING_MODEL,
    LLM_API_KEY,
    LLM_BASE_URL,
    LLM_MODEL,
    LLM_PROVIDER,
    QDRANT_URL,
)


@lru_cache(maxsize=1)
def get_openai_client() -> OpenAI:
    """OpenAI-compatible client for the active LLM provider (Groq by default)."""
    return OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)


@lru_cache(maxsize=1)
def get_embedder() -> TextEmbedding:
    """Local FastEmbed model shared across ingestion and retrieval."""
    return TextEmbedding(model_name=EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    """Qdrant client pointing at the configured instance."""
    return QdrantClient(url=QDRANT_URL)


def get_langchain_llm():
    """LangChain chat model for RAGAs evaluation — provider-aware."""
    if LLM_PROVIDER == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(model=LLM_MODEL, api_key=LLM_API_KEY)
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=LLM_MODEL, api_key=LLM_API_KEY)


def get_langchain_embeddings():
    """LangChain embedding wrapper for RAGAs evaluation."""
    from langchain_community.embeddings import FastEmbedEmbeddings
    return FastEmbedEmbeddings(model_name=EMBEDDING_MODEL)
