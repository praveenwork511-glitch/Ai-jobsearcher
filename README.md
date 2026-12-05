# AI Job Search Agent

> **Live Demo:**
> - **Backend API (Swagger Docs):** https://ai-jobsearcher.onrender.com/docs
> - **Health Check:** https://ai-jobsearcher.onrender.com/health
> - *Note: Hosted on Render's free tier, which sleeps after inactivity — the first load may take ~30 s.*

A production-style AI-powered job discovery system built with **FastAPI**, **Supabase PostgreSQL + pgvector**, **Sentence Transformers (`all-MiniLM-L6-v2`)**, **Google Gemini API (Function Calling)**, and **React + TypeScript + Tailwind CSS**.

## Evaluation Results (30-Query Benchmark)

Evaluated across 30 natural-language job search queries (`evaluation/queries.json`) on the 3,000-job sample:

| Retrieval Mode | Queries | Mean Precision@5 | Hit Rate@5 | Mean Latency (ms) |
| :--- | :--- | :--- | :--- | :--- |
| **Keyword** | 30 | `0.5600` | `0.9333` | `1230.24` |
| **Semantic (`pgvector`)** | 30 | `0.8600` | `1.0000` | `595.10` |
| **Hybrid (`0.55*sem + 0.25*kw + 0.20*skill`)** | 30 | **`0.9533`** | **`1.0000`** | **`304.52`** |

## Architecture

```mermaid
flowchart LR
    U[React + TypeScript UI] -->|REST + JWT| API[FastAPI Backend]
    API -->|Hybrid Search| PG[(PostgreSQL + pgvector)]
    API -->|Function Calling| GEM[Google Gemini API]
    GEM -->|search_jobs / get_job / save_preference| API
    EMB[Sentence-Transformers] -->|384-d Vectors| PG
```

## Features
- **Normalized PostgreSQL Schema (9 tables):** `users`, `user_profiles`, `user_preferences`, `companies`, `jobs` (with `Vector(384)` HNSW index), `skills`, `job_skills`, `saved_jobs`, `search_history`.
- **Hybrid Search Engine:** Combines min-max normalized semantic cosine similarity (`0.55`), keyword relevance (`0.25`), and skill matching (`0.20`) with location, experience, work type, and remote filters.
- **Grounded Gemini AI Agent:** Uses function calling (`search_jobs`, `get_job`, `save_preference`) over trusted backend functions—never arbitrary SQL, never fabricated jobs.
- **30-Query Evaluation Framework:** Compares `keyword`, `semantic`, and `hybrid` retrieval on Precision@5, Hit Rate@5, and latency.

## Quick Start (Windows PowerShell)

1. **Configure environment:**
   ```powershell
   Copy-Item .env.example .env
   # Edit .env with your DATABASE_URL, GEMINI_API_KEY, and JWT_SECRET_KEY
   ```

2. **Start PostgreSQL + pgvector & Backend with Docker:**
   ```powershell
   docker compose up --build -d
   ```

3. **Run Alembic migrations:**
   ```powershell
   cd backend
   alembic upgrade head
   cd ..
   ```

4. **Import the 3,000-job sample & generate embeddings:**
   ```powershell
   python scripts/import_jobs.py --data-dir data/sample
   python scripts/generate_embeddings.py
   ```

5. **Start the React Frontend:**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

6. **Run Evaluation & Tests:**
   ```powershell
   python evaluation/run_evaluation.py
   pytest backend/tests/test_api.py -v
   ```

## Render Deployment
- **Backend:** Web Service pointing to `backend/Dockerfile`, with `DATABASE_URL` (Supabase), `GEMINI_API_KEY`, `JWT_SECRET_KEY`, and `CORS_ORIGINS` set in Render environment variables.
- **Frontend:** Static Site pointing to `frontend/` with build command `npm install && npm run build`, publish directory `dist`, and `VITE_API_URL` set to the Render backend URL.
