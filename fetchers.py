"""
Eurostat json-stat2 fetcher + all indicator-specific fetch functions.

Eurostat API endpoint (json-stat2):
  https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}
  ?format=JSON&lang=EN&{dim=val&...}

Values are returned as a dict keyed by flat string index (NOT a list).
Parser uses itertools.product to iterate all dimension combos → flat index.
"""

import itertools
import warnings
import requests
import pandas as pd
import streamlit as st

from config import (
    EUROSTAT_COUNTRIES, SIZE_BANDS, AGE_COHORT_INDICATORS,
    AGE_BANDS, NACE_SECTORS,
)

EUROSTAT_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"

# ---------------------------------------------------------------------------
# Core json-stat2 parser
# ---------------------------------------------------------------------------

def _parse_jsonstat2(data: dict) -> pd.DataFrame:
    """
    Parse a Eurostat json-stat2 response dict into a tidy DataFrame.
    Each dimension becomes a column; final column is 'value'.
    """
    dims = data["id"]          # ordered list of dimension names
    sizes = data["size"]       # sizes[i] = number of categories for dims[i]
    dimension = data["dimension"]
    values = data.get("value", {})

    # Build category index lists for each dimension
    cat_lists = []
    for d in dims:
        cats = list(dimension[d]["category"]["index"].keys())
        cat_lists.append(cats)

    # Precompute stride for flat-index calculation
    strides = []
    for i in range(len(sizes)):
        stride = 1
        for j in range(i + 1, len(sizes)):
            stride *= sizes[j]
        strides.append(stride)

    rows = []
    for combo in itertools.product(*[range(s) for s in sizes]):
        flat_idx = sum(combo[i] * strides[i] for i in range(len(combo)))
        val = values.get(str(flat_idx))  # dict-keyed by string int
        if val is None:
            val = values.get(flat_idx)   # fallback: int key
        row = {dims[i]: cat_lists[i][combo[i]] for i in range(len(dims))}
        row["value"] = val
        rows.append(row)

    return pd.DataFrame(rows)


def _fetch_eurostat(dataset: str, params: dict, last_n_periods: int = None) -> pd.DataFrame:
    """
    Fetch a Eurostat dataset with given filter params.
    Returns empty DataFrame on any error (with st.warning shown).

    params: dict of dim_name → value OR list of values.
    Multiple values per dimension MUST be passed as a list (Eurostat uses
    repeated params: ?geo=DE&geo=FR), NOT as a '+'-joined string (that
    gets URL-encoded and Eurostat ignores it).
    """
    url = f"{EUROSTAT_BASE}/{dataset}"

    # Build list-of-tuples to support repeated params for multi-value dims
    query_list = [("format", "JSON"), ("lang", "EN")]
    for key, val in params.items():
        if isinstance(val, (list, tuple)):
            for v in val:
                query_list.append((key, v))
        else:
            # Support legacy '+'-joined strings: split on '+'
            parts = str(val).split("+")
            for p in parts:
                query_list.append((key, p))
    if last_n_periods is not None:
        query_list.append(("lastTimePeriod", str(last_n_periods)))

    try:
        resp = requests.get(url, params=query_list, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        # Check for Eurostat async/error response
        if "error" in data:
            st.warning(f"Dataset `{dataset}`: {data['error']}")
            return pd.DataFrame()
        return _parse_jsonstat2(data)
    except requests.exceptions.HTTPError as e:
        st.warning(f"Dataset `{dataset}` returned HTTP error: {e}")
        return pd.DataFrame()
    except Exception as e:
        st.warning(f"Failed to load dataset `{dataset}`: {e}")
        return pd.DataFrame()


def _latest_year(df: pd.DataFrame, time_col: str = "time") -> str:
    if df.empty or time_col not in df.columns:
        return ""
    return str(df[time_col].dropna().max())


def _country_latest(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only the most recent year per country."""
    if df.empty:
        return df
    geo_col = "geo"
    time_col = "time"
    if geo_col not in df.columns or time_col not in df.columns:
        return df
    idx = df.groupby(geo_col)[time_col].transform("max")
    return df[df[time_col] == idx].copy()


# ---------------------------------------------------------------------------
# Indicator 1 & 2 — Firm/Employment composition by size  (sbs_sc_sca_r2)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_size_composition(countries: tuple, indic: str = "V11110") -> pd.DataFrame:
    """
    indic: V11110 = firms, V16110 = persons employed, V92100 = emp/enterprise
    Returns tidy df: geo, size_emp, time, value
    Dimension in sbs_sc_sca_r2 is 'size_emp' (not 'sizeclas').
    Aggregate nace_r2: B-N_S95_X_K = Total business economy.
    """
    df = _fetch_eurostat("sbs_sc_sca_r2", {
        "indic_sb": indic,
        "size_emp": ["TOTAL", "0-9", "10-19", "20-49", "50-249", "GE250"],
        "nace_r2": "B-N_S95_X_K",
        "geo": list(countries),
    }, last_n_periods=3)
    if df.empty:
        return df

    df = df[df["value"].notna()].copy()
    df["time"] = df["time"].astype(str)
    # Rename dimension for consistency downstream
    if "size_emp" in df.columns:
        df = df.rename(columns={"size_emp": "sizeclas"})
    df = _country_latest(df)
    return df[["geo", "sizeclas", "time", "value"]]


def compute_size_shares(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate into 4 size bands and compute % shares per country.
    Returns: geo, band, share (0–100), time
    """
    if df.empty:
        return df

    rows = []
    for geo, grp in df[df["sizeclas"] != "TOTAL"].groupby("geo"):
        time_val = grp["time"].iloc[0]
        totals = {}
        for band, codes in SIZE_BANDS.items():
            subset = grp[grp["sizeclas"].isin(codes)]["value"]
            totals[band] = subset.sum() if len(subset) > 0 else None

        grand = sum(v for v in totals.values() if v is not None)
        if grand and grand > 0:
            for band, val in totals.items():
                rows.append({
                    "geo": geo,
                    "band": band,
                    "share": round(val / grand * 100, 2) if val is not None else None,
                    "time": time_val,
                })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Indicator 3 & 4 — Firm age composition  (bd_9bd_sz_cl_r2, survival proxy)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_age_composition(countries: tuple) -> pd.DataFrame:
    """
    Uses birth cohort survival indicators to proxy age distribution.
    Returns: geo, indic_sb, time, value  (TOTAL sizeclas only)
    """
    df = _fetch_eurostat("bd_9bd_sz_cl_r2", {
        "indic_sb": list(AGE_COHORT_INDICATORS.keys()),
        "sizeclas": "TOTAL",
        "nace_r2": "B-N_X_K642",
        "geo": list(countries),
    }, last_n_periods=3)
    if df.empty:
        return df

    df = df[df["value"].notna()].copy()
    df["time"] = df["time"].astype(str)
    df = _country_latest(df)
    return df[["geo", "indic_sb", "time", "value"]]


def compute_age_shares(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate cohort indicators into 3 age bands, compute % share.
    Returns: geo, band, share, time
    """
    if df.empty:
        return df

    rows = []
    for geo, grp in df.groupby("geo"):
        time_val = grp["time"].iloc[0]
        indic_vals = grp.set_index("indic_sb")["value"].to_dict()

        total = indic_vals.get("V11910")
        if not total or total == 0:
            continue

        for band, codes in AGE_BANDS.items():
            band_sum = sum(indic_vals.get(c, 0) or 0 for c in codes)
            rows.append({
                "geo": geo,
                "band": band,
                "share": round(band_sum / total * 100, 2),
                "time": time_val,
            })
    return pd.DataFrame(rows)


def compute_emp_per_firm_by_age(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute average employment per firm for each age band using
    bd_9bd_sz_cl_r2 employment indicators.
    V16910 = persons employed in population of active enterprises
    V16920 = persons employed in births
    V16921-V16924 = persons employed in survived cohorts
    Since those may not be available, return a note DataFrame if missing.
    """
    # The bd_9bd_sz_cl_r2 indic codes used here are for firm counts.
    # Employment in cohorts requires fetching V16920/V16921-V16925 separately.
    # Return empty to signal "not available" gracefully.
    return pd.DataFrame()


# ---------------------------------------------------------------------------
# Indicator 5 — High-Growth Enterprise rate  (bd_9pm_r2)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_hge(countries: tuple) -> pd.DataFrame:
    """
    Returns: geo, time, hge_count, total_count, hge_pct
    V11960 = HGE count (employment-based)
    V11910 from bd_9bd_sz_cl_r2 used as total enterprise count.
    """
    df_hge = _fetch_eurostat("bd_9pm_r2", {
        "indic_sb": "V11960",
        "nace_r2": "B-N_S95",
        "geo": list(countries),
    }, last_n_periods=3)
    if df_hge.empty:
        return pd.DataFrame()

    df_hge = df_hge[df_hge["value"].notna()].copy()
    df_hge["time"] = df_hge["time"].astype(str)
    df_hge = _country_latest(df_hge)
    df_hge = df_hge.rename(columns={"value": "hge_count"})[["geo", "time", "hge_count"]]

    # Get total active enterprises
    df_tot = _fetch_eurostat("bd_9bd_sz_cl_r2", {
        "indic_sb": "V11910",
        "sizeclas": "TOTAL",
        "nace_r2": "B-N_X_K642",
        "geo": list(countries),
    }, last_n_periods=3)
    if not df_tot.empty:
        df_tot = df_tot[df_tot["value"].notna()].copy()
        df_tot["time"] = df_tot["time"].astype(str)
        df_tot = _country_latest(df_tot)
        df_tot = df_tot.rename(columns={"value": "total_ent"})[["geo", "total_ent"]]
        df_hge = df_hge.merge(df_tot, on="geo", how="left")
        df_hge["hge_pct"] = (df_hge["hge_count"] / df_hge["total_ent"] * 100).round(2)
    else:
        df_hge["total_ent"] = None
        df_hge["hge_pct"] = None

    return df_hge


# ---------------------------------------------------------------------------
# Indicator 5b — Birth / death rates  (bd_9bd_sz_cl_r2)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_birth_death_rates(countries: tuple) -> pd.DataFrame:
    """
    Returns birth rate and death rate per country.
    birth_rate = V11920 / V11910 * 100
    death_rate = V11930 / V11910 * 100
    """
    df = _fetch_eurostat("bd_9bd_sz_cl_r2", {
        "indic_sb": ["V11910", "V11920", "V11930"],
        "sizeclas": "TOTAL",
        "nace_r2": "B-N_X_K642",
        "geo": list(countries),
    }, last_n_periods=3)
    if df.empty:
        return pd.DataFrame()

    df = df[df["value"].notna()].copy()
    df["time"] = df["time"].astype(str)
    df = _country_latest(df)
    pivot = df.pivot_table(index=["geo", "time"], columns="indic_sb", values="value").reset_index()

    result_rows = []
    for _, row in pivot.iterrows():
        total = row.get("V11910")
        births = row.get("V11920")
        deaths = row.get("V11930")
        if total and total > 0:
            result_rows.append({
                "geo": row["geo"],
                "time": row["time"],
                "birth_rate": round(births / total * 100, 2) if births else None,
                "death_rate": round(deaths / total * 100, 2) if deaths else None,
            })
    return pd.DataFrame(result_rows)


# ---------------------------------------------------------------------------
# Indicator 6 — Exporting firms share  (ext_tec01)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_exporter_share(countries: tuple) -> pd.DataFrame:
    """
    Returns exporting firms as % of total firms.
    ext_tec01: NR_ENT = number of enterprises, EXP = export direction
    Total firms denominator: sbs_sc_sca_r2 TOTAL sizeclas V11110
    """
    geo_str = "+".join(countries)

    df_exp = _fetch_eurostat("ext_tec01", {
        "unit": "NR_ENT",
        "stk_flow": "EXP",
        "sizeclas": "TOTAL",
        "partner": "WORLD",
        "nace_r2": "TOTAL",
        "geo": list(countries),
    }, last_n_periods=3)
    if df_exp.empty:
        return pd.DataFrame()

    df_exp = df_exp[df_exp["value"].notna()].copy()
    df_exp["time"] = df_exp["time"].astype(str)
    df_exp = _country_latest(df_exp)
    df_exp = df_exp.rename(columns={"value": "exporters"})[["geo", "time", "exporters"]]

    # Total firms from sbs_sc_sca_r2
    df_tot = _fetch_eurostat("sbs_sc_sca_r2", {
        "indic_sb": "V11110",
        "size_emp": "TOTAL",
        "nace_r2": "B-N_S95_X_K",
        "geo": list(countries),
    }, last_n_periods=3)
    if not df_tot.empty:
        df_tot = df_tot[df_tot["value"].notna()].copy()
        df_tot["time"] = df_tot["time"].astype(str)
        df_tot = _country_latest(df_tot)
        df_tot = df_tot.rename(columns={"value": "total_firms"})[["geo", "total_firms"]]
        df_exp = df_exp.merge(df_tot, on="geo", how="left")
        df_exp["exporter_pct"] = (df_exp["exporters"] / df_exp["total_firms"] * 100).round(2)
    else:
        df_exp["exporter_pct"] = None

    return df_exp


# ---------------------------------------------------------------------------
# Indicator 7 — Sector distribution  (sbs_sc_sca_r2, V11110 by nace_r2)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_sector_distribution(countries: tuple) -> pd.DataFrame:
    """
    Returns % of total firms in each of the top 8 NACE divisions + Other.
    """
    geo_str = "+".join(countries)
    df = _fetch_eurostat("sbs_sc_sca_r2", {
        "indic_sb": "V11110",
        "size_emp": "TOTAL",
        "nace_r2": list(NACE_SECTORS.keys()) + ["B-N_S95_X_K"],
        "geo": list(countries),
    }, last_n_periods=3)
    if df.empty:
        return pd.DataFrame()

    df = df[df["value"].notna()].copy()
    df["time"] = df["time"].astype(str)
    df = _country_latest(df)

    rows = []
    for geo, grp in df.groupby("geo"):
        time_val = grp["time"].iloc[0]
        total_row = grp[grp["nace_r2"] == "B-N_S95_X_K"]["value"]
        total = total_row.sum() if not total_row.empty else None

        if not total or total == 0:
            # Fall back: sum all known sectors
            total = grp[grp["nace_r2"].isin(NACE_SECTORS.keys())]["value"].sum()
        if not total or total == 0:
            continue

        sector_sum = 0
        for code, label in NACE_SECTORS.items():
            val = grp[grp["nace_r2"] == code]["value"].sum()
            if val > 0:
                share = round(val / total * 100, 2)
                sector_sum += share
                rows.append({"geo": geo, "sector": label, "share": share, "time": time_val})

        other = round(100 - sector_sum, 2)
        if other > 0:
            rows.append({"geo": geo, "sector": "Other", "share": other, "time": time_val})

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Indicator 8 — Job vacancy rate  (jvs_q_nace2)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_vacancy_rate(countries: tuple) -> pd.DataFrame:
    """
    Annual average of quarterly job vacancy rate (JVR).
    Returns: geo, year, jvr (%)
    """
    geo_str = "+".join(countries)

    df = _fetch_eurostat("jvs_q_nace2", {
        "indic_em": "JVR",
        "s_adj": "NSA",
        "sizeclas": "TOTAL",
        "nace_r2": "B-S",
        "geo": list(countries),
    }, last_n_periods=8)  # ~2 years of quarters
    if df.empty:
        return pd.DataFrame()

    df = df[df["value"].notna()].copy()
    # time is quarterly like "2022-Q1" — extract year
    df["year"] = df["time"].str[:4]
    # Average over quarters per country-year
    annual = (df.groupby(["geo", "year"])["value"]
                .mean()
                .reset_index()
                .rename(columns={"value": "jvr", "year": "time"}))
    # Keep latest year per country
    annual["time"] = annual["time"].astype(str)
    annual = _country_latest(annual)
    annual["jvr"] = annual["jvr"].round(2)
    return annual[["geo", "time", "jvr"]]
