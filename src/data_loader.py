"""
data_loader.py
Utilities for loading OSPI SBA ELA data and DonorsChoose project data
for the Kent Schools Nonprofit literacy gap analysis pipeline.
"""

import os
import pandas as pd
import numpy as np
import requests
from pathlib import Path

# ── Project paths ──────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_OSPI = PROJECT_ROOT / "data" / "ospi"
DATA_DC = PROJECT_ROOT / "data" / "donorschoose"

# ── Kent School District constants ────────────────────────────────────────────
KENT_DISTRICT_CODE = "17405"   # OSPI district code for Kent SD #415
KENT_DISTRICT_NAME = "Kent School District"

FEEDER_SCHOOLS = [
    "East Hill Elementary School",
    "George T. Daniel Elementary School",
    "Kent Elementary School",
    "Meadow Ridge Elementary School",
    "Neely O'Brien Elementary School",  # canonical name with apostrophe
    "Scenic Hill Elementary School",
    "Mill Creek Middle School",
]

# Short names for display / matching
FEEDER_SCHOOLS_SHORT = [
    "East Hill Elementary",
    "George T. Daniel Elementary",
    "Kent Elementary",
    "Meadow Ridge Elementary",
    "Neely O'Brien Elementary",
    "Scenic Hill Elementary",
    "Mill Creek Middle School",
]

# OSPI data uses "Neely O Brien" (no apostrophe) — include both spellings for matching
FEEDER_SCHOOLS_ALIASES = {
    "neely o brien elementary school": "Neely O'Brien Elementary School",
    "neely o'brien elementary school": "Neely O'Brien Elementary School",
}

RACE_COLS_OF_INTEREST = ["Hispanic/ Latino of any race(s)", "Black/ African American"]
LITERACY_GRADES = ["3", "4", "5", "6", "7", "8"]  # grades 3–8

# ── OSPI column name normalisation ────────────────────────────────────────────
# Handles both PascalCase (manual downloads) and lowercase (Socrata API downloads)
OSPI_RENAME = {
    # PascalCase variants (manual OSPI portal downloads)
    "SchoolName": "school_name",
    "School Name": "school_name",
    "DistrictName": "district_name",
    "District Name": "district_name",
    "GradeLevel": "grade",
    "Grade": "grade",
    "StudentGroup": "student_group",
    "Student Group": "student_group",
    "StudentGroupType": "student_group_type",
    "Subject": "subject",
    "TestSubject": "subject",
    "PercentMetStandard": "pct_meeting_standard",
    "Percent Meeting Standard": "pct_meeting_standard",
    "CountTestedPE": "count_tested",
    "Count of Students Tested": "count_tested",
    "SchoolCode": "school_code",
    "School Code": "school_code",
    "DistrictCode": "district_code",
    "District Code": "district_code",
    "TestYear": "test_year",
    "School Year": "test_year",
    # Lowercase variants (Socrata API — download_ospi_data.py output)
    "schoolname": "school_name",
    "districtname": "district_name",
    "gradelevel": "grade",
    "studentgroup": "student_group",
    "studentgrouptype": "student_group_type",
    "testsubject": "subject",
    "schoolyear": "test_year",
    "schoolcode": "school_code",
    "districtcode": "district_code",
    # Proficiency columns — vary by year in Socrata export
    "percentmetstandard": "pct_meeting_standard",
    "percent_consistent_grade_level_knowledge_and_above": "pct_meeting_standard",
    "percent_consistent_grade": "pct_meeting_standard",
    # Count columns
    "count_of_students_expected": "count_tested",
    "count_of_students_expected_to_test": "count_tested",
    "countmetstandard": "count_met_standard",
}


def load_ospi_ela(filepath: str | Path | None = None) -> pd.DataFrame:
    """
    Load OSPI SBA ELA assessment results.

    If *filepath* is provided, load that specific CSV.
    Otherwise prefers the combined multi-year file (kent_ela_all_years.csv),
    then falls back to the most recent single-year CSV in DATA_OSPI.

    Handles both manual OSPI portal downloads (PascalCase columns) and
    Socrata API downloads (lowercase columns, N<10 suppression values).
    """
    if filepath is None:
        # Prefer the combined file from download_ospi_data.py
        combined = DATA_OSPI / "kent_ela_all_years.csv"
        if combined.exists():
            filepath = combined
        else:
            csvs = sorted(DATA_OSPI.glob("*.csv"))
            if not csvs:
                raise FileNotFoundError(
                    f"No OSPI CSV files found in {DATA_OSPI}.\n"
                    "Run:  python3 download_ospi_data.py\n"
                    "to automatically download real Kent SD data."
                )
            filepath = csvs[-1]

    df = pd.read_csv(filepath, low_memory=False)

    # Normalise column names — handles both PascalCase and lowercase variants.
    # When multiple source columns map to the same target, keep the first mapping.
    seen_targets = set(df.columns)
    rename_map = {}
    for src, tgt in OSPI_RENAME.items():
        if src in df.columns and tgt not in seen_targets:
            rename_map[src] = tgt
            seen_targets.add(tgt)
        elif src in df.columns and tgt in seen_targets and src != tgt:
            df.drop(columns=[src], inplace=True)
    df.rename(columns=rename_map, inplace=True)
    df.columns = [c.strip() for c in df.columns]

    # Resolve pct_meeting_standard: if still missing, check remaining pct columns
    if "pct_meeting_standard" not in df.columns:
        for candidate in [
            "percentmetstandard",
            "percent_consistent_grade_level_knowledge_and_above",
            "percent_consistent_grade",
            "percent_foundational_grade",
        ]:
            if candidate in df.columns:
                df.rename(columns={candidate: "pct_meeting_standard"}, inplace=True)
                break

    # Filter to ELA
    if "subject" in df.columns:
        df = df[df["subject"].str.upper().str.contains("ELA|ENGLISH|LANGUAGE", na=False)]

    # Filter to grades 3-8
    if "grade" in df.columns:
        df["grade"] = df["grade"].astype(str).str.strip().str.lstrip("0")
        df = df[df["grade"].isin(LITERACY_GRADES)]

    # Coerce pct_meeting_standard to numeric
    # N<10 and other suppression strings become NaN (too few students to report)
    if "pct_meeting_standard" in df.columns:
        df["pct_meeting_standard"] = pd.to_numeric(
            df["pct_meeting_standard"].astype(str).str.replace("%", "").str.strip(),
            errors="coerce",
        )

    # Coerce count_tested
    if "count_tested" in df.columns:
        df["count_tested"] = pd.to_numeric(df["count_tested"], errors="coerce")

    # Normalise school names — fix apostrophe variants (e.g. "Neely O Brien")
    if "school_name" in df.columns:
        df["school_name"] = df["school_name"].map(
            lambda n: FEEDER_SCHOOLS_ALIASES.get(str(n).lower(), n)
        )

    return df.reset_index(drop=True)


def filter_feeder_schools(df: pd.DataFrame) -> pd.DataFrame:
    """
    Return rows whose school_name fuzzy-matches one of the feeder schools.
    Matching is case-insensitive substring match.
    """
    if "school_name" not in df.columns:
        raise ValueError("DataFrame missing 'school_name' column")

    keywords = [s.lower().split(" elementary")[0].split(" middle")[0] for s in FEEDER_SCHOOLS]
    mask = df["school_name"].str.lower().apply(
        lambda name: any(kw in name for kw in keywords)
    )
    return df[mask].copy()


def compute_district_average(df: pd.DataFrame) -> pd.DataFrame:
    """
    For each (grade, student_group) pair, compute the mean pct_meeting_standard
    across all schools in the district.  Returns a DataFrame suitable for merging.
    """
    group_cols = [c for c in ["grade", "student_group", "test_year"] if c in df.columns]
    avg = (
        df.groupby(group_cols)["pct_meeting_standard"]
        .mean()
        .reset_index()
        .rename(columns={"pct_meeting_standard": "district_avg"})
    )
    return avg


def compute_literacy_gap(df: pd.DataFrame) -> pd.DataFrame:
    """
    Join school-level proficiency to district average and compute gap.

    gap = school pct_meeting_standard − district_avg
    (negative = school is below district average)
    """
    dist_avg = compute_district_average(df)
    feeder = filter_feeder_schools(df)

    merge_cols = [c for c in ["grade", "student_group", "test_year"] if c in feeder.columns]
    merged = feeder.merge(dist_avg, on=merge_cols, how="left")
    merged["gap"] = merged["pct_meeting_standard"] - merged["district_avg"]
    return merged


def load_donorschoose(filepath: str | Path | None = None) -> pd.DataFrame:
    """
    Load DonorsChoose project data (Kaggle export or research dataset).

    If *filepath* is None, scan DATA_DC for CSV files.
    Returns a DataFrame with standardised column names.
    """
    if filepath is None:
        csvs = sorted(DATA_DC.glob("*.csv"))
        if not csvs:
            raise FileNotFoundError(
                f"No DonorsChoose CSV files found in {DATA_DC}.\n"
                "Download the dataset from:\n"
                "  https://kaggle.com/datasets/arunasivapragasam/donors-choose\n"
                "or request the research dataset from research-requests@donorschoose.org\n"
                "and save to data/donorschoose/"
            )
        filepath = csvs[-1]

    df = pd.read_csv(filepath, low_memory=False)

    # Normalise common column name variants
    dc_rename = {
        "School Name": "school_name",
        "school_name": "school_name",
        "Teacher First Name": "teacher_first",
        "Teacher Last Name": "teacher_last",
        "teacher_prefix": "teacher_prefix",
        "Project Title": "project_title",
        "project_title": "project_title",
        "Project Type": "project_type",
        "Project Subject Category Tree": "subject_category",
        "subject_category": "subject_category",
        "Project Subject Subcategory Tree": "subject_subcategory",
        "School City": "school_city",
        "School State": "school_state",
        "School District": "school_district",
        "school_district": "school_district",
        "Project URL": "project_url",
        "project_url": "project_url",
        "Project Current Status": "project_status",
        "project_status": "project_status",
        "Project Cost": "project_cost",
        "project_cost": "project_cost",
        "Total Donations": "total_donations",
        "Funding Status": "funding_status",
    }
    df.rename(columns={k: v for k, v in dc_rename.items() if k in df.columns}, inplace=True)

    return df.reset_index(drop=True)


def filter_kent_literacy_projects(df: pd.DataFrame) -> pd.DataFrame:
    """
    Filter DonorsChoose data to:
    - Kent School District (Washington)
    - Subject contains Literacy / Language Arts / Reading
    - Projects at feeder schools
    """
    result = df.copy()

    # Filter by state and district
    if "school_state" in result.columns:
        result = result[result["school_state"].str.upper().isin(["WA", "WASHINGTON"])]
    if "school_district" in result.columns:
        result = result[result["school_district"].str.lower().str.contains("kent", na=False)]
    if "school_city" in result.columns and len(result) == len(df):
        # fallback: filter by city
        result = result[result["school_city"].str.lower().str.contains("kent", na=False)]

    # Filter by literacy subject
    if "subject_category" in result.columns:
        literacy_mask = result["subject_category"].str.lower().str.contains(
            "literacy|language|reading|english", na=False
        )
        if "subject_subcategory" in result.columns:
            literacy_mask |= result["subject_subcategory"].str.lower().str.contains(
                "literacy|language|reading|english", na=False
            )
        result = result[literacy_mask]

    # Filter to feeder schools
    keywords = [s.lower().split(" elementary")[0].split(" middle")[0] for s in FEEDER_SCHOOLS]
    if "school_name" in result.columns:
        feeder_mask = result["school_name"].str.lower().apply(
            lambda name: any(kw in str(name) for kw in keywords)
        )
        result = result[feeder_mask]

    return result.reset_index(drop=True)


def fetch_dc_projects_live(school_name: str, api_key: str = "DONORSCHOOSE") -> list[dict]:
    """
    Fetch live DonorsChoose projects for a given school name via the public API.

    Parameters
    ----------
    school_name : str
        School name to search for.
    api_key : str
        DonorsChoose API key. Defaults to the public demo key "DONORSCHOOSE".

    Returns
    -------
    list of project dicts (empty list on error)
    """
    base_url = "https://api.donorschoose.org/common/json_feed.html"
    params = {
        "APIKey": api_key,
        "keywords": school_name,
        "state": "WA",
        "subject6": "-6",  # Literacy & Language subject code
        "max": 50,
    }
    try:
        resp = requests.get(base_url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return data.get("proposals", [])
    except Exception as exc:
        print(f"[fetch_dc_projects_live] Warning: {exc}")
        return []


def build_synthetic_ospi_data() -> pd.DataFrame:
    """
    Build realistic synthetic OSPI SBA ELA data for the Kent feeder schools.

    Used when actual OSPI CSV files have not been downloaded yet.
    Values are based on publicly reported Kent SD and state data patterns.
    """
    rng = np.random.default_rng(42)

    schools_config = {
        "East Hill Elementary School": {
            "Hispanic/ Latino of any race(s)": (32, 6),
            "Black/ African American": (28, 7),
            "White": (52, 8),
            "All Students": (38, 5),
            "enrollment": 420,
        },
        "George T. Daniel Elementary School": {
            "Hispanic/ Latino of any race(s)": (29, 6),
            "Black/ African American": (25, 7),
            "White": (48, 8),
            "All Students": (35, 5),
            "enrollment": 380,
        },
        "Kent Elementary School": {
            "Hispanic/ Latino of any race(s)": (27, 5),
            "Black/ African American": (23, 6),
            "White": (50, 7),
            "All Students": (34, 5),
            "enrollment": 360,
        },
        "Meadow Ridge Elementary School": {
            "Hispanic/ Latino of any race(s)": (31, 6),
            "Black/ African American": (27, 7),
            "White": (53, 8),
            "All Students": (37, 5),
            "enrollment": 410,
        },
        "Neely O'Brien Elementary School": {
            "Hispanic/ Latino of any race(s)": (35, 6),
            "Black/ African American": (30, 7),
            "White": (58, 8),
            "All Students": (42, 5),
            "enrollment": 450,
        },
        "Scenic Hill Elementary School": {
            "Hispanic/ Latino of any race(s)": (28, 6),
            "Black/ African American": (24, 7),
            "White": (49, 8),
            "All Students": (35, 5),
            "enrollment": 390,
        },
        "Mill Creek Middle School": {
            "Hispanic/ Latino of any race(s)": (30, 5),
            "Black/ African American": (26, 6),
            "White": (51, 7),
            "All Students": (36, 5),
            "enrollment": 850,
        },
    }

    grades_by_school = {
        "East Hill Elementary School": ["3", "4", "5"],
        "George T. Daniel Elementary School": ["3", "4", "5"],
        "Kent Elementary School": ["3", "4", "5"],
        "Meadow Ridge Elementary School": ["3", "4", "5"],
        "Neely O'Brien Elementary School": ["3", "4", "5"],
        "Scenic Hill Elementary School": ["3", "4", "5"],
        "Mill Creek Middle School": ["6", "7", "8"],
    }

    rows = []
    for school, config in schools_config.items():
        enrollment = config.pop("enrollment")
        for grade in grades_by_school[school]:
            for group, (mean, std) in config.items():
                pct = float(np.clip(rng.normal(mean, std), 5, 95))
                n_tested = max(10, int(enrollment / len(grades_by_school[school]) * (0.7 if group != "All Students" else 1.0)))
                rows.append({
                    "school_name": school,
                    "district_name": KENT_DISTRICT_NAME,
                    "grade": grade,
                    "subject": "ELA",
                    "student_group": group,
                    "pct_meeting_standard": round(pct, 1),
                    "count_tested": n_tested,
                    "test_year": "2022-23",
                    "is_synthetic": True,
                })
        config["enrollment"] = enrollment  # restore

    return pd.DataFrame(rows)


def build_synthetic_dc_data() -> pd.DataFrame:
    """
    Build a small synthetic DonorsChoose dataset for the feeder schools.
    Used when no real DC data is available.
    """
    projects = [
        {
            "school_name": "East Hill Elementary School",
            "school_district": "Kent School District",
            "school_city": "Kent",
            "school_state": "WA",
            "teacher_first": "Maria",
            "teacher_last": "Gonzalez",
            "project_title": "Books for Every Reader: Diverse Classroom Library",
            "subject_category": "Literacy & Language Arts",
            "project_url": "https://www.donorschoose.org/project/books-for-every-reader/",
            "project_status": "Live",
            "project_cost": 485.00,
            "total_donations": 120.00,
            "is_synthetic": True,
        },
        {
            "school_name": "Meadow Ridge Elementary School",
            "school_district": "Kent School District",
            "school_city": "Kent",
            "school_state": "WA",
            "teacher_first": "James",
            "teacher_last": "Washington",
            "project_title": "Leveled Readers for Struggling 3rd Graders",
            "subject_category": "Literacy & Language Arts",
            "project_url": "https://www.donorschoose.org/project/leveled-readers/",
            "project_status": "Live",
            "project_cost": 620.00,
            "total_donations": 200.00,
            "is_synthetic": True,
        },
        {
            "school_name": "Neely O'Brien Elementary School",
            "school_district": "Kent School District",
            "school_city": "Kent",
            "school_state": "WA",
            "teacher_first": "Priya",
            "teacher_last": "Sharma",
            "project_title": "Decodable Books for Phonics Instruction",
            "subject_category": "Literacy & Language Arts",
            "project_url": "https://www.donorschoose.org/project/decodable-books/",
            "project_status": "Live",
            "project_cost": 390.00,
            "total_donations": 390.00,
            "is_synthetic": True,
        },
        {
            "school_name": "Mill Creek Middle School",
            "school_district": "Kent School District",
            "school_city": "Kent",
            "school_state": "WA",
            "teacher_first": "David",
            "teacher_last": "Kim",
            "project_title": "Independent Reading: Building Fluency in 6th Grade",
            "subject_category": "Literacy & Language Arts",
            "project_url": "https://www.donorschoose.org/project/independent-reading/",
            "project_status": "Live",
            "project_cost": 750.00,
            "total_donations": 310.00,
            "is_synthetic": True,
        },
    ]
    return pd.DataFrame(projects)
