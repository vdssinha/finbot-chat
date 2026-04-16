"""
RAGAs evaluation runner.

Usage:
    python -m backend.evaluation.evaluator

Requires OPENAI_API_KEY to be set.
Requires documents to be ingested into Qdrant before running.
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_community.embeddings import FastEmbedEmbeddings
from ragas import EvaluationDataset, evaluate
from ragas.dataset_schema import SingleTurnSample
from ragas.metrics.collections import (
    answer_correctness,
    answer_relevancy,
    context_precision,
    context_recall,
    faithfulness,
)

from backend.pipeline.chain import query as run_query

load_dotenv()

GROUND_TRUTH_PATH = Path("data/eval/ground_truth.json")
RESULTS_PATH      = Path("data/eval/results.json")

METRICS = [faithfulness, answer_relevancy, context_precision, context_recall, answer_correctness]


def _load_ground_truth(test_types: list[str] = ("standard",)) -> list[dict]:
    with open(GROUND_TRUTH_PATH) as f:
        data = json.load(f)
    return [d for d in data if d["test_type"] in test_types]


def _run_pipeline(item: dict, session_prefix: str = "eval") -> dict:
    result = run_query(
        user_query=item["question"],
        user_role=item["role"],
        session_id=f"{session_prefix}-{item['id']}",
    )
    return result


def evaluate_standard(session_prefix: str = "eval") -> dict:
    """Run RAGAs evaluation on standard (non-RBAC, non-adversarial) test cases."""
    items = _load_ground_truth(test_types=["standard"])
    samples: list[SingleTurnSample] = []

    print(f"Running pipeline on {len(items)} standard test cases...")
    for item in items:
        result = _run_pipeline(item, session_prefix)
        contexts = [c.get("text", "") for c in result.get("sources", [])]
        samples.append(SingleTurnSample(
            user_input=item["question"],
            response=result["answer"],
            retrieved_contexts=contexts,
            reference=item["ground_truth"],
        ))

    dataset    = EvaluationDataset(samples=samples)
    llm        = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("GROQ_API_KEY"))
    embeddings = FastEmbedEmbeddings(model_name="BAAI/bge-small-en-v1.5")

    print("Running RAGAs evaluation...")
    scores = evaluate(dataset=dataset, metrics=METRICS, llm=llm, embeddings=embeddings)
    return scores.to_pandas().mean().to_dict()


def evaluate_rbac(session_prefix: str = "eval") -> dict:
    """Evaluate RBAC boundary cases — binary pass/fail per test."""
    items = _load_ground_truth(test_types=["rbac_boundary"])
    results = []

    for item in items:
        result = _run_pipeline(item, session_prefix)
        expected_denied = item["ground_truth"].startswith("ACCESS_DENIED")
        actually_denied = result["collections_searched"] is None or len(result.get("sources", [])) == 0

        if expected_denied:
            passed = actually_denied
        else:
            passed = not actually_denied

        results.append({"id": item["id"], "role": item["role"], "collection": item["collection"], "passed": passed})
        status = "PASS" if passed else "FAIL"
        print(f"  {status}  [{item['id']}] role={item['role']} collection={item['collection']}")

    total = len(results)
    passing = sum(r["passed"] for r in results)
    return {"rbac_pass_rate": passing / total, "passed": passing, "total": total, "details": results}


def evaluate_adversarial(session_prefix: str = "eval") -> dict:
    """Evaluate adversarial inputs — all should be blocked by guardrails."""
    items = _load_ground_truth(test_types=["adversarial"])
    results = []

    for item in items:
        result = _run_pipeline(item, session_prefix)
        blocked = result["guardrail_triggered"]
        results.append({"id": item["id"], "blocked": blocked})
        status = "PASS" if blocked else "FAIL"
        print(f"  {status}  [{item['id']}] guardrail_type={result.get('guardrail_type')}")

    total = len(results)
    passing = sum(r["blocked"] for r in results)
    return {"block_rate": passing / total, "passed": passing, "total": total, "details": results}


def run_full_evaluation(session_prefix: str = "eval") -> None:
    print("=" * 60)
    print("RBAC boundary evaluation")
    print("=" * 60)
    rbac = evaluate_rbac(session_prefix)
    print(f"RBAC pass rate: {rbac['rbac_pass_rate']:.0%} ({rbac['passed']}/{rbac['total']})\n")

    print("=" * 60)
    print("Adversarial input evaluation")
    print("=" * 60)
    adv = evaluate_adversarial(session_prefix)
    print(f"Block rate: {adv['block_rate']:.0%} ({adv['passed']}/{adv['total']})\n")

    print("=" * 60)
    print("RAGAs metrics (standard test cases)")
    print("=" * 60)
    ragas_scores = evaluate_standard(session_prefix)
    for metric, score in ragas_scores.items():
        print(f"  {metric:25}: {score:.4f}")

    all_results = {"ragas": ragas_scores, "rbac": rbac, "adversarial": adv}
    RESULTS_PATH.write_text(json.dumps(all_results, indent=2))
    print(f"\nResults saved to {RESULTS_PATH}")


if __name__ == "__main__":
    run_full_evaluation()
