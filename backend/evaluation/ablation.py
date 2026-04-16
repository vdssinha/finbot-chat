"""
Ablation study runner.

Measures the contribution of each architectural component by evaluating
four pipeline configurations against the standard ground-truth test cases.

Configurations:
  1. Baseline    — naive fixed-size chunking, no router, no guardrails
  2. + Docling   — hierarchical chunking replaces naive chunking
  3. + Router    — semantic router added on top of Docling
  4. Full        — guardrails added (complete pipeline)

Usage:
    python -m backend.evaluation.ablation

Requires OPENAI_API_KEY and an ingested Qdrant collection.
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastembed import TextEmbedding
from langchain_groq import ChatGroq
from langchain_community.embeddings import FastEmbedEmbeddings
from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchAny, MatchValue
from ragas import EvaluationDataset, evaluate
from ragas.dataset_schema import SingleTurnSample
from ragas.metrics.collections import (
    answer_correctness,
    answer_relevancy,
    context_precision,
    context_recall,
    faithfulness,
)

from backend.ingestion.config import (
    EMBEDDING_MODEL,
    LLM_MODEL,
    QDRANT_COLLECTION,
    ROLE_ACCESSIBLE_COLLECTIONS,
)

load_dotenv()

GROUND_TRUTH_PATH = Path("data/eval/ground_truth.json")
ABLATION_PATH     = Path("data/eval/ablation_results.json")
METRICS           = [faithfulness, answer_relevancy, context_precision, context_recall, answer_correctness]

_groq_client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)
_embedder = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
_qdrant   = QdrantClient(url=os.getenv("QDRANT_URL", "http://localhost:6333"))

_SYSTEM_PROMPT = (
    "You are FinBot, an internal Q&A assistant for FinSolve Technologies. "
    "Answer using ONLY the provided context. "
    "Always cite sources: (Source: <filename>, page <number>). "
    "If the answer is not in the context, say so."
)


def _embed(text: str) -> list[float]:
    return list(_embedder.embed([text]))[0].tolist()


def _generate(question: str, chunks: list[dict]) -> str:
    context = "\n\n".join(
        f"[{c.get('source_document','?')}, page {c.get('page_number','?')}]\n{c.get('text','')}"
        for c in chunks
    )
    resp = _groq_client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user",   "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
        temperature=0.1,
    )
    return resp.choices[0].message.content


# ---------------------------------------------------------------------------
# Retrieval helpers per configuration
# ---------------------------------------------------------------------------

def _retrieve_with_rbac(question: str, role: str, top_k: int = 5) -> list[dict]:
    """Retrieval with RBAC filter (Configs 2, 3, 4)."""
    result = _qdrant.query_points(
        collection_name=QDRANT_COLLECTION,
        query=_embed(question),
        query_filter=Filter(must=[
            FieldCondition(key="access_roles", match=MatchAny(any=[role])),
            FieldCondition(key="is_parent",    match=MatchValue(value=False)),
        ]),
        limit=top_k,
        with_payload=True,
    )
    return [h.payload for h in result.points]


def _retrieve_naive(question: str, role: str, top_k: int = 5) -> list[dict]:
    """Naive retrieval — RBAC filter only, no chunk_type filtering (baseline)."""
    result = _qdrant.query_points(
        collection_name=QDRANT_COLLECTION,
        query=_embed(question),
        query_filter=Filter(must=[
            FieldCondition(key="access_roles", match=MatchAny(any=[role])),
        ]),
        limit=top_k,
        with_payload=True,
    )
    return [h.payload for h in result.points]


# ---------------------------------------------------------------------------
# Pipeline configurations
# ---------------------------------------------------------------------------

def _config_baseline(item: dict) -> tuple[str, list[str]]:
    """Config 1: Naive retrieval, no router, no guardrails."""
    chunks = _retrieve_naive(item["question"], item["role"])
    answer = _generate(item["question"], chunks) if chunks else "No information found."
    return answer, [c.get("text", "") for c in chunks]


def _config_docling(item: dict) -> tuple[str, list[str]]:
    """Config 2: Hierarchical Docling chunks, no router, no guardrails."""
    chunks = _retrieve_with_rbac(item["question"], item["role"])
    answer = _generate(item["question"], chunks) if chunks else "No information found."
    return answer, [c.get("text", "") for c in chunks]


def _config_router(item: dict) -> tuple[str, list[str]]:
    """Config 3: Docling chunks + semantic router, no guardrails."""
    from backend.routing.router import route_query
    routing = route_query(item["question"], item["role"])
    if not routing["allowed"]:
        return routing["message"], []
    chunks = _retrieve_with_rbac(item["question"], item["role"])
    answer = _generate(item["question"], chunks) if chunks else "No information found."
    return answer, [c.get("text", "") for c in chunks]


def _config_full(item: dict) -> tuple[str, list[str]]:
    """Config 4: Full pipeline (Docling + router + guardrails)."""
    from backend.pipeline.chain import query as run_query
    result = run_query(item["question"], item["role"], session_id=f"ablation-{item['id']}")
    contexts = [c.get("text", "") for c in result.get("sources", [])]
    return result["answer"], contexts


CONFIGURATIONS = {
    "1_baseline":    _config_baseline,
    "2_docling":     _config_docling,
    "3_router":      _config_router,
    "4_full":        _config_full,
}


def _evaluate_config(name: str, fn, items: list[dict]) -> dict:
    print(f"\nConfig: {name} ({len(items)} items)")
    samples: list[SingleTurnSample] = []

    for item in items:
        answer, contexts = fn(item)
        samples.append(SingleTurnSample(
            user_input=item["question"],
            response=answer,
            retrieved_contexts=contexts,
            reference=item["ground_truth"],
        ))
        print(f"  processed {item['id']}")

    dataset  = EvaluationDataset(samples=samples)
    llm      = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    emb      = FastEmbedEmbeddings(model_name="BAAI/bge-small-en-v1.5")
    scores   = evaluate(dataset=dataset, metrics=METRICS, llm=llm, embeddings=emb)
    return scores.to_pandas().mean().to_dict()


def run_ablation() -> None:
    with open(GROUND_TRUTH_PATH) as f:
        items = [d for d in json.load(f) if d["test_type"] == "standard"]

    print(f"Running ablation study on {len(items)} standard test cases across {len(CONFIGURATIONS)} configs...\n")

    all_results = {}
    for name, fn in CONFIGURATIONS.items():
        all_results[name] = _evaluate_config(name, fn, items)

    print("\n" + "=" * 70)
    print("ABLATION STUDY RESULTS")
    print("=" * 70)
    metric_names = ["faithfulness", "answer_relevancy", "context_precision", "context_recall", "answer_correctness"]
    header = f"{'Config':<20}" + "".join(f"{m[:12]:>14}" for m in metric_names)
    print(header)
    print("-" * 70)
    for config, scores in all_results.items():
        row = f"{config:<20}" + "".join(f"{scores.get(m, 0):>14.4f}" for m in metric_names)
        print(row)

    ABLATION_PATH.write_text(json.dumps(all_results, indent=2))
    print(f"\nAblation results saved to {ABLATION_PATH}")


if __name__ == "__main__":
    run_ablation()
