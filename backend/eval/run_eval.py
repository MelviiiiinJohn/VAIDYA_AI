"""
Vaidya-AI Evaluation Runner
─────────────────────────────
Runs the full evaluation pipeline:
  1. Loads the 25-query ground-truth dataset
  2. For each query calls hybrid_search() with per-component latency timing
  3. Computes all IR metrics at k = 1, 3, 5, 8
  4. Saves full results to backend/eval/results/eval_results.json
  5. Prints a clean summary table to stdout

Usage (from the backend/ directory):
    python -m eval.run_eval

Latency strategy:
  - total_latency_ms  : wall-clock time for the full hybrid_search() call
  - faiss_latency_ms  : time inside semantic_search() (FAISS embed + search)
  - graph_latency_ms  : time inside graph_search() (NetworkX traversal)
  Both sub-timers are measured by temporarily monkey-patching the methods
  of the retriever instance, so no production code is modified.
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ── Path setup so `engine.*` imports work when run as `python -m eval.run_eval`
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.chdir(BACKEND_DIR)   # ensure relative paths (data/, faiss_index/) resolve

from engine.hybrid_retriever import HybridRetriever, HybridResults
from eval.eval_dataset import get_eval_dataset
from eval.metrics import compute_all_metrics

# ── Output directory
RESULTS_DIR = Path(__file__).resolve().parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

KS = [1, 3, 5, 8]


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Timed Retriever Wrapper                                       ║
# ╚══════════════════════════════════════════════════════════════════╝

class TimedRetriever(HybridRetriever):
    """
    Subclass of HybridRetriever that records per-component latencies
    without modifying the production code.

    After calling hybrid_search_timed(), the instance exposes:
      last_faiss_ms  : float  — FAISS semantic search time in ms
      last_graph_ms  : float  — NetworkX graph search time in ms
    """

    last_faiss_ms: float = 0.0
    last_graph_ms: float = 0.0

    def graph_search(self, query_symptoms):  # type: ignore[override]
        t0 = time.perf_counter()
        result = super().graph_search(query_symptoms)
        self.last_graph_ms = (time.perf_counter() - t0) * 1000
        return result

    def semantic_search(self, query, top_k=8):  # type: ignore[override]
        t0 = time.perf_counter()
        result = super().semantic_search(query, top_k=top_k)
        self.last_faiss_ms = (time.perf_counter() - t0) * 1000
        return result

    def hybrid_search_timed(
        self,
        symptoms: list[str],
        query: str,
        top_k: int = 8,
    ) -> tuple[HybridResults, float, float, float]:
        """
        Returns (results, total_ms, faiss_ms, graph_ms).
        """
        t0 = time.perf_counter()
        results = self.hybrid_search(symptoms=symptoms, query=query, top_k=top_k)
        total_ms = (time.perf_counter() - t0) * 1000
        return results, total_ms, self.last_faiss_ms, self.last_graph_ms


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Evaluation Loop                                               ║
# ╚══════════════════════════════════════════════════════════════════╝

def run_evaluation() -> dict[str, Any]:
    """
    Full evaluation over all 25 ground-truth queries.
    Returns a results dict suitable for JSON serialisation.
    """
    dataset = get_eval_dataset()
    retriever = TimedRetriever()

    per_query_results: list[dict] = []
    aggregate_metrics: dict[str, list[float]] = {}

    # Initialise aggregate accumulators
    dummy_metrics = compute_all_metrics([], [], KS)
    for key in dummy_metrics:
        aggregate_metrics[key] = []
    aggregate_metrics["total_latency_ms"] = []
    aggregate_metrics["faiss_latency_ms"] = []
    aggregate_metrics["graph_latency_ms"] = []

    print("\n" + "=" * 80)
    print("  Vaidya-AI -- Retrieval Evaluation")
    print("=" * 80)
    print(f"  Queries : {len(dataset)}")
    print(f"  K values: {KS}")
    print("=" * 80 + "\n")

    for idx, entry in enumerate(dataset, start=1):
        query    = entry["query"]
        symptoms = entry["symptoms"]
        relevant = entry["relevant_herbs"]

        print(f"[{idx:02d}/{len(dataset)}] {query[:65]}...", end="", flush=True)

        # ── Run timed retrieval
        results, total_ms, faiss_ms, graph_ms = retriever.hybrid_search_timed(
            symptoms=symptoms,
            query=query,
            top_k=KS[-1],   # always retrieve max k
        )

        # ── Extract retrieved herb names (ranked)
        retrieved = [h.herb_name for h in results.recommended_herbs]

        # ── Compute metrics
        metrics = compute_all_metrics(retrieved, relevant, KS)

        # ── Store per-herb score breakdown
        herb_breakdown = [
            {
                "herb_name":     h.herb_name,
                "source":        h.source,
                "graph_score":   h.graph_score,
                "semantic_score": h.semantic_score,
                "hybrid_boost":  h.hybrid_boost,
                "final_score":   h.final_score,
            }
            for h in results.recommended_herbs
        ]

        per_query_results.append({
            "idx":              idx,
            "query":            query,
            "symptoms":         symptoms,
            "relevant_herbs":   relevant,
            "retrieved_herbs":  retrieved,
            "herb_breakdown":   herb_breakdown,
            "retrieval_source": results.retrieval_source,
            "query_type":       results.query_type,
            "graph_confidence": results.graph_confidence,
            "semantic_confidence": results.semantic_confidence,
            "weights_used":     results.weights_used,
            "total_latency_ms": round(total_ms, 3),
            "faiss_latency_ms": round(faiss_ms, 3),
            "graph_latency_ms": round(graph_ms, 3),
            "metrics":          metrics,
        })

        # Accumulate for aggregation
        for key, val in metrics.items():
            aggregate_metrics[key].append(val)
        aggregate_metrics["total_latency_ms"].append(total_ms)
        aggregate_metrics["faiss_latency_ms"].append(faiss_ms)
        aggregate_metrics["graph_latency_ms"].append(graph_ms)

        p5 = metrics.get("precision_at_5", 0)
        r5 = metrics.get("recall_at_5", 0)
        print(f"  P@5={p5:.2f}  R@5={r5:.2f}  latency={total_ms:.0f}ms")

    # ── Compute aggregated means
    mean_metrics: dict[str, float] = {
        k: round(sum(v) / len(v), 4)
        for k, v in aggregate_metrics.items()
        if v
    }

    output = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "num_queries": len(dataset),
        "k_values": KS,
        "mean_metrics": mean_metrics,
        "per_query_results": per_query_results,
    }

    return output


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Summary Table Printer                                         ║
# ╚══════════════════════════════════════════════════════════════════╝

def print_summary(results: dict) -> None:
    mm = results["mean_metrics"]

    print("\n" + "=" * 80)
    print("  EVALUATION SUMMARY  (mean over all queries)")
    print("=" * 80)

    # Precision / Recall / F1 table
    print(f"\n  {'Metric':<25} {'@1':>8} {'@3':>8} {'@5':>8} {'@8':>8}")
    print(f"  {'-'*25} {'-'*8} {'-'*8} {'-'*8} {'-'*8}")
    for metric_prefix, label in [
        ("precision_at", "Precision"),
        ("recall_at",    "Recall"),
        ("f1_at",        "F1"),
        ("ndcg_at",      "NDCG"),
        ("hit_rate_at",  "Hit Rate"),
    ]:
        row = f"  {label:<25}"
        for k in KS:
            val = mm.get(f"{metric_prefix}_{k}", 0)
            row += f" {val:>8.4f}"
        print(row)

    print(f"\n  {'MRR':<25} {mm.get('mrr', 0):>8.4f}")
    print(f"  {'Avg Precision (MAP)':<25} {mm.get('average_precision', 0):>8.4f}")

    # Latency table
    print(f"\n  Latency (ms)            Mean")
    print(f"  {'-'*40}")
    print(f"  {'Total (end-to-end)':<25} {mm.get('total_latency_ms', 0):>8.1f}")
    print(f"  {'FAISS semantic search':<25} {mm.get('faiss_latency_ms', 0):>8.1f}")
    print(f"  {'NetworkX graph search':<25} {mm.get('graph_latency_ms', 0):>8.1f}")

    print("\n" + "=" * 80 + "\n")


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Entry Point                                                   ║
# ╚══════════════════════════════════════════════════════════════════╝

def main() -> None:
    results = run_evaluation()

    # Save JSON results
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = RESULTS_DIR / f"eval_results_{ts}.json"
    # Also write a fixed-name latest file for plot_metrics.py
    latest_path = RESULTS_DIR / "eval_results.json"

    for path in [out_path, latest_path]:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n  Results saved to: {out_path}")
    print_summary(results)
    print(f"  Plots: run  python -m eval.plot_metrics  to generate charts.\n")


if __name__ == "__main__":
    main()
