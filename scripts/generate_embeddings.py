"""Generate Sentence-Transformer embeddings for jobs missing embeddings in PostgreSQL."""

import argparse
import sys
import time
from pathlib import Path
from sentence_transformers import SentenceTransformer
from sqlalchemy import select

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models.job import Job


def generate_embeddings(batch_size: int = 64, limit: int | None = None) -> dict:
    settings = get_settings()
    model = SentenceTransformer(settings.embedding_model_name)

    start = time.perf_counter()
    updated = 0

    with SessionLocal() as db:
        stmt = select(Job).where(Job.embedding.is_(None)).order_by(Job.job_id)
        if limit:
            stmt = stmt.limit(limit)
        jobs = db.execute(stmt).scalars().all()

        total = len(jobs)
        for i in range(0, total, batch_size):
            batch = jobs[i : i + batch_size]
            texts = [
                f"{j.title}\nLocation: {j.location}\n{j.description[:1500]}"
                for j in batch
            ]
            vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            for job, vec in zip(batch, vectors):
                job.embedding = vec.tolist()
            db.commit()
            updated += len(batch)
            print(f"Embedded {updated}/{total} jobs...")

    elapsed = time.perf_counter() - start
    return {"embedded_jobs": updated, "elapsed_seconds": round(elapsed, 2)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate job description embeddings.")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    result = generate_embeddings(batch_size=args.batch_size, limit=args.limit)
    print(result)


if __name__ == "__main__":
    main()
