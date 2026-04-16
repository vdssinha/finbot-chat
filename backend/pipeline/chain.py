import os

from dotenv import load_dotenv
from openai import OpenAI

from backend.guardrails.input_guards import check_input
from backend.guardrails.output_guards import check_output
from backend.ingestion.config import LLM_MODEL
from backend.retrieval.retriever import retrieve
from backend.routing.router import route_query

load_dotenv()

_openai = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)

_SYSTEM_PROMPT = """You are FinBot, an internal Q&A assistant for FinSolve Technologies.

Rules:
- Answer using ONLY the document excerpts provided in the context below.
- Always cite your sources using this exact format at the end of each claim: (Source: <filename>, page <number>)
- If the answer is not present in the provided context, say: "I could not find this information in the documents available to you."
- Never make up figures, dates, or facts not present in the context.
"""


def _build_context(chunks: list[dict]) -> str:
    return "\n\n".join(
        f"[{c.get('source_document', 'unknown')}, page {c.get('page_number', '?')}]\n{c.get('text', '')}"
        for c in chunks
    )


def _deduplicate_sources(chunks: list[dict]) -> list[dict]:
    seen: set[tuple] = set()
    sources: list[dict] = []
    for c in chunks:
        key = (c.get("source_document"), c.get("page_number"))
        if key not in seen:
            seen.add(key)
            sources.append({
                "source_document": c.get("source_document"),
                "page_number":     c.get("page_number"),
                "collection":      c.get("collection"),
                "section_title":   c.get("section_title"),
            })
    return sources


def _generate(user_query: str, chunks: list[dict]) -> str:
    context = _build_context(chunks)
    response = _openai.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user",   "content": f"Context:\n{context}\n\nQuestion: {user_query}"},
        ],
        temperature=0.1,
    )
    return response.choices[0].message.content


def query(user_query: str, user_role: str, session_id: str) -> dict:
    """
    Full RAG pipeline: guardrails → router → retrieval → LLM → output guardrails.

    Returns a structured response dict with answer, sources, routing metadata,
    and any guardrail warnings.
    """
    # 1. Input guardrails
    input_check = check_input(user_query, session_id)
    if not input_check["allowed"]:
        return {
            "answer":               input_check["reason"],
            "sources":              [],
            "route":                None,
            "collections_searched": None,
            "guardrail_triggered":  True,
            "guardrail_type":       input_check["blocked_by"],
            "output_warnings":      [],
        }

    # 2. Semantic router + role intersection
    routing = route_query(user_query, user_role)
    if not routing["allowed"]:
        return {
            "answer":               routing["message"],
            "sources":              [],
            "route":                routing["route"],
            "collections_searched": None,
            "guardrail_triggered":  False,
            "guardrail_type":       "rbac",
            "output_warnings":      [],
        }

    # 3. RBAC-filtered retrieval
    chunks = retrieve(user_query, user_role, collections=routing["collections"])
    if not chunks:
        return {
            "answer":               "I could not find relevant information in the documents available to you.",
            "sources":              [],
            "route":                routing["route"],
            "collections_searched": routing["collections"],
            "guardrail_triggered":  False,
            "guardrail_type":       None,
            "output_warnings":      [],
        }

    # 4. Generate answer
    answer = _generate(user_query, chunks)

    # 5. Output guardrails
    output_check = check_output(answer, chunks)

    return {
        "answer":               answer,
        "sources":              _deduplicate_sources(chunks),
        "route":                routing["route"],
        "collections_searched": routing["collections"],
        "guardrail_triggered":  output_check["flagged"],
        "guardrail_type":       "output" if output_check["flagged"] else None,
        "output_warnings":      output_check["warnings"],
    }
