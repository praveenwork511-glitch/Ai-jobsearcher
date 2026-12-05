"""Clean, normalize, and sample the Kaggle LinkedIn Job Postings dataset."""

import argparse
import json
from pathlib import Path
import pandas as pd


DEFAULT_RAW_DIR = Path(
    r"C:\Users\prave\.cache\kagglehub\datasets\arshkon\linkedin-job-postings\versions\13"
)


def clean_dataset(raw_dir: Path, out_dir: Path, sample_size: int = 3000, seed: int = 42) -> dict:
    sample_dir = out_dir / "sample"
    processed_dir = out_dir / "processed"
    sample_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load raw CSVs
    postings = pd.read_csv(raw_dir / "postings.csv", low_memory=False)
    companies = pd.read_csv(raw_dir / "companies" / "companies.csv", low_memory=False)
    job_skills = pd.read_csv(raw_dir / "jobs" / "job_skills.csv", low_memory=False)
    skills_map = pd.read_csv(raw_dir / "mappings" / "skills.csv", low_memory=False)

    raw_counts = {
        "postings": len(postings),
        "companies": len(companies),
        "job_skills": len(job_skills),
        "skills_map": len(skills_map),
    }

    # 2. Clean companies
    companies = companies.dropna(subset=["company_id", "name"]).drop_duplicates(subset=["company_id"])
    companies["company_id"] = companies["company_id"].astype("int64")
    companies["name"] = companies["name"].astype(str).str.strip()
    companies["description"] = companies["description"].fillna("").astype(str).str.strip()
    companies["country"] = companies["country"].fillna("").astype(str).str.strip()
    companies["state"] = companies["state"].fillna("").astype(str).str.strip()
    companies["city"] = companies["city"].fillna("").astype(str).str.strip()
    companies["url"] = companies["url"].fillna("").astype(str).str.strip()
    valid_company_ids = set(companies["company_id"].tolist())

    # 3. Clean postings
    postings = postings.drop_duplicates(subset=["job_id"])
    postings = postings.dropna(subset=["job_id", "title", "description", "company_id"])
    postings["job_id"] = postings["job_id"].astype("int64")
    postings["company_id"] = postings["company_id"].astype("int64")
    postings = postings[postings["company_id"].isin(valid_company_ids)]

    postings["title"] = postings["title"].astype(str).str.strip()
    postings["description"] = postings["description"].astype(str).str.strip()
    postings = postings[postings["description"].str.len() >= 50]

    postings["location"] = postings["location"].fillna("Not Specified").astype(str).str.strip()
    postings["formatted_work_type"] = (
        postings["formatted_work_type"].fillna("Not Specified").astype(str).str.strip()
    )
    postings["formatted_experience_level"] = (
        postings["formatted_experience_level"].fillna("Not Specified").astype(str).str.strip()
    )
    postings["remote_allowed"] = postings["remote_allowed"].fillna(0).astype(float) == 1.0
    postings["job_posting_url"] = postings["job_posting_url"].fillna("").astype(str).str.strip()
    postings["application_url"] = postings["application_url"].fillna("").astype(str).str.strip()

    # Keep only relevant columns for our normalized schema
    job_cols = [
        "job_id",
        "company_id",
        "title",
        "description",
        "location",
        "formatted_work_type",
        "formatted_experience_level",
        "remote_allowed",
        "min_salary",
        "med_salary",
        "max_salary",
        "normalized_salary",
        "currency",
        "pay_period",
        "job_posting_url",
        "application_url",
        "listed_time",
    ]
    postings_clean = postings[job_cols].copy()

    # 4. Clean skills & job_skills
    skills_clean = skills_map.dropna(subset=["skill_abr", "skill_name"]).drop_duplicates(
        subset=["skill_abr"]
    )
    skills_clean["skill_abr"] = skills_clean["skill_abr"].astype(str).str.strip()
    skills_clean["skill_name"] = skills_clean["skill_name"].astype(str).str.strip()

    valid_job_ids = set(postings_clean["job_id"].tolist())
    valid_skill_abrs = set(skills_clean["skill_abr"].tolist())
    job_skills_clean = job_skills.dropna(subset=["job_id", "skill_abr"]).drop_duplicates(
        subset=["job_id", "skill_abr"]
    )
    job_skills_clean["job_id"] = job_skills_clean["job_id"].astype("int64")
    job_skills_clean["skill_abr"] = job_skills_clean["skill_abr"].astype(str).str.strip()
    job_skills_clean = job_skills_clean[
        job_skills_clean["job_id"].isin(valid_job_ids)
        & job_skills_clean["skill_abr"].isin(valid_skill_abrs)
    ]

    # 5. Save full processed dataset
    companies.to_csv(processed_dir / "companies.csv", index=False)
    skills_clean.to_csv(processed_dir / "skills.csv", index=False)
    postings_clean.to_csv(processed_dir / "jobs.csv", index=False)
    job_skills_clean.to_csv(processed_dir / "job_skills.csv", index=False)

    # 6. Create representative stratified sample
    actual_sample_size = min(sample_size, len(postings_clean))
    jobs_sample = (
        postings_clean.groupby("formatted_work_type", group_keys=False)
        .apply(
            lambda x: x.sample(
                n=max(1, int(round(actual_sample_size * len(x) / len(postings_clean)))),
                random_state=seed,
            )
            if len(x) > 0
            else x,
            include_groups=False,
        )
    )
    # Re-attach formatted_work_type if dropped by include_groups=False
    jobs_sample = postings_clean.loc[jobs_sample.index].head(actual_sample_size).copy()

    sample_job_ids = set(jobs_sample["job_id"].tolist())
    sample_company_ids = set(jobs_sample["company_id"].tolist())

    companies_sample = companies[companies["company_id"].isin(sample_company_ids)].copy()
    job_skills_sample = job_skills_clean[job_skills_clean["job_id"].isin(sample_job_ids)].copy()

    companies_sample.to_csv(sample_dir / "companies.csv", index=False)
    skills_clean.to_csv(sample_dir / "skills.csv", index=False)
    jobs_sample.to_csv(sample_dir / "jobs.csv", index=False)
    job_skills_sample.to_csv(sample_dir / "job_skills.csv", index=False)

    report = {
        "raw_counts": raw_counts,
        "processed_counts": {
            "companies": len(companies),
            "skills": len(skills_clean),
            "jobs": len(postings_clean),
            "job_skills": len(job_skills_clean),
        },
        "sample_counts": {
            "companies": len(companies_sample),
            "skills": len(skills_clean),
            "jobs": len(jobs_sample),
            "job_skills": len(job_skills_sample),
        },
        "sample_work_types": jobs_sample["formatted_work_type"].value_counts().to_dict(),
        "sample_experience_levels": jobs_sample["formatted_experience_level"].value_counts().to_dict(),
        "sample_remote_count": int(jobs_sample["remote_allowed"].sum()),
    }

    with open(out_dir / "cleaning_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean and sample Kaggle LinkedIn dataset.")
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--out-dir", type=Path, default=Path("data"))
    parser.add_argument("--sample-size", type=int, default=3000)
    args = parser.parse_args()

    report = clean_dataset(args.raw_dir, args.out_dir, sample_size=args.sample_size)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
