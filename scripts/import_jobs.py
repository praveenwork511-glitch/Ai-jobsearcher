"""Idempotent, transactional PostgreSQL import script for cleaned job postings."""

import argparse
import json
import sys
from pathlib import Path
import pandas as pd
from sqlalchemy.dialects.postgresql import insert

# Allow importing backend app modules
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal
from app.models.job import Company, Job, JobSkill, Skill


def _clean_float(val):
    return None if pd.isna(val) else float(val)


def import_data(data_dir: Path, batch_size: int = 500) -> dict:
    companies_df = pd.read_csv(data_dir / "companies.csv")
    skills_df = pd.read_csv(data_dir / "skills.csv")
    jobs_df = pd.read_csv(data_dir / "jobs.csv")
    job_skills_df = pd.read_csv(data_dir / "job_skills.csv")

    report = {"data_dir": str(data_dir), "inserted": {}, "source_rows": {}}

    with SessionLocal() as db:
        # 1. Companies
        company_rows = [
            {
                "company_id": int(r["company_id"]),
                "name": str(r["name"]),
                "description": "" if pd.isna(r["description"]) else str(r["description"]),
                "company_size": _clean_float(r["company_size"]),
                "country": "" if pd.isna(r["country"]) else str(r["country"]),
                "state": "" if pd.isna(r["state"]) else str(r["state"]),
                "city": "" if pd.isna(r["city"]) else str(r["city"]),
                "url": "" if pd.isna(r["url"]) else str(r["url"]),
            }
            for _, r in companies_df.iterrows()
        ]
        report["source_rows"]["companies"] = len(company_rows)
        inserted_companies = 0
        for i in range(0, len(company_rows), batch_size):
            stmt = insert(Company).values(company_rows[i : i + batch_size]).on_conflict_do_nothing(
                index_elements=["company_id"]
            )
            res = db.execute(stmt)
            inserted_companies += res.rowcount or 0
        report["inserted"]["companies"] = inserted_companies

        # 2. Skills
        skill_rows = [
            {"skill_abr": str(r["skill_abr"]), "skill_name": str(r["skill_name"])}
            for _, r in skills_df.iterrows()
        ]
        report["source_rows"]["skills"] = len(skill_rows)
        stmt = insert(Skill).values(skill_rows).on_conflict_do_nothing(index_elements=["skill_abr"])
        res = db.execute(stmt)
        report["inserted"]["skills"] = res.rowcount or 0

        # 3. Jobs
        job_rows = [
            {
                "job_id": int(r["job_id"]),
                "company_id": int(r["company_id"]),
                "title": str(r["title"]),
                "description": str(r["description"]),
                "location": str(r["location"]),
                "formatted_work_type": str(r["formatted_work_type"]),
                "formatted_experience_level": str(r["formatted_experience_level"]),
                "remote_allowed": bool(r["remote_allowed"]),
                "min_salary": _clean_float(r["min_salary"]),
                "med_salary": _clean_float(r["med_salary"]),
                "max_salary": _clean_float(r["max_salary"]),
                "normalized_salary": _clean_float(r["normalized_salary"]),
                "currency": None if pd.isna(r["currency"]) else str(r["currency"]),
                "pay_period": None if pd.isna(r["pay_period"]) else str(r["pay_period"]),
                "job_posting_url": None if pd.isna(r["job_posting_url"]) else str(r["job_posting_url"]),
                "application_url": None if pd.isna(r["application_url"]) else str(r["application_url"]),
                "listed_time": _clean_float(r["listed_time"]),
            }
            for _, r in jobs_df.iterrows()
        ]
        report["source_rows"]["jobs"] = len(job_rows)
        inserted_jobs = 0
        for i in range(0, len(job_rows), batch_size):
            stmt = insert(Job).values(job_rows[i : i + batch_size]).on_conflict_do_nothing(
                index_elements=["job_id"]
            )
            res = db.execute(stmt)
            inserted_jobs += res.rowcount or 0
        report["inserted"]["jobs"] = inserted_jobs

        # 4. JobSkills
        js_rows = [
            {"job_id": int(r["job_id"]), "skill_abr": str(r["skill_abr"])}
            for _, r in job_skills_df.iterrows()
        ]
        report["source_rows"]["job_skills"] = len(js_rows)
        inserted_js = 0
        for i in range(0, len(js_rows), batch_size):
            stmt = insert(JobSkill).values(js_rows[i : i + batch_size]).on_conflict_do_nothing(
                index_elements=["job_id", "skill_abr"]
            )
            res = db.execute(stmt)
            inserted_js += res.rowcount or 0
        report["inserted"]["job_skills"] = inserted_js

        db.commit()

    report_path = data_dir.parent / "import_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Import cleaned job data into PostgreSQL.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/sample"))
    parser.add_argument("--batch-size", type=int, default=500)
    args = parser.parse_args()
    report = import_data(args.data_dir, batch_size=args.batch_size)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
