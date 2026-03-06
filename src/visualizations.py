"""
visualizations.py
Chart generation utilities for the Kent Schools literacy gap analysis.
"""

import matplotlib
matplotlib.use("Agg")  # non-interactive backend safe for notebooks and scripts

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
import numpy as np
import pandas as pd
from pathlib import Path

# ── Style ──────────────────────────────────────────────────────────────────────
PALETTE = {
    "Hispanic/ Latino of any race(s)": "#E07B39",   # warm orange
    "Black/ African American": "#4472C4",            # strong blue
    "White": "#70AD47",                              # green
    "All Students": "#7F7F7F",                       # grey
}
SCHOOL_SHORT_NAMES = {
    "East Hill Elementary School": "East Hill",
    "George T. Daniel Elementary School": "G.T. Daniel",
    "Kent Elementary School": "Kent Elem",
    "Meadow Ridge Elementary School": "Meadow Ridge",
    "Neely O'Brien Elementary School": "Neely O'Brien",
    "Scenic Hill Elementary School": "Scenic Hill",
    "Mill Creek Middle School": "Mill Creek MS",
}

sns.set_theme(style="whitegrid", palette="muted", font_scale=1.1)


def _short(school_name: str) -> str:
    return SCHOOL_SHORT_NAMES.get(school_name, school_name)


def plot_ela_by_school_and_race(
    df: pd.DataFrame,
    grade: str | None = None,
    save_path: str | Path | None = None,
) -> plt.Figure:
    """
    Grouped bar chart: ELA % meeting standard by school, coloured by student group.
    If *grade* is None, averages across all grades in df.
    """
    groups = ["Hispanic/ Latino of any race(s)", "Black/ African American", "All Students"]
    plot_df = df[df["student_group"].isin(groups)].copy()

    if grade:
        plot_df = plot_df[plot_df["grade"] == str(grade)]

    agg = (
        plot_df.groupby(["school_name", "student_group"])["pct_meeting_standard"]
        .mean()
        .reset_index()
    )
    agg["school_short"] = agg["school_name"].map(_short)

    schools = agg["school_short"].unique()
    x = np.arange(len(schools))
    width = 0.25
    offsets = [-width, 0, width]

    fig, ax = plt.subplots(figsize=(14, 6))
    for i, group in enumerate(groups):
        subset = agg[agg["student_group"] == group].set_index("school_short")
        vals = [subset.loc[s, "pct_meeting_standard"] if s in subset.index else np.nan for s in schools]
        ax.bar(x + offsets[i], vals, width, label=group, color=PALETTE.get(group, "#888"))

    ax.set_xticks(x)
    ax.set_xticklabels(schools, rotation=30, ha="right")
    ax.set_ylabel("% Meeting ELA Standard")
    title_suffix = f" — Grade {grade}" if grade else " — All Grades (avg)"
    ax.set_title(f"ELA Proficiency by School & Race/Ethnicity{title_suffix}", fontweight="bold")
    ax.legend(title="Student Group", bbox_to_anchor=(1.01, 1), loc="upper left")
    ax.axhline(50, color="red", linestyle="--", alpha=0.4, label="50% threshold")
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))

    plt.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
    return fig


def plot_literacy_gap_heatmap(
    df: pd.DataFrame,
    student_group: str = "Hispanic/ Latino of any race(s)",
    save_path: str | Path | None = None,
) -> plt.Figure:
    """
    Heatmap of literacy gap (school pct − district avg) by school × grade.
    Blue = above average, Red = below average.
    """
    subset = df[df["student_group"] == student_group].copy()
    subset["school_short"] = subset["school_name"].map(_short)

    pivot = subset.pivot_table(
        index="school_short", columns="grade", values="gap", aggfunc="mean"
    )
    # Sort grades
    grade_order = [c for c in ["3", "4", "5", "6", "7", "8"] if c in pivot.columns]
    pivot = pivot[grade_order]

    fig, ax = plt.subplots(figsize=(10, 6))
    vmax = max(abs(pivot.values[~np.isnan(pivot.values)]).max(), 1)
    sns.heatmap(
        pivot,
        ax=ax,
        cmap="RdYlGn",
        center=0,
        vmin=-vmax,
        vmax=vmax,
        annot=True,
        fmt=".1f",
        linewidths=0.5,
        cbar_kws={"label": "Gap vs District Avg (pp)"},
    )
    short_label = "Hispanic/Latino" if "Hispanic" in student_group else student_group
    ax.set_title(
        f"ELA Gap vs District Average — {short_label} Students\n"
        "(negative = below district average)",
        fontweight="bold",
    )
    ax.set_xlabel("Grade")
    ax.set_ylabel("")
    plt.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
    return fig


def plot_school_priority_ranking(
    ranked_df: pd.DataFrame,
    save_path: str | Path | None = None,
) -> plt.Figure:
    """
    Horizontal bar chart showing school priority score (higher = more urgent).
    ranked_df must have columns: school_name, priority_score, students_affected.
    """
    df = ranked_df.sort_values("priority_score", ascending=True).copy()
    df["school_short"] = df["school_name"].map(_short)

    fig, ax = plt.subplots(figsize=(10, 6))
    colors = ["#d73027" if s >= df["priority_score"].median() else "#fc8d59"
              for s in df["priority_score"]]
    bars = ax.barh(df["school_short"], df["priority_score"], color=colors)

    # Annotate with students affected
    for bar, n in zip(bars, df["students_affected"]):
        ax.text(
            bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
            f"{n:,} students",
            va="center", ha="left", fontsize=9, color="#555"
        )

    ax.set_xlabel("Priority Score (gap severity × students affected)")
    ax.set_title("Feeder School Priority Ranking\n(Higher = More Urgent Literacy Intervention Needed)", fontweight="bold")
    ax.set_xlim(0, df["priority_score"].max() * 1.3)
    plt.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
    return fig


def plot_funding_progress(
    dc_df: pd.DataFrame,
    save_path: str | Path | None = None,
) -> plt.Figure:
    """
    Horizontal stacked bar chart showing funding progress per teacher/project.
    dc_df must have: project_title, total_donations, project_cost, school_name.
    """
    df = dc_df.dropna(subset=["project_cost", "total_donations"]).copy()
    df = df[df["project_cost"] > 0]
    df["funded_pct"] = (df["total_donations"] / df["project_cost"]).clip(0, 1)
    df["remaining"] = df["project_cost"] - df["total_donations"].clip(0, df["project_cost"])
    df = df.sort_values("funded_pct", ascending=True)

    labels = [
        f"{row.get('teacher_first', '')} {row.get('teacher_last', '')} — {_short(row['school_name'])}"
        for _, row in df.iterrows()
    ]

    fig, ax = plt.subplots(figsize=(12, max(4, len(df) * 0.7)))
    y = np.arange(len(df))
    ax.barh(y, df["total_donations"], color="#2ecc71", label="Funded")
    ax.barh(y, df["remaining"], left=df["total_donations"].clip(0, df["project_cost"]), color="#e74c3c", label="Remaining")

    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Dollars ($)")
    ax.set_title("DonorsChoose Project Funding Progress — Kent Feeder Schools", fontweight="bold")
    ax.legend()
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    plt.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
    return fig
