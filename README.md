# International Benchmarking Dashboard

An interactive web dashboard for benchmarking business structure and dynamics indicators across OECD and GCC countries.

---

## Overview

This dashboard fetches data from public statistical APIs and presents interactive charts and comparisons across countries. It is designed to run locally on your laptop and be shared with colleagues via a free cloud deployment.

**Primary country group:** OECD member countries (38)
**Secondary:** GCC countries (Saudi Arabia, UAE, Qatar, Kuwait, Bahrain, Oman) — where data is available

---

## Indicators, Sources & Coverage

---

### 1. Firm Composition by Size (% of total firms)
**User bands:** Micro (1–5), Small (6–50), Medium (51–100), Large (101+)

| Source | Countries | API Available | Band Match |
|--------|-----------|--------------|------------|
| OECD SDBS (Structural & Demographic Business Statistics) | ~35 OECD | Yes — stats.oecd.org SDMX-JSON | Partial |
| Eurostat SBS (Structural Business Statistics) | EU27 + EEA | Yes — Eurostat SDMX REST | Better match |

**Band mismatch detail (critical):**

| Your band | OECD SDBS standard | Eurostat SBS standard |
|-----------|-------------------|----------------------|
| Micro (1–5) | 1–9 (lumped) | 1–4 *(closest)* |
| Small (6–50) | 10–49 | 5–9 + 10–49 combined |
| Medium (51–100) | 50–249 *(no finer split)* | 50–249 *(no finer split)* |
| Large (101+) | 250+ | 250+ |

**No major international database isolates "51–100" separately from "50–249", or "101+" from "250+".** Some OECD countries (e.g. Germany, France, UK) file granular national data with bands like 50–99 / 100–249 / 250+ but this is not universally available. The dashboard will:
- Use "1–4" as the micro proxy (Eurostat) and note it excludes the 5th employee
- Combine "5–49" as small proxy
- Use "50–249" as medium proxy with a flag that it covers up to 249 employees
- Use "250+" as large proxy with a flag that it starts at 250, not 101
- Where countries report finer granularity, those will be highlighted

**GCC:** Not available in OECD SDBS or Eurostat. No equivalent standardized international database covers GCC firm size distribution.

**Sample:** Business register/census data covering all registered non-agricultural private enterprises (most countries exclude agriculture, public sector, financial sector may vary). Reference year varies by country (mostly 2019–2022).

---

### 2. Firm Contribution to Employment by Size (% of total employment)
**User bands:** Same as Indicator 1

| Source | Countries | API Available | Band Match |
|--------|-----------|--------------|------------|
| OECD SDBS | ~35 OECD | Yes — stats.oecd.org | Partial (same issues as #1) |
| Eurostat SBS | EU27 + EEA | Yes — Eurostat | Better |

Same band mismatch caveats as Indicator 1 apply. Employment figures are "persons employed" (not just employees), which includes working owners in some countries.

**GCC:** Not available in standardized international form.

**Sample:** Same business register as Indicator 1. Employment measured as headcount (not FTE) in most countries.

---

### 3. Firm Composition by Age (% of total firms)
**User bands:** Startup (≤1 yr), Young (2–5 yr), Maturing (6–10 yr), Mature (>10 yr)

| Source | Countries | API Available | Band Match |
|--------|-----------|--------------|------------|
| Eurostat Business Demography | EU27 + Norway, Serbia, others | Yes — Eurostat SDMX | Good for startup/young; partial for maturing/mature |
| OECD DynEmp / SDBS Business Demography | ~25 OECD | Partial (some data downloadable, not full API) | Similar |

**Age band match:**

| Your band | Eurostat / OECD available |
|-----------|--------------------------|
| Startup (≤1 yr) | Age 0 (birth year) — exact match |
| Young (2–5 yr) | Age 1, 2, 3, 4, 5 — combinable, good match |
| Maturing (6–10 yr) | Age 5+ is typically the last bucket — **no finer split into 6–10 vs 10+** |
| Mature (>10 yr) | Rolled into "5+" or "10+" depending on country/year |

The "maturing vs. mature" split (6–10 vs. >10 years) is not available as a standard international series. Some countries publish national surveys with this detail but it is not in harmonized cross-country datasets. The dashboard will use "5+" as a combined "established" category and flag this limitation.

**GCC:** Not available in Eurostat/OECD. World Bank Enterprise Surveys include a "years in operation" variable but it is not aggregated into share-of-firms by age class in the public WDI indicators.

**Sample:** Business demography data covers employer enterprises (those with at least one employee) in non-financial market economy sectors. Sole traders with no employees may be excluded depending on country.

---

### 4. Firms' Average Employment by Age
**User bands:** Same age groups as Indicator 3

| Source | Countries | API Available |
|--------|-----------|--------------|
| Eurostat Business Demography | EU27 + limited others | Yes — Eurostat SDMX |
| OECD DynEmp Express | ~20 OECD | Research dataset — partial API |

Same age band caveats as Indicator 3. "Average employment" = persons employed per enterprise within each age class.

**GCC:** Not available.

**Sample:** Employer enterprises in non-financial market business economy. Average is a simple mean (not weighted median), which can be skewed by large outliers in some countries.

---

### 5. Firm Distribution by Growth Status (Growing / Stable / Shrinking)

| Source | Countries | API Available | Concept Match |
|--------|-----------|--------------|---------------|
| Eurostat High-Growth Enterprise (HGE) Statistics | EU27 + EEA | Yes — Eurostat SDMX | Partial (only captures the high end) |
| World Bank Enterprise Surveys (WDI aggregates) | 70+ countries incl. some GCC | Yes — World Bank API | Approximate |

**Important concept mismatch:**
- Eurostat/OECD define "high-growth enterprises" as firms with ≥10 employees that grow >20% annually for 3 consecutive years. This captures only the top growth tier — not a simple growing/stable/shrinking split.
- World Bank Enterprise Surveys ask firms directly whether employment increased, stayed the same, or decreased over the past 3 years. This maps well to the user's concept but is survey-based (sample, not census) and coverage is uneven across countries and years.

The dashboard will use:
- World Bank Enterprise Surveys for growing/stable/shrinking classification (broadest country coverage, includes some GCC)
- Eurostat HGE statistics as a supplementary view on the "high-growth" segment specifically

**GCC coverage in World Bank Enterprise Surveys:** Bahrain (2020), Saudi Arabia (2013), UAE (2020), Oman (2019). Coverage varies by wave and not all questions are asked in every country.

**Sample (World Bank Enterprise Surveys):** Random sample of non-agricultural private formal sector firms. Sample sizes typically 150–1,800 firms per country. Not a census — results are estimates with sampling error. Survey years vary significantly by country (2013–2023 range).

---

### 6. Exporting vs. Non-Exporting Firms (% of total firms)

| Source | Countries | API Available |
|--------|-----------|--------------|
| OECD Trade by Enterprise Characteristics (TEC) | ~30 OECD | Yes — stats.oecd.org |
| Eurostat ITEC (International Trade by Enterprise Characteristics) | EU27 + EEA | Yes — Eurostat SDMX |
| World Bank Enterprise Surveys (WDI) | 70+ incl. some GCC | Yes — World Bank API |

WDI indicator: `IC.FRM.EXPT.ZS` — Firms that export directly (% of firms).
OECD TEC and Eurostat ITEC provide actual exporter counts vs. total enterprises (more reliable, census-based).

**GCC:** Available via World Bank Enterprise Surveys for Bahrain, Saudi Arabia, UAE, Oman.

**Sample note:**
- OECD TEC / Eurostat ITEC: Business register linked to customs/trade data (census-based). Covers goods exporters; services exporters may be partial.
- World Bank Enterprise Surveys: Sample survey (see Indicator 5 note). The "direct exporter" definition may vary.

---

### 7. Firm Distribution by Economic Activity (% of firms by sector)

| Source | Countries | API Available |
|--------|-----------|--------------|
| OECD SDBS by industry (ISIC Rev. 4) | ~35 OECD | Yes — stats.oecd.org |
| Eurostat SBS by NACE | EU27 + EEA | Yes — Eurostat SDMX |

ISIC and NACE are harmonized at the 2-digit level, so cross-country comparison is feasible. Sector breakdown typically covers: Manufacturing, Construction, Wholesale & Retail Trade, Transport, Accommodation & Food, Information & Communication, Professional Services, Administrative Services, and Others.

**GCC:** Not available in OECD/Eurostat. Some national statistics offices (e.g. Statistics Centre Abu Dhabi, GASTAT Saudi Arabia) publish business census data but these are not available via standardized API.

**Sample:** Same business register as Indicators 1 & 2. Agriculture and public sector typically excluded.

---

### 8. Firms Actively Recruiting and Facing Skills Shortages

This indicator has no single ideal standardized international source. Three complementary sources are used:

| Source | Countries | API Available | Concept |
|--------|-----------|--------------|---------|
| Eurostat Job Vacancy Rate (JVS) | EU27 + EEA + others | Yes — Eurostat SDMX | Unfilled posts as % of all posts — proxy for active recruiting + difficulty |
| World Bank Enterprise Surveys (WDI) | 70+ incl. some GCC | Yes — World Bank API | % of firms identifying inadequately educated workforce as a major constraint |
| Manpower Group Talent Shortage Survey | 45 countries incl. some GCC | No public API — report-based | % of employers unable to fill roles (self-reported) |

WDI indicators used:
- Firms identifying workforce skills as a major constraint (% of firms) — from Enterprise Surveys
- Firms offering formal training (% of firms) as a proxy for awareness of skills gap (`IC.FRM.TRNG.ZS`)

**Eurostat JVS:** Available quarterly/annually by sector (NACE). Covers EU + Norway, Iceland, Serbia, Montenegro, North Macedonia.

**Manpower Group:** Most comprehensive for this specific concept (50% of employers globally report difficulty filling roles as of 2023). Not API-accessible — data must be manually extracted from annual PDFs. Can be incorporated as a static dataset.

**GCC (Manpower Group):** UAE and Saudi Arabia are included in Manpower Group's annual survey.

**Sample notes:**
- Eurostat JVS: Employer survey, all sectors except agriculture and domestic employment.
- World Bank Enterprise Surveys: See Indicator 5 note.
- Manpower Group: Online/phone survey of ~40,000 employers globally. Self-reported, not business register.

---

## Cross-Indicator GCC Availability Summary

| Indicator | GCC Available | Source |
|-----------|--------------|--------|
| 1. Firm composition by size | No | — |
| 2. Employment share by size | No | — |
| 3. Firm composition by age | No | — |
| 4. Avg employment by age | No | — |
| 5. Growth status | Partial | World Bank Enterprise Surveys (BHR, SAU, UAE, OMN) |
| 6. Exporting vs. non-exporting | Partial | World Bank Enterprise Surveys |
| 7. Sector distribution | No | — |
| 8. Skills shortages | Partial | World Bank ES + Manpower Group (UAE, SAU) |

---

## APIs Used

| Database | Base URL | Format | Auth |
|----------|----------|--------|------|
| OECD SDBS / TEC | `https://stats.oecd.org/SDMX-JSON/data/` | SDMX-JSON | None |
| Eurostat SBS / Business Demography / JVS / ITEC | `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/` | SDMX-JSON | None |
| World Bank WDI / Enterprise Surveys | `https://api.worldbank.org/v2/` | JSON | None |
| Manpower Group | Report PDFs (no API) | Static CSV | None |

---

## Project Structure

```
benchmarking-dashboard/
├── app.py              # Main Streamlit application
├── config.py           # Country lists and indicator definitions
├── data_fetcher.py     # API fetching logic with caching
├── requirements.txt    # Python dependencies
└── README.md
```

---

## Setup & Installation

### Prerequisites

- Python 3.9 or later — check with `python3 --version`
- pip (comes with Python)

### Install

```bash
cd benchmarking-dashboard
pip install -r requirements.txt
```

### Run locally

```bash
streamlit run app.py
```

The app opens automatically at `http://localhost:8501` in your browser.

**First load:** ~60–90 seconds while data is fetched from multiple APIs. Subsequent interactions are instant (data cached for 24 hours locally).

---

## Sharing with Colleagues

### Option A — Streamlit Community Cloud (recommended, free)

1. Push this folder to a GitHub repository (public or private)
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub
3. Click **New app** → select your repo → `app.py`
4. Deploy — you get a shareable URL (e.g. `https://your-name-benchmarking.streamlit.app`)
5. Share that URL — colleagues need no installation

### Option B — Local network

```bash
streamlit run app.py --server.address 0.0.0.0
```

Share your machine's local IP at port 8501.

### Option C — CSV export

Download all underlying data as CSV from the Data tab inside the app.

---

## Usage Guide

| Tab | What it shows |
|-----|--------------|
| Overview | Summary heatmap of all indicators × all selected countries |
| Firm Structure | Size composition + employment share charts (Indicators 1 & 2) |
| Firm Dynamics | Age composition + avg employment by age (Indicators 3 & 4) |
| Growth & Trade | Growth status + exporting vs. non-exporting (Indicators 5 & 6) |
| Sector Distribution | Breakdown by economic activity (Indicator 7) |
| Skills & Labor | Recruiting difficulty + skills shortages (Indicator 8) |
| Country Profile | Full profile for a single country across all indicators |
| Data | Download raw data as CSV |

---

## Key Caveats & Limitations

1. **Size band mismatch:** No international database uses the exact bands (1–5 / 6–50 / 51–100 / 101+). The closest available are used (1–4 / 5–49 / 50–249 / 250+) with flags in the UI.
2. **Age band mismatch:** The "maturing (6–10 yr)" vs "mature (>10 yr)" split is not available in harmonized international data. A combined "established (5+ yr)" category is used.
3. **Survey vs. census data:** Indicators 5, 6 (WB), and 8 are based on sample surveys, not business censuses. Results carry sampling uncertainty and coverage gaps.
4. **GCC coverage:** Structural business statistics (indicators 1–4, 7) are not available for GCC in any standardized international database. GCC appears only where World Bank Enterprise Surveys or Manpower Group provide coverage.
5. **Reference year variability:** Different countries report data for different years. The dashboard always shows the most recent available year per country and labels it clearly.
6. **Sector coverage:** Most sources exclude agriculture, public administration, and domestic employment. Financial sector inclusion varies.
