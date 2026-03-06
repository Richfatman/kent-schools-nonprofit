"""
streamlit_app.py
Kent Schools Nonprofit — Literacy & Graduation Dashboard

Run:
    streamlit run app/streamlit_app.py
"""

import io
import sys
from pathlib import Path

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Allow imports from project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import (
    load_ospi_ela,
    load_donorschoose,
    filter_kent_literacy_projects,
    compute_literacy_gap,
    filter_feeder_schools,
    build_synthetic_ospi_data,
    build_synthetic_dc_data,
    FEEDER_SCHOOLS,
)

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Kent Schools — Literacy Crisis Dashboard",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Hero */
.hero-banner {
    background: linear-gradient(135deg, #1F497D 0%, #2E6DB4 60%, #3A87CC 100%);
    border-radius: 12px;
    padding: 2.5rem 2rem 2rem 2rem;
    margin-bottom: 1.5rem;
    color: white;
}
.hero-headline {
    font-size: 2.6rem;
    font-weight: 900;
    line-height: 1.15;
    margin: 0 0 0.8rem 0;
    letter-spacing: -0.5px;
}
.hero-sub {
    font-size: 1.15rem;
    opacity: 0.9;
    line-height: 1.5;
    max-width: 780px;
}
.hero-stat {
    display: inline-block;
    background: rgba(255,255,255,0.15);
    border-radius: 8px;
    padding: 0.6rem 1.2rem;
    margin: 0.4rem 0.3rem 0 0;
    font-size: 1.05rem;
    font-weight: 700;
    border: 1px solid rgba(255,255,255,0.3);
}
/* Stat cards */
.stat-card {
    background: #1F497D;
    color: white;
    border-radius: 10px;
    padding: 1.2rem 1rem;
    text-align: center;
    height: 100%;
}
.stat-number {
    font-size: 2.8rem;
    font-weight: 900;
    line-height: 1;
    color: #F5A623;
}
.stat-label {
    font-size: 0.9rem;
    margin-top: 0.4rem;
    opacity: 0.9;
    line-height: 1.3;
}
/* Section header */
.section-header {
    font-size: 1.6rem;
    font-weight: 800;
    color: #1F497D;
    border-left: 5px solid #E07B39;
    padding-left: 0.8rem;
    margin: 1.5rem 0 1rem 0;
}
/* Teacher card */
.teacher-card {
    border: 2px solid #1F497D;
    border-radius: 10px;
    padding: 1rem;
    margin-bottom: 0.8rem;
    background: #f8f9ff;
}
/* Citation box */
.citation-box {
    background: #FFF8F0;
    border-left: 4px solid #E07B39;
    padding: 0.8rem 1rem;
    border-radius: 0 6px 6px 0;
    font-size: 0.92rem;
    color: #555;
    margin: 0.5rem 0;
}
</style>
""", unsafe_allow_html=True)


# ── Data loading (cached) ──────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def get_ospi_data():
    try:
        df = load_ospi_ela()
        is_synthetic = False
    except FileNotFoundError:
        df = build_synthetic_ospi_data()
        is_synthetic = True
    return df, is_synthetic


@st.cache_data(show_spinner=False)
def get_dc_data():
    try:
        df = load_donorschoose()
        df = filter_kent_literacy_projects(df)
        is_synthetic = False
    except FileNotFoundError:
        df = build_synthetic_dc_data()
        is_synthetic = True
    return df, is_synthetic


ospi_df, ospi_is_synthetic = get_ospi_data()
dc_df, dc_is_synthetic = get_dc_data()

# ══════════════════════════════════════════════════════════════════════════════
# HERO BANNER
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="hero-banner">
  <div class="hero-headline">A child who can't read by 3rd grade<br>is 4× less likely to graduate.</div>
  <div class="hero-sub">
    At Kent Meridian High School, 86% of students are minorities and 69% live in poverty —
    the exact two compounding risk factors that push dropout likelihood to <strong>13×</strong>
    that of a proficient, non-poor peer (Annie E. Casey Foundation, 2011).
    <br><br>
    This dashboard surfaces the literacy crisis in Kent Meridian's feeder schools
    and connects donors directly to the teachers fighting it.
  </div>
  <div style="margin-top:1.2rem;">
    <span class="hero-stat">86% minority at Kent Meridian</span>
    <span class="hero-stat">69% economically disadvantaged</span>
    <span class="hero-stat">4× dropout risk for non-readers</span>
    <span class="hero-stat">13× risk when poverty compounds</span>
  </div>
</div>
""", unsafe_allow_html=True)

if ospi_is_synthetic:
    st.info("**Demo mode:** Displaying synthetic data representative of Kent SD patterns. Download real OSPI SBA ELA data from [ospi.k12.wa.us](https://ospi.k12.wa.us/data-reporting/data-portal) and place in `data/ospi/` to replace.", icon="ℹ️")

# ══════════════════════════════════════════════════════════════════════════════
# TOP-LINE STAT CARDS
# ══════════════════════════════════════════════════════════════════════════════
col1, col2, col3, col4 = st.columns(4)
stats = [
    ("4×", "More likely to drop out if not reading proficiently by 3rd grade"),
    ("13×", "Dropout risk when low literacy AND poverty compound"),
    ("11.1%", "Black 3rd graders reading at grade level nationally (NAEP 2022)"),
    ("15.9%", "Hispanic 3rd graders reading at grade level nationally (NAEP 2022)"),
]
for col, (num, label) in zip([col1, col2, col3, col4], stats):
    with col:
        st.markdown(f"""
        <div class="stat-card">
          <div class="stat-number">{num}</div>
          <div class="stat-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# THE EVIDENCE
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">The Evidence</div>', unsafe_allow_html=True)

with st.expander("Research citations & key statistics", expanded=True):
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**3rd Grade Reading → Graduation**")
        st.markdown("""
        <div class="citation-box">
        Students who cannot read proficiently by the end of 3rd grade are <strong>4× more likely to drop out</strong>
        before graduating high school. When poverty compounds low reading proficiency, that student is
        <strong>13× more likely</strong> to not graduate on time compared to a proficient, non-poor peer.
        <br><em>— Annie E. Casey Foundation, "Double Jeopardy," 2011</em>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("**Minority Literacy Gap**")
        st.markdown("""
        <div class="citation-box">
        Only <strong>11.1% of Black 3rd graders</strong> and <strong>15.9% of Hispanic/Latino 3rd graders</strong>
        read at grade level nationally (NAEP 2022). These are the two largest demographic groups at
        Kent Meridian (15% Black, 40% Hispanic/Latino).
        <br><em>— NAEP 2022 / National Literacy Institute</em>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("**The Economic Consequence**")
        st.markdown("""
        <div class="citation-box">
        The U.S. loses an estimated <strong>$2.2 trillion annually</strong> due to low adult literacy.
        The average high school dropout costs the economy <strong>$272,000</strong> over their lifetime
        in lost tax revenue and increased social services.
        High school graduates who are poor readers are <strong>6× more likely</strong> to drop out of college.
        <br><em>— Barbara Bush Foundation, 2020 / Alliance for Excellent Education</em>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("**National Reading Crisis**")
        st.markdown("""
        <div class="citation-box">
        <strong>40% of 4th graders</strong> score below NAEP Basic proficiency in reading nationally (2024).
        Kent District feeder schools serving high-poverty populations likely exceed this rate.
        <br><em>— NAEP 2024, The Nation's Report Card</em>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("**Sources:**")
    st.markdown("""
    - Annie E. Casey Foundation — "Double Jeopardy" (2011): https://www.aecf.org/resources/double-jeopardy
    - Barbara Bush Foundation — Economic cost of illiteracy: https://www.barbarabush.org/new-economic-study/
    - NAEP 2024 Reading Results: https://www.nationsreportcard.gov/highlights/ltt/2023/
    - National Literacy Institute 2024-2025: https://www.thenationalliteracyinstitute.com/2024-2025-literacy-statistics
    """)

# ══════════════════════════════════════════════════════════════════════════════
# LITERACY GAP ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">Literacy Gap Analysis</div>', unsafe_allow_html=True)

feeder_df = filter_feeder_schools(ospi_df)
gap_df = compute_literacy_gap(ospi_df)
feeder_gap = filter_feeder_schools(gap_df)

tab1, tab2, tab3 = st.tabs(["ELA Proficiency by School & Race", "Gap vs District Average", "Grade-Level Heatmap"])

with tab1:
    groups_to_show = st.multiselect(
        "Student groups",
        options=feeder_df["student_group"].unique().tolist(),
        default=["Hispanic/ Latino of any race(s)", "Black/ African American", "All Students"],
        key="groups_tab1",
    )
    grade_filter = st.selectbox(
        "Filter by grade (or All)",
        options=["All"] + sorted(feeder_df["grade"].unique().tolist()),
        key="grade_tab1",
    )

    plot_df = feeder_df[feeder_df["student_group"].isin(groups_to_show)].copy()
    if grade_filter != "All":
        plot_df = plot_df[plot_df["grade"] == grade_filter]

    agg = plot_df.groupby(["school_name", "student_group"])["pct_meeting_standard"].mean().reset_index()

    color_map = {
        "Hispanic/ Latino of any race(s)": "#E07B39",
        "Black/ African American": "#4472C4",
        "White": "#70AD47",
        "All Students": "#7F7F7F",
        "Two or More Races": "#9B59B6",
        "Asian": "#1ABC9C",
    }

    fig = px.bar(
        agg,
        x="school_name",
        y="pct_meeting_standard",
        color="student_group",
        barmode="group",
        color_discrete_map=color_map,
        labels={"pct_meeting_standard": "% Meeting ELA Standard", "school_name": "", "student_group": "Student Group"},
        title="ELA Proficiency by School & Student Group",
    )
    fig.add_hline(y=50, line_dash="dash", line_color="red", annotation_text="50% benchmark", annotation_position="top right")
    fig.update_layout(xaxis_tickangle=-30, height=450, legend_title_text="Student Group")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    group_gap = st.selectbox(
        "Student group",
        options=["Hispanic/ Latino of any race(s)", "Black/ African American", "All Students"],
        key="group_tab2",
    )
    gap_subset = feeder_gap[feeder_gap["student_group"] == group_gap].copy()
    agg_gap = gap_subset.groupby("school_name")[["gap", "pct_meeting_standard", "district_avg"]].mean().reset_index()
    agg_gap = agg_gap.sort_values("gap")

    fig2 = go.Figure()
    fig2.add_bar(
        x=agg_gap["school_name"],
        y=agg_gap["gap"],
        marker_color=["#d73027" if g < 0 else "#1a9850" for g in agg_gap["gap"]],
        text=[f"{g:+.1f}pp" for g in agg_gap["gap"]],
        textposition="outside",
        name="Gap",
    )
    fig2.add_hline(y=0, line_color="black", line_width=1.5)
    fig2.update_layout(
        title=f"ELA Gap vs District Average — {group_gap}",
        xaxis_tickangle=-30,
        yaxis_title="Percentage Points vs District Avg",
        height=430,
        showlegend=False,
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.caption("Negative values (red) = school is below district average. These schools need the most attention.")

with tab3:
    group_heat = st.selectbox(
        "Student group",
        options=["Hispanic/ Latino of any race(s)", "Black/ African American", "All Students"],
        key="group_tab3",
    )
    heat_df = feeder_gap[feeder_gap["student_group"] == group_heat].copy()

    school_short = {
        "East Hill Elementary School": "East Hill",
        "George T. Daniel Elementary School": "G.T. Daniel",
        "Kent Elementary School": "Kent Elem",
        "Meadow Ridge Elementary School": "Meadow Ridge",
        "Neely O'Brien Elementary School": "Neely O'Brien",
        "Scenic Hill Elementary School": "Scenic Hill",
        "Mill Creek Middle School": "Mill Creek MS",
    }
    heat_df["school_short"] = heat_df["school_name"].map(school_short).fillna(heat_df["school_name"])

    pivot = heat_df.pivot_table(index="school_short", columns="grade", values="gap", aggfunc="mean")
    grade_order = [c for c in ["3", "4", "5", "6", "7", "8"] if c in pivot.columns]
    pivot = pivot[grade_order]

    fig3 = px.imshow(
        pivot,
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
        text_auto=".1f",
        aspect="auto",
        labels={"color": "Gap (pp)", "x": "Grade", "y": "School"},
        title=f"ELA Gap Heatmap — {group_heat} (negative = below district avg)",
    )
    fig3.update_layout(height=400)
    st.plotly_chart(fig3, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TEACHER PROJECTS
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">Teacher Projects on DonorsChoose</div>', unsafe_allow_html=True)

if dc_is_synthetic:
    st.info("**Demo mode:** Displaying example teacher projects. Real data can be added from the DonorsChoose research dataset or Kaggle export.", icon="ℹ️")

if dc_df.empty:
    st.warning("No DonorsChoose projects found for Kent feeder schools. Check data/donorschoose/ for data files.")
else:
    for _, row in dc_df.iterrows():
        teacher_name = f"{row.get('teacher_first', '')} {row.get('teacher_last', '')}".strip()
        school = row.get("school_name", "Unknown School")
        title = row.get("project_title", "Literacy Project")
        url = row.get("project_url", "https://www.donorschoose.org")
        cost = row.get("project_cost", 0) or 0
        donated = row.get("total_donations", 0) or 0
        pct_funded = min(100, (donated / cost * 100) if cost > 0 else 0)

        with st.container():
            c1, c2, c3 = st.columns([3, 2, 1])
            with c1:
                st.markdown(f"**{teacher_name}** — {school}")
                st.markdown(f"_{title}_")
                if url:
                    st.markdown(f"[View on DonorsChoose ↗]({url})")
            with c2:
                st.progress(int(pct_funded))
                st.caption(f"${donated:,.0f} of ${cost:,.0f} ({pct_funded:.0f}% funded)")
            with c3:
                remaining = max(0, cost - donated)
                if remaining > 0:
                    st.markdown(f"**${remaining:,.0f}** needed")
                else:
                    st.success("Fully funded!")

        st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SCHOOL PIPELINE
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">The Feeder School Pipeline</div>', unsafe_allow_html=True)

pipeline_df = pd.DataFrame({
    "School": [
        "East Hill Elementary", "George T. Daniel Elementary", "Kent Elementary",
        "Meadow Ridge Elementary", "Neely O'Brien Elementary", "Scenic Hill Elementary",
        "Mill Creek Middle School", "Kent Meridian High School",
    ],
    "Level": ["Elementary"] * 6 + ["Middle", "High"],
    "Grades": ["K-5"] * 6 + ["6-8", "9-12"],
})

st.markdown("""
The literacy skills built (or not built) in these schools determine who walks across Kent Meridian's
graduation stage. Each school feeds the next in a sequential pipeline — which means a 3rd-grade reading
deficit at East Hill Elementary becomes a 9th-grade reading deficit at Kent Meridian.
""")

cols = st.columns(8)
colors_by_level = {"Elementary": "#1F497D", "Middle": "#E07B39", "High": "#2ECC71"}
for col, (_, row) in zip(cols, pipeline_df.iterrows()):
    with col:
        bg = colors_by_level[row["Level"]]
        st.markdown(f"""
        <div style="background:{bg};color:white;border-radius:8px;padding:0.6rem 0.4rem;text-align:center;font-size:0.78rem;font-weight:700;min-height:70px;display:flex;align-items:center;justify-content:center;">
        {row['School']}<br><span style="font-weight:400;opacity:0.85">{row['Grades']}</span>
        </div>
        """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# YOUR IMPACT
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">Your Impact</div>', unsafe_allow_html=True)

ia_col1, ia_col2, ia_col3 = st.columns(3)
impact_items = [
    ("$25", "Funds a set of decodable phonics books for one struggling reader"),
    ("$50", "Funds a classroom book set that can raise a child's reading level one full grade"),
    ("$150", "Provides a complete leveled reading library for an entire classroom of 25 students"),
]
for col, (amount, desc) in zip([ia_col1, ia_col2, ia_col3], impact_items):
    with col:
        st.markdown(f"""
        <div style="border:2px solid #E07B39;border-radius:10px;padding:1rem;text-align:center;background:#FFF8F0;">
          <div style="font-size:2rem;font-weight:900;color:#E07B39;">{amount}</div>
          <div style="font-size:0.9rem;color:#444;margin-top:0.5rem;">{desc}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("")
st.markdown("""
> *"Reading at grade level by 3rd grade makes a child 4× more likely to graduate.
> In Kent Meridian's feeder schools, where 86% of students are minorities and 69% live in poverty,
> that one intervention — early literacy — is the highest-leverage investment an outsider can make."*
""")

# ── Footer ──────────────────────────────────────────────────────────────────
st.divider()
st.markdown("""
<div style="text-align:center;color:#888;font-size:0.85rem;">
Kent Schools Nonprofit Literacy Pipeline &nbsp;|&nbsp; Data: OSPI, DonorsChoose &nbsp;|&nbsp;
Research: Annie E. Casey Foundation, Barbara Bush Foundation, NAEP
</div>
""", unsafe_allow_html=True)
