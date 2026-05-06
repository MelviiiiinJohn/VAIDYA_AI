"""
Vaidya-AI Evaluation Metrics
──────────────────────────────
Standard IR metrics for evaluating retrieval quality.

All functions:
  - Accept  retrieved : list[str]   (herb names, ranked by relevance)
  - Accept  relevant  : list[str]   (gold-standard herb names, unordered)
  - Accept  k         : int         (cutoff)
  - Return  float in [0, 1]
  - Handle  empty lists and k > len(retrieved) gracefully

Functions provided:
  precision_at_k    — fraction of top-k retrieved that are relevant
  recall_at_k       — fraction of relevant found in top-k
  f1_at_k           — harmonic mean of P@k and R@k
  ndcg_at_k         — Normalised Discounted Cumulative Gain
  mrr               — Mean Reciprocal Rank
  hit_rate_at_k     — 1 if ≥1 relevant item in top-k, else 0
  average_precision — area under P-R curve (AP)
"""

from __future__ import annotations

import math


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Core Metrics                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

def _normalise(items: list[str]) -> list[str]:
    """Lower-case strip for case-insensitive comparison."""
    return [x.strip().lower() for x in items]


def precision_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    """
    Precision@K — fraction of top-k retrieved items that are relevant.

    P@k = |retrieved[:k] ∩ relevant| / k

    Returns 0.0 if k <= 0 or retrieved is empty.
    """
    if k <= 0 or not retrieved or not relevant:
        return 0.0

    top_k = _normalise(retrieved[:k])
    rel_set = set(_normalise(relevant))
    hits = sum(1 for h in top_k if h in rel_set)
    return hits / k


def recall_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    """
    Recall@K — fraction of relevant items found in top-k.

    R@k = |retrieved[:k] ∩ relevant| / |relevant|

    Returns 0.0 if relevant is empty.
    """
    if not relevant or not retrieved or k <= 0:
        return 0.0

    top_k = _normalise(retrieved[:k])
    rel_set = set(_normalise(relevant))
    hits = sum(1 for h in top_k if h in rel_set)
    return hits / len(rel_set)


def f1_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    """
    F1@K — harmonic mean of Precision@K and Recall@K.

    F1@k = 2 × P@k × R@k / (P@k + R@k)

    Returns 0.0 if both P and R are 0.
    """
    p = precision_at_k(retrieved, relevant, k)
    r = recall_at_k(retrieved, relevant, k)
    if p + r == 0:
        return 0.0
    return 2 * p * r / (p + r)


def ndcg_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    """
    NDCG@K — Normalised Discounted Cumulative Gain.

    Binary relevance: gain = 1 if item is relevant, else 0.
    DCG@k  = Σ rel_i / log2(i+1)  for i in 1..k
    IDCG@k = DCG of ideal ranking (all relevant at top)
    NDCG@k = DCG@k / IDCG@k

    Returns 0.0 if relevant is empty or IDCG = 0.
    """
    if k <= 0 or not retrieved or not relevant:
        return 0.0

    rel_set = set(_normalise(relevant))
    top_k = _normalise(retrieved[:k])

    dcg = sum(
        1.0 / math.log2(i + 2)          # i+2 because log2(1)=0 → use log2(pos+1)
        for i, item in enumerate(top_k)
        if item in rel_set
    )

    # Ideal: min(|relevant|, k) relevant items at top positions
    ideal_hits = min(len(rel_set), k)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(ideal_hits))

    if idcg == 0:
        return 0.0
    return dcg / idcg


def mrr(retrieved: list[str], relevant: list[str]) -> float:
    """
    Mean Reciprocal Rank — reciprocal of rank of first relevant hit.

    MRR = 1 / rank_of_first_relevant

    Returns 0.0 if no relevant item is found.
    """
    if not retrieved or not relevant:
        return 0.0

    rel_set = set(_normalise(relevant))
    for rank, item in enumerate(_normalise(retrieved), start=1):
        if item in rel_set:
            return 1.0 / rank
    return 0.0


def hit_rate_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    """
    Hit Rate@K — 1.0 if at least one relevant item appears in top-k, else 0.0.

    Also known as Recall@K (binary) or Success@K.
    """
    if k <= 0 or not retrieved or not relevant:
        return 0.0

    top_k = set(_normalise(retrieved[:k]))
    rel_set = set(_normalise(relevant))
    return 1.0 if top_k & rel_set else 0.0


def average_precision(retrieved: list[str], relevant: list[str]) -> float:
    """
    Average Precision — area under the Precision-Recall curve.

    AP = (1/R) × Σ P@k × rel(k)   for k in 1..|retrieved|
    where R = |relevant|, rel(k) = 1 if item at position k is relevant.

    Returns 0.0 if relevant or retrieved is empty.
    """
    if not retrieved or not relevant:
        return 0.0

    rel_set = set(_normalise(relevant))
    norm_retrieved = _normalise(retrieved)

    num_relevant = len(rel_set)
    hits = 0
    precision_sum = 0.0

    for rank, item in enumerate(norm_retrieved, start=1):
        if item in rel_set:
            hits += 1
            precision_sum += hits / rank   # P@rank

    if num_relevant == 0:
        return 0.0
    return precision_sum / num_relevant


# ╔══════════════════════════════════════════════════════════════════╗
# ║  Convenience: compute all metrics at once                      ║
# ╚══════════════════════════════════════════════════════════════════╝

def compute_all_metrics(
    retrieved: list[str],
    relevant: list[str],
    ks: list[int] = [1, 3, 5, 8],
) -> dict:
    """
    Compute the full metric suite for a single query.

    Returns a dict with keys:
      precision_at_{k}, recall_at_{k}, f1_at_{k}, ndcg_at_{k},
      hit_rate_at_{k}  for each k,
      mrr, average_precision
    """
    results: dict = {}

    for k in ks:
        results[f"precision_at_{k}"] = round(precision_at_k(retrieved, relevant, k), 4)
        results[f"recall_at_{k}"]    = round(recall_at_k(retrieved, relevant, k), 4)
        results[f"f1_at_{k}"]        = round(f1_at_k(retrieved, relevant, k), 4)
        results[f"ndcg_at_{k}"]      = round(ndcg_at_k(retrieved, relevant, k), 4)
        results[f"hit_rate_at_{k}"]  = round(hit_rate_at_k(retrieved, relevant, k), 4)

    results["mrr"]               = round(mrr(retrieved, relevant), 4)
    results["average_precision"] = round(average_precision(retrieved, relevant), 4)

    return results


if __name__ == "__main__":
    # Quick sanity check
    retrieved_test = ["Ashwagandha", "Brahmi", "Neem", "Tulsi", "Guduchi"]
    relevant_test  = ["Ashwagandha", "Brahmi", "Guduchi"]

    print("=== Metric Sanity Check ===")
    metrics = compute_all_metrics(retrieved_test, relevant_test)
    for k, v in metrics.items():
        print(f"  {k:<25} = {v:.4f}")
