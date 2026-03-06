"""
download_ospi_data.py
Downloads real OSPI Report Card Assessment data for Kent School District
directly from the Washington State Open Data Portal (data.wa.gov) via Socrata API.

Downloads all available school years (2017-18 through 2024-25) filtered to:
  - Kent School District
  - ELA subject
  - Grades 3-8
  - All student groups (All Students, Hispanic/Latino, Black/African American, etc.)

Usage:
    python3 download_ospi_data.py
    python3 download_ospi_data.py --year 2023-24
    python3 download_ospi_data.py --year all
"""

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

OUTPUT_DIR = Path(__file__).parent / "data" / "ospi"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Socrata dataset IDs for each school year on data.wa.gov
DATASETS = {
    "2024-25": "h5d9-vgwi",
    "2023-24": "x73g-mrqp",
    "2022-23": "xh7m-utwp",
    "2021-22": "v928-8kke",
    "2018-19": "5y3z-mgxd",
    "2017-18": "spyf-ga46",
}

SOCRATA_BASE = "https://data.wa.gov/resource/{dataset_id}.csv"

# SoQL query — filter server-side so we only download ~hundreds of rows, not millions
QUERY_PARAMS = {
    "$where": "DistrictName='Kent School District' AND TestSubject='ELA'",
    "$limit": "5000",  # more than enough for one district
    "$order": "SchoolName,GradeLevel,StudentGroup",
}

GRADES_TO_KEEP = {"03", "3", "04", "4", "05", "5", "06", "6", "07", "7", "08", "8"}


def download_year(year: str, dataset_id: str) -> pd.DataFrame | None:
    url = SOCRATA_BASE.format(dataset_id=dataset_id)
    print(f"  Fetching {year} (dataset {dataset_id})...", end=" ", flush=True)

    try:
        resp = requests.get(url, params=QUERY_PARAMS, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"FAILED — {e}")
        return None

    if not resp.text.strip():
        print("empty response")
        return None

    from io import StringIO
    df = pd.read_csv(StringIO(resp.text), low_memory=False)

    if df.empty:
        print("0 rows (no Kent ELA data in this dataset)")
        return None

    # Normalise grade column — datasets use "03", "3", "Grade 3", etc.
    grade_col = next((c for c in df.columns if "grade" in c.lower()), None)
    if grade_col:
        df[grade_col] = df[grade_col].astype(str).str.strip().str.lstrip("0").str.replace("Grade ", "", regex=False)
        df = df[df[grade_col].isin({"3", "4", "5", "6", "7", "8"})]

    df["SchoolYear"] = year
    print(f"{len(df):,} rows")
    return df


def main(years: list[str]) -> None:
    frames = []

    for year in years:
        dataset_id = DATASETS[year]
        df = download_year(year, dataset_id)
        if df is not None:
            frames.append(df)
        time.sleep(0.3)  # be polite to the API

    if not frames:
        print("\nNo data downloaded. Check your internet connection and try again.")
        return

    combined = pd.concat(frames, ignore_index=True)

    # ── Rename columns to match what data_loader.py expects ─────────────────────
    rename = {
        "schoolname": "school_name",
        "districtname": "district_name",
        "districtcode": "district_code",
        "schoolcode": "school_code",
        "gradelevel": "grade",
        "testsubject": "subject",
        "studentgrouptype": "student_group_type",
        "studentgroup": "student_group",
        "schoolyear": "test_year",
        "count_of_students_expected": "count_tested",
    }
    combined.rename(columns={k: v for k, v in rename.items() if k in combined.columns}, inplace=True)

    # ── Coalesce proficiency columns into a single pct_meeting_standard ──────────
    # Different school years use different column names for % meeting standard.
    # Priority order: percentmetstandard (older years) then percent_consistent_grade_level_knowledge_and_above (newer)
    pct_cols_priority = [
        "percentmetstandard",
        "percent_consistent_grade_level_knowledge_and_above",
        "percent_consistent_grade",
    ]
    combined["pct_meeting_standard"] = np.nan
    for col in pct_cols_priority:
        if col in combined.columns:
            parsed = pd.to_numeric(
                combined[col].astype(str).str.replace("%", "").str.strip(),
                errors="coerce",
            )
            combined["pct_meeting_standard"] = combined["pct_meeting_standard"].fillna(parsed)

    # Normalise grade: strip leading zeros
    if "grade" in combined.columns:
        combined["grade"] = combined["grade"].astype(str).str.strip().str.lstrip("0")

    # Normalise school name apostrophe
    combined["school_name"] = combined["school_name"].replace(
        {"Neely O Brien Elementary School": "Neely O'Brien Elementary School"}
    )

    # Save one combined file + per-year files
    combined_path = OUTPUT_DIR / "kent_ela_all_years.csv"
    combined.to_csv(combined_path, index=False)
    print(f"\nSaved combined file: {combined_path}  ({len(combined):,} rows)")

    for year, grp in combined.groupby("test_year"):
        year_path = OUTPUT_DIR / f"kent_ela_{year.replace('-', '_')}.csv"
        grp.to_csv(year_path, index=False)
        print(f"  {year_path.name}  ({len(grp):,} rows)")

    # ── Quick summary ────────────────────────────────────────────────────────────
    school_col = next((c for c in ["school_name", "schoolname", "SchoolName"] if c in combined.columns), None)
    group_col = next((c for c in ["student_group", "studentgroup", "StudentGroup"] if c in combined.columns), None)

    print("\n=== Download Summary ===")
    print(f"Years downloaded: {sorted(combined['test_year'].unique())}")
    if school_col:
        feeder_keywords = ["east hill", "george t. daniel", "kent elementary", "meadow ridge",
                           "neely o", "scenic hill", "mill creek"]
        feeder_found = [s for s in combined[school_col].unique()
                        if any(kw in str(s).lower() for kw in feeder_keywords)]
        print(f"Feeder schools found: {sorted(feeder_found)}")
    if group_col:
        print(f"Student groups:   {sorted(combined[group_col].unique())}")
    print(f"\nTotal rows: {len(combined):,}")
    print(f"\nData saved to: {OUTPUT_DIR}/")
    print("You can now run the notebooks with real data.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download OSPI ELA data for Kent School District")
    parser.add_argument(
        "--year",
        default="all",
        choices=list(DATASETS.keys()) + ["all"],
        help="School year to download (default: all available years)",
    )
    args = parser.parse_args()

    years_to_fetch = list(DATASETS.keys()) if args.year == "all" else [args.year]
    print(f"Downloading OSPI ELA data for Kent School District")
    print(f"Years: {years_to_fetch}")
    print(f"Output: {OUTPUT_DIR}/\n")
    main(years_to_fetch)
