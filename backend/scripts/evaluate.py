"""Retrieval evaluation harness.

Ingests (or reuses the cached ingestion of) the sample repo in
eval_dataset.json, then runs every question through the same hybrid
search + rerank path used by the chat graph, and reports whether the
expected file shows up in the results plus end-to-end retrieval latency.

Usage:
    uv run python scripts/evaluate.py
"""

import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.graph.nodes.retrieve import FETCH_K
from app.graph.nodes.rerank import TOP_K
from app.ingestion.pipeline import ingest_repo
from app.retrieval.hybrid import hybrid_search
from app.retrieval.reranker import get_reranker

DATASET_PATH = Path(__file__).resolve().parent / "eval_dataset.json"
LOOSE_K = 3


def _is_hit(file_paths: list[str], expected_files: list[str]) -> bool:
    return any(expected in path for path in file_paths for expected in expected_files)


def main() -> None:
    dataset = json.loads(DATASET_PATH.read_text())
    cases = dataset["cases"]

    print(f"Ingesting {dataset['repo_url']} (cached if already ingested)...")
    meta = ingest_repo(dataset["repo_url"])
    print(f"Using collection {meta.collection_name!r} ({meta.total_chunks} chunks)\n")

    reranker = get_reranker()

    rows = []
    for case in cases:
        question = case["question"]
        expected_files = case["expected_files"]

        start = time.monotonic()
        candidates = hybrid_search(meta.collection_name, question, FETCH_K, FETCH_K)
        reranked = reranker.rerank(question, candidates, TOP_K)
        latency_ms = (time.monotonic() - start) * 1000

        file_paths = [chunk.file_path for chunk in reranked]
        hit_loose = _is_hit(file_paths[:LOOSE_K], expected_files)
        hit_full = _is_hit(file_paths[:TOP_K], expected_files)
        top_file = file_paths[0] if file_paths else "-"

        rows.append(
            {
                "question": question,
                "hit_loose": hit_loose,
                "hit_full": hit_full,
                "top_file": top_file,
                "latency_ms": latency_ms,
            }
        )

    _print_table(rows)
    _print_summary(rows)


def _print_table(rows: list[dict]) -> None:
    q_width = max(len(r["question"]) for r in rows)
    q_width = min(q_width, 70)
    header = f"{'Question':<{q_width}}  Hit@{LOOSE_K}  Hit@{TOP_K}  Latency  Top file"
    print(header)
    print("-" * len(header))
    for r in rows:
        question = r["question"] if len(r["question"]) <= q_width else r["question"][: q_width - 3] + "..."
        hit_loose = "yes" if r["hit_loose"] else "no"
        hit_full = "yes" if r["hit_full"] else "no"
        print(f"{question:<{q_width}}  {hit_loose:<6}{hit_full:<6}{r['latency_ms']:>6.0f}ms  {r['top_file']}")


def _print_summary(rows: list[dict]) -> None:
    n = len(rows)
    hit_rate_loose = sum(r["hit_loose"] for r in rows) / n
    hit_rate_full = sum(r["hit_full"] for r in rows) / n
    latencies = [r["latency_ms"] for r in rows]

    print()
    print("Summary")
    print("-------")
    print(f"questions:        {n}")
    print(f"hit rate @{LOOSE_K}:       {hit_rate_loose:.0%}")
    print(f"hit rate @{TOP_K}:       {hit_rate_full:.0%}")
    print(f"latency avg:      {statistics.mean(latencies):.0f}ms")
    print(f"latency p50:      {statistics.median(latencies):.0f}ms")
    print(f"latency p95:      {sorted(latencies)[int(len(latencies) * 0.95) - 1]:.0f}ms")


if __name__ == "__main__":
    main()
