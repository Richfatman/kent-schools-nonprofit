# Kent Schools Nonprofit — Literacy & Graduation Pipeline

---

## The Crisis

**A child who can't read by 3rd grade is 4 times less likely to graduate high school.**

At Kent Meridian High School in Kent, WA, 86% of students are minorities. 69% live in poverty. These are not abstract statistics — they are the exact two compounding risk factors identified by the Annie E. Casey Foundation as pushing dropout likelihood to **13x** that of a proficient, non-poor peer. The research is unambiguous: without literacy intervention now, a predictable portion of today's 3rd graders will not cross the graduation stage.

This project identifies, ranks, and funds the highest-impact literacy teachers in Kent Meridian's feeder schools — before those children become a dropout statistic.

---

## The Pipeline

```
East Hill Elementary       ─┐
George T. Daniel Elementary ─┤
Kent Elementary             ├─→ Mill Creek Middle School ──→ Kent Meridian High School
Meadow Ridge Elementary     ┤                                   (86% minority, 69% poor,
Neely O'Brien Elementary   ─┤                                    86% graduation rate)
Scenic Hill Elementary     ─┘
```

The reading skills a child builds — or fails to build — in these elementary schools directly determine their odds of walking across Kent Meridian's graduation stage. A 3rd grader who cannot read proficiently today is statistically likely to become a dropout statistic in 9 years.

---

## The Research

### 3rd Grade Reading: The Most Predictive Factor for Graduation

| Finding | Statistic | Source |
|---------|-----------|--------|
| Students who can't read by end of 3rd grade are more likely to drop out | **4x more likely** | Annie E. Casey Foundation, "Double Jeopardy," 2011 |
| When poverty compounds low reading, dropout risk multiplies | **13x more likely** vs. proficient, non-poor peer | Annie E. Casey Foundation, "Double Jeopardy," 2011 |
| Black 3rd graders reading at grade level nationally | **11.1%** | NAEP 2022 |
| Hispanic/Latino 3rd graders reading at grade level nationally | **15.9%** | NAEP 2022 |
| 4th graders below NAEP Basic reading proficiency nationally | **40%** | NAEP 2024 |
| Annual economic cost of low adult literacy in the US | **$2.2 trillion** | Barbara Bush Foundation, 2020 |
| Lifetime cost per dropout (lost tax revenue + social services) | **$272,000** | Alliance for Excellent Education |

### Why Kent Meridian Is Ground Zero

Kent Meridian's student body is **40% Hispanic and 15% Black** — precisely the two demographics with the lowest national 3rd-grade reading proficiency rates (15.9% and 11.1% respectively). Nearly 7 in 10 students live in poverty. The Annie E. Casey research is explicit: this combination of low literacy and poverty creates 13x dropout risk. These conditions exist simultaneously for the majority of Kent Meridian students, right now, in these six feeder schools.

### Sources

- Annie E. Casey Foundation — "Double Jeopardy: How Third-Grade Reading Skills and Poverty Influence High School Graduation" (2011): https://www.aecf.org/resources/double-jeopardy
- Barbara Bush Foundation — "A New Equation: Cognitive Science + Education Policy = A Literate America": https://www.barbarabush.org/new-economic-study/
- NAEP 2024 Reading Results — The Nation's Report Card: https://www.nationsreportcard.gov/highlights/ltt/2023/
- National Literacy Institute 2024-2025 Statistics: https://www.thenationalliteracyinstitute.com/2024-2025-literacy-statistics

---

## Our Approach

### Step 1: Surface the Gaps
We download OSPI Smarter Balanced Assessment (SBA) ELA data for Kent School District (#415), filtered to grades 3–8 at the six feeder elementary schools and Mill Creek Middle. We calculate literacy gaps by race/ethnicity vs. the district average — weighted by enrollment size to prioritize schools where the most children are falling behind.

### Step 2: Rank the Schools
Schools are ranked by the severity of literacy gaps for Hispanic/Latino and Black students, weighted by number of students affected. This produces a prioritized list for teacher outreach.

### Step 3: Match to Teachers
We search DonorsChoose.org for existing literacy projects at these schools. For schools with active projects, we link directly and generate QR code posters. For schools with no active projects, we generate an outreach list.

### Step 4: Fund the Teachers
QR code posters are generated for every teacher with an active DonorsChoose project. Each poster is designed to be printed and posted in:
- Community centers, libraries, coffee shops near each school
- Church bulletin boards in Kent-area congregations
- Local businesses near each feeder school

---

## How to Help

### Donate
Scan a QR code poster and fund a classroom literacy project directly. Every dollar goes to the teacher's classroom — DonorsChoose verifies and ships all materials.

### Print and Distribute
Download posters from the `posters/` directory and distribute them in your community. The more posters that go up, the more funding reaches these classrooms.

### Help Recruit Teachers
Know a teacher at one of the feeder schools? Point them to DonorsChoose and this project. Teachers with funded projects report significantly higher classroom material quality and student engagement.

---

## Setup & Running

```bash
pip install pandas numpy matplotlib seaborn plotly streamlit qrcode pillow reportlab requests jupyter

# Run the analysis pipeline in order:
jupyter notebook notebooks/01_ospi_literacy_gaps.ipynb
jupyter notebook notebooks/02_feeder_school_ranking.ipynb
jupyter notebook notebooks/03_donorschoose_matching.ipynb
jupyter notebook notebooks/04_teacher_targets.ipynb

# Launch the dashboard:
streamlit run app/streamlit_app.py

# Generate QR code posters:
python src/qr_generator.py
```

### Data Sources

| Source | URL | Notes |
|--------|-----|-------|
| OSPI Data Portal | https://ospi.k12.wa.us/data-reporting/data-portal | Free download |
| WA State Report Card | https://reportcard.ospi.k12.wa.us | Free, public |
| DonorsChoose Research Data | https://data.donorschoose.org | Email research-requests@donorschoose.org |
| DonorsChoose Kaggle | https://kaggle.com/datasets/arunasivapragasam/donors-choose | Free download (through 2018) |

---

## Project Structure

```
kent_schools_nonprofit/
├── data/
│   ├── ospi/              # OSPI SBA ELA assessment CSVs
│   └── donorschoose/      # DonorsChoose open dataset
├── notebooks/
│   ├── 01_ospi_literacy_gaps.ipynb       # Gap analysis by school/race
│   ├── 02_feeder_school_ranking.ipynb    # School priority ranking
│   ├── 03_donorschoose_matching.ipynb    # Match teachers to DC projects
│   └── 04_teacher_targets.ipynb         # Final target list + outreach CSV
├── src/
│   ├── data_loader.py      # OSPI + DonorsChoose data loading
│   ├── visualizations.py   # Chart generation utilities
│   └── qr_generator.py     # QR code + PDF poster generation
├── app/
│   └── streamlit_app.py    # Interactive donation dashboard
├── posters/                # Generated QR code poster PDFs
└── README.md
```

---

*"86% of Kent Meridian students are minorities. 69% live in poverty. The research is unambiguous: without literacy intervention now, a predictable portion will not cross the graduation stage. This is not a distant problem. The 3rd grader who cannot read today is statistically likely to become a dropout statistic in 9 years."*
