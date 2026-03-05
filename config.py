"""
Configuration: country lists, size/age band mappings, indicator metadata.
"""

# ---------------------------------------------------------------------------
# Country groups
# ---------------------------------------------------------------------------

EU_OECD = {
    "AT": "Austria", "BE": "Belgium", "CZ": "Czechia", "DK": "Denmark",
    "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany",
    "GR": "Greece", "HU": "Hungary", "IE": "Ireland", "IT": "Italy",
    "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg", "NL": "Netherlands",
    "PL": "Poland", "PT": "Portugal", "SK": "Slovakia", "SI": "Slovenia",
    "ES": "Spain", "SE": "Sweden",
}

EEA_NON_EU = {
    "IS": "Iceland", "NO": "Norway", "CH": "Switzerland",
}

# Non-EU OECD: Eurostat has no coverage; OECD API 404'd — shown as "no data"
NON_EU_OECD = {
    "AUS": "Australia", "CAN": "Canada", "CHL": "Chile", "COL": "Colombia",
    "CRI": "Costa Rica", "ISR": "Israel", "JPN": "Japan", "KOR": "Korea",
    "MEX": "Mexico", "NZL": "New Zealand", "TUR": "Turkey", "USA": "United States",
}

GCC = {
    "SAU": "Saudi Arabia", "ARE": "UAE", "QAT": "Qatar",
    "KWT": "Kuwait", "BHR": "Bahrain", "OMN": "Oman",
}

# Countries actually available in Eurostat APIs
EUROSTAT_COUNTRIES = {**EU_OECD, **EEA_NON_EU}

ALL_COUNTRY_GROUPS = {
    "EU OECD (22)": EU_OECD,
    "EEA non-EU (3)": EEA_NON_EU,
    "Non-EU OECD (no data)": NON_EU_OECD,
    "GCC (no data)": GCC,
}

DEFAULT_COUNTRIES = ["DE", "FR", "GB", "IT", "ES", "NL"]  # EU/EEA only (USA/JPN/KOR not in Eurostat)

# ---------------------------------------------------------------------------
# Size class mappings  (sbs_sc_sca_r2 available codes)
# ---------------------------------------------------------------------------

# Raw Eurostat codes → display label
SIZE_CLASS_MAP = {
    "0-9":   "Micro (0–9)",
    "10-19": "Small (10–19)",
    "20-49": "Small (20–49)",
    "50-249": "Medium (50–249)",
    "GE250": "Large (250+)",
}

# Aggregated bands for display (combine 10-19 + 20-49 into "Small")
SIZE_BANDS = {
    "Micro (0–9)":    ["0-9"],
    "Small (10–49)":  ["10-19", "20-49"],
    "Medium (50–249)": ["50-249"],
    "Large (250+)":   ["GE250"],
}

SIZE_BAND_COLORS = {
    "Micro (0–9)":    "#4e79a7",
    "Small (10–49)":  "#f28e2b",
    "Medium (50–249)": "#59a14f",
    "Large (250+)":   "#e15759",
}

# ---------------------------------------------------------------------------
# Age cohort proxies  (bd_9bd_sz_cl_r2 survival indicators)
# ---------------------------------------------------------------------------

# indic_sb codes that represent survival cohorts
AGE_COHORT_INDICATORS = {
    "V11920": "Startup (born t)",          # births in t → age ~0–1
    "V11941": "Young (survived t-1→t)",    # born t-1, survived to t → age ~1–2
    "V11942": "Young (survived t-2→t)",    # age ~2–3
    "V11943": "Young (survived t-3→t)",    # age ~3–4
    "V11944": "Young (survived t-4→t)",    # age ~4–5
    "V11945": "Established (survived t-5→t)",  # age ~5+
    "V11910": "Total (population in t)",
}

AGE_BANDS = {
    "Startup (≤1 yr)":  ["V11920"],
    "Young (2–5 yr)":   ["V11941", "V11942", "V11943", "V11944"],
    "Established (5+)": ["V11945"],
}

AGE_BAND_COLORS = {
    "Startup (≤1 yr)":  "#4e79a7",
    "Young (2–5 yr)":   "#f28e2b",
    "Established (5+)": "#59a14f",
}

# ---------------------------------------------------------------------------
# NACE sector codes → short labels  (top sectors + Other)
# ---------------------------------------------------------------------------

NACE_SECTORS = {
    "C":    "Manufacturing",
    "F":    "Construction",
    "G":    "Wholesale & Retail",
    "H":    "Transport",
    "I":    "Accommodation & Food",
    "J":    "ICT",
    "M":    "Professional Services",
    "N":    "Administrative Services",
}

SECTOR_COLORS = {
    "Manufacturing":         "#4e79a7",
    "Construction":          "#f28e2b",
    "Wholesale & Retail":    "#59a14f",
    "Transport":             "#e15759",
    "Accommodation & Food":  "#76b7b2",
    "ICT":                   "#edc948",
    "Professional Services": "#b07aa1",
    "Administrative Services": "#ff9da7",
    "Other":                 "#9c755f",
}

# ---------------------------------------------------------------------------
# Indicator metadata (for UI labels)
# ---------------------------------------------------------------------------

INDICATORS = [
    {
        "id": 1,
        "title": "Firm Composition by Size",
        "subtitle": "% of total firms in each size class",
        "tab": "Firm Size",
        "dataset": "sbs_sc_sca_r2",
        "note": "Size bands: Micro (0–9 emp), Small (10–49), Medium (50–249), Large (250+). Source: Eurostat SBS.",
    },
    {
        "id": 2,
        "title": "Employment Share by Size",
        "subtitle": "% of total employment in each size class",
        "tab": "Firm Size",
        "dataset": "sbs_sc_sca_r2",
        "note": "Persons employed (headcount). Same size bands as Indicator 1. Source: Eurostat SBS.",
    },
    {
        "id": 3,
        "title": "Firm Composition by Age",
        "subtitle": "% of firms by age cohort (survival proxy)",
        "tab": "Firm Age",
        "dataset": "bd_9bd_sz_cl_r2",
        "note": "Age proxy from birth cohort survival data. 'Established' = firms that survived 5+ years. Source: Eurostat Business Demography.",
    },
    {
        "id": 4,
        "title": "Avg Employment per Firm by Age",
        "subtitle": "Persons employed per enterprise in each age cohort",
        "tab": "Firm Age",
        "dataset": "bd_9bd_sz_cl_r2",
        "note": "Employment per enterprise in birth cohorts. Source: Eurostat Business Demography.",
    },
    {
        "id": 5,
        "title": "High-Growth Enterprise Rate",
        "subtitle": "High-growth enterprises as % of active enterprises",
        "tab": "Dynamics",
        "dataset": "bd_9pm_r2",
        "note": "HGE definition: ≥10 employees, >20% annual growth for 3 consecutive years (OECD/Eurostat). Source: Eurostat.",
    },
    {
        "id": 6,
        "title": "Exporting vs Non-Exporting Firms",
        "subtitle": "Exporting firms as % of total firms (goods exports)",
        "tab": "Dynamics",
        "dataset": "ext_tec01",
        "note": "Goods exporters linked to business register. Source: Eurostat ITEC.",
    },
    {
        "id": 7,
        "title": "Sector Distribution",
        "subtitle": "% of total firms by economic sector",
        "tab": "Sector",
        "dataset": "sbs_sc_sca_r2",
        "note": "Top 8 NACE Rev.2 divisions + Other. Source: Eurostat SBS.",
    },
    {
        "id": 8,
        "title": "Job Vacancy Rate",
        "subtitle": "Unfilled posts as % of all posts (proxy for skills/hiring pressure)",
        "tab": "Skills & Hiring",
        "dataset": "jvs_q_nace2",
        "note": "Annual average of quarterly job vacancy rates. Source: Eurostat JVS.",
    },
]
