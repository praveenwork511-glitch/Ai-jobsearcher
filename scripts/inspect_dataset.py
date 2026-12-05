"""Inspect all CSV files in the downloaded Kaggle LinkedIn Job Postings dataset."""

import argparse
from pathlib import Path
import pandas as pd


def inspect_csv(file_path: Path) -> None:
    print(f"\n{'=' * 80}")
    print(f"FILE: {file_path.relative_to(file_path.parent.parent) if file_path.parent.name != '13' else file_path.name}")
    print(f"SIZE: {file_path.stat().st_size / (1024 * 1024):.2f} MB")

    try:
        df = pd.read_csv(file_path, low_memory=False)
    except Exception as exc:
        print(f"ERROR reading {file_path}: {exc}")
        return

    print(f"SHAPE: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print(f"EXACT DUPLICATE ROWS: {df.duplicated().sum():,}")
    print("\nCOLUMNS & MISSING VALUES:")
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        null_pct = (null_count / len(df) * 100) if len(df) > 0 else 0.0
        nunique = int(df[col].nunique(dropna=True))
        print(
            f"  - {col:<30} | dtype={str(df[col].dtype):<10} | "
            f"nulls={null_count:,} ({null_pct:5.1f}%) | unique={nunique:,}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect Kaggle LinkedIn CSV files.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(
            r"C:\Users\prave\.cache\kagglehub\datasets\arshkon\linkedin-job-postings\versions\13"
        ),
        help="Path to extracted dataset directory",
    )
    args = parser.parse_args()

    csv_files = sorted(args.data_dir.rglob("*.csv"))
    print(f"Found {len(csv_files)} CSV files in {args.data_dir}")
    for csv_file in csv_files:
        inspect_csv(csv_file)


if __name__ == "__main__":
    main()
