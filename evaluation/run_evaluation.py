"""Evaluate keyword, semantic, and hybrid retrieval on 30 natural-language queries."""

import csv
import json
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal
from app.retrieval.search_service import search_jobs_in_db
from app.schemas.job import SearchRequest


def _is_relevant(job, expected_skills: list[str], query: str) -> bool:
    job_skills = {s.lower() for s in job.skills}
    if any(es.lower() in job_skills for es in expected_skills):
        return True
    tokens = [t.lower() for t in query.split() if len(t) > 2]
    title_lower = job.title.lower()
    return any(t in title_lower for t in tokens[:3])


def run_evaluation() -> dict:
    queries_path = Path(__file__).parent / "queries.json"
    reports_dir = Path(__file__).parent / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    with open(queries_path, "r", encoding="utf-8") as f:
        queries = json.load(f)

    modes = ["keyword", "semantic", "hybrid"]
    summary = {}
    detailed_rows = []

    with SessionLocal() as db:
        for mode in modes:
            p5_list = []
            hit5_list = []
            latencies = []

            for q in queries:
                req = SearchRequest(
                    query=q["query"],
                    skills=q.get("expected_skills", []),
                    mode=mode,
                    limit=5,
                    offset=0,
                )
                t0 = time.perf_counter()
                results, _ = search_jobs_in_db(db, req)
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                latencies.append(elapsed_ms)

                rel_hits = sum(
                    1 for r in results if _is_relevant(r, q.get("expected_skills", []), q["query"])
                )
                p5 = rel_hits / 5.0
                hit5 = 1.0 if rel_hits > 0 else 0.0
                p5_list.append(p5)
                hit5_list.append(hit5)

                detailed_rows.append(
                    {
                        "mode": mode,
                        "query_id": q["id"],
                        "query": q["query"],
                        "precision_at_5": round(p5, 4),
                        "hit_rate_at_5": hit5,
                        "latency_ms": round(elapsed_ms, 2),
                    }
                )

            summary[mode] = {
                "num_queries": len(queries),
                "mean_precision_at_5": round(sum(p5_list) / len(p5_list), 4),
                "hit_rate_at_5": round(sum(hit5_list) / len(hit5_list), 4),
                "mean_latency_ms": round(sum(latencies) / len(latencies), 2),
            }

    with open(reports_dir / "evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    with open(reports_dir / "evaluation_details.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["mode", "query_id", "query", "precision_at_5", "hit_rate_at_5", "latency_ms"]
        )
        writer.writeheader()
        writer.writerows(detailed_rows)

    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_evaluation()
