"""
Benchmarking Dashboard — Streamlit app
Business/firm-structure indicators across OECD countries.
"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from config import (
    EU_OECD, EEA_NON_EU, NON_EU_OECD, GCC,
    EUROSTAT_COUNTRIES, DEFAULT_COUNTRIES,
    SIZE_BAND_COLORS, AGE_BAND_COLORS, SECTOR_COLORS,
    INDICATORS,
)
from fetchers import (
    fetch_size_composition, compute_size_shares,
    fetch_age_composition, compute_age_shares,
    fetch_hge, fetch_birth_death_rates,
    fetch_exporter_share,
    fetch_sector_distribution,
    fetch_vacancy_rate,
)

st.set_page_config(
    page_title="Business Structure Benchmarking Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Sidebar — country selection
# ---------------------------------------------------------------------------

st.sidebar.title("Country Selection")
st.sidebar.caption("Data available for EU + EEA countries (Eurostat). Non-EU OECD and GCC shown with a note.")

col1, col2, col3 = st.sidebar.columns(3)
if col1.button("EU defaults"):
    st.session_state["selected"] = list(DEFAULT_COUNTRIES)
if col2.button("All EU+EEA"):
    st.session_state["selected"] = list(EUROSTAT_COUNTRIES.keys())
if col3.button("Reset"):
    st.session_state["selected"] = list(DEFAULT_COUNTRIES)

if "selected" not in st.session_state:
    st.session_state["selected"] = list(DEFAULT_COUNTRIES)

st.sidebar.markdown("**EU OECD**")
eu_sel = st.sidebar.multiselect(
    "EU OECD countries",
    options=list(EU_OECD.keys()),
    default=[c for c in st.session_state["selected"] if c in EU_OECD],
    format_func=lambda c: f"{c} — {EU_OECD[c]}",
    label_visibility="collapsed",
)

st.sidebar.markdown("**EEA non-EU**")
eea_sel = st.sidebar.multiselect(
    "EEA non-EU countries",
    options=list(EEA_NON_EU.keys()),
    default=[c for c in st.session_state["selected"] if c in EEA_NON_EU],
    format_func=lambda c: f"{c} — {EEA_NON_EU[c]}",
    label_visibility="collapsed",
)

selected_countries = list(dict.fromkeys(eu_sel + eea_sel))  # dedup, preserve order

st.sidebar.markdown("---")
st.sidebar.info(
    "**Non-EU OECD** (USA, JPN, KOR, AUS, etc.) and **GCC** countries "
    "are not covered by Eurostat APIs used in this dashboard. "
    "Data notes are shown in each tab."
)

if not selected_countries:
    st.warning("Select at least one country in the sidebar to load data.")
    st.stop()

# ---------------------------------------------------------------------------
# Helper: country code → name
# ---------------------------------------------------------------------------

ALL_NAMES = {**EU_OECD, **EEA_NON_EU, **NON_EU_OECD, **GCC}

def label(code: str) -> str:
    return ALL_NAMES.get(code, code)


# ---------------------------------------------------------------------------
# Chart helpers
# ---------------------------------------------------------------------------

def stacked_bar_100(df_shares: pd.DataFrame,
                    band_col: str,
                    color_map: dict,
                    title: str,
                    year_map=None) -> go.Figure:
    """
    100% horizontal stacked bar. df_shares: geo, {band_col}, share.
    countries on Y axis sorted by share of first band.
    """
    if df_shares.empty:
        fig = go.Figure()
        fig.update_layout(title=title + " — No data available")
        return fig

    bands = list(color_map.keys())
    countries = df_shares["geo"].unique().tolist()

    # Sort countries by share of first band (descending)
    first_band = bands[0]
    sort_vals = {}
    for c in countries:
        row = df_shares[(df_shares["geo"] == c) & (df_shares[band_col] == first_band)]
        sort_vals[c] = row["share"].sum() if not row.empty else 0
    countries = sorted(countries, key=lambda c: sort_vals[c], reverse=True)

    # Y axis labels with country name + year
    y_labels = []
    for c in countries:
        yr = year_map.get(c, "") if year_map else ""
        suffix = f" ({yr})" if yr else ""
        y_labels.append(f"{label(c)}{suffix}")

    fig = go.Figure()
    for band in bands:
        x_vals = []
        for c in countries:
            row = df_shares[(df_shares["geo"] == c) & (df_shares[band_col] == band)]
            x_vals.append(row["share"].sum() if not row.empty else 0)

        fig.add_trace(go.Bar(
            name=band,
            x=x_vals,
            y=y_labels,
            orientation="h",
            marker_color=color_map.get(band, "#aaa"),
            text=[f"{v:.1f}%" if v > 3 else "" for v in x_vals],
            textposition="inside",
            hovertemplate=f"<b>%{{y}}</b><br>{band}: %{{x:.1f}}%<extra></extra>",
        ))

    fig.update_layout(
        title=title,
        barmode="stack",
        xaxis=dict(title="Share (%)", range=[0, 100]),
        yaxis=dict(title=""),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        height=max(350, len(countries) * 38 + 120),
        margin=dict(l=10, r=10, t=60, b=40),
    )
    return fig


def horizontal_bar(df: pd.DataFrame, x_col: str, y_col: str,
                   color: str, title: str, xlabel: str) -> go.Figure:
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title=title + " — No data available")
        return fig

    df_sorted = df.sort_values(x_col, ascending=True)
    y_labels = [label(c) for c in df_sorted[y_col]]

    fig = go.Figure(go.Bar(
        x=df_sorted[x_col],
        y=y_labels,
        orientation="h",
        marker_color=color,
        text=[f"{v:.1f}" for v in df_sorted[x_col]],
        textposition="outside",
        hovertemplate="<b>%{y}</b><br>" + xlabel + ": %{x:.2f}<extra></extra>",
    ))
    fig.update_layout(
        title=title,
        xaxis_title=xlabel,
        yaxis_title="",
        height=max(350, len(df_sorted) * 38 + 120),
        margin=dict(l=10, r=10, t=60, b=40),
    )
    return fig


def grouped_bar(df: pd.DataFrame, group_col: str, x_col: str,
                y_col: str, color_map: dict, title: str) -> go.Figure:
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title=title + " — No data available")
        return fig

    countries = df[y_col].unique().tolist()
    y_labels = [label(c) for c in countries]
    groups = df[group_col].unique().tolist()

    fig = go.Figure()
    for g in groups:
        sub = df[df[group_col] == g]
        x_vals = []
        for c in countries:
            row = sub[sub[y_col] == c]
            x_vals.append(row[x_col].iloc[0] if not row.empty else 0)
        fig.add_trace(go.Bar(
            name=g,
            x=x_vals,
            y=y_labels,
            orientation="h",
            marker_color=color_map.get(g, "#aaa"),
            hovertemplate=f"<b>%{{y}}</b><br>{g}: %{{x:.1f}}<extra></extra>",
        ))

    fig.update_layout(
        title=title,
        barmode="group",
        xaxis_title="",
        yaxis_title="",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=max(350, len(countries) * 55 + 120),
        margin=dict(l=10, r=10, t=60, b=40),
    )
    return fig


# ---------------------------------------------------------------------------
# Data loading (cached, deduped)
# ---------------------------------------------------------------------------

countries_key = tuple(sorted(selected_countries))

with st.spinner("Loading data from Eurostat… (first load ~60–90 s, then cached 24 h)"):
    df_firms_raw    = fetch_size_composition(countries_key, indic="V11110")
    df_emp_raw      = fetch_size_composition(countries_key, indic="V16110")
    df_age_raw      = fetch_age_composition(countries_key)
    df_hge          = fetch_hge(countries_key)
    df_bdr          = fetch_birth_death_rates(countries_key)
    df_export       = fetch_exporter_share(countries_key)
    df_sector       = fetch_sector_distribution(countries_key)
    df_vacancy      = fetch_vacancy_rate(countries_key)

df_size_shares = compute_size_shares(df_firms_raw)
df_emp_shares  = compute_size_shares(df_emp_raw)
df_age_shares  = compute_age_shares(df_age_raw)

# Year maps per indicator (for chart axis labels)
def _year_map(df, geo_col="geo", time_col="time"):
    if df.empty or geo_col not in df.columns or time_col not in df.columns:
        return {}
    return dict(zip(df[geo_col], df[time_col]))

year_map_size = _year_map(df_size_shares)
year_map_age  = _year_map(df_age_shares)
year_map_vac  = _year_map(df_vacancy)


# ---------------------------------------------------------------------------
# Main title
# ---------------------------------------------------------------------------

st.title("Business Structure Benchmarking Dashboard")
st.caption(
    "8 indicators across OECD countries · Data: Eurostat SBS, Business Demography, ITEC, JVS · "
    "Cached 24 h · Last Eurostat update varies by dataset (2017–2022)"
)

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

tabs = st.tabs([
    "Overview",
    "Firm Size",
    "Firm Age",
    "Dynamics",
    "Sector",
    "Skills & Hiring",
    "Data",
])

# ── Tab 0: Overview ────────────────────────────────────────────────────────

with tabs[0]:
    st.subheader("Summary: key metric per indicator × country")
    st.caption("Click a tab above for detailed charts and notes.")

    summary_rows = []
    for c in selected_countries:
        row = {"Country": label(c), "Code": c}

        # Ind 1: largest size band share
        if not df_size_shares.empty and c in df_size_shares["geo"].values:
            sub = df_size_shares[df_size_shares["geo"] == c]
            top = sub.loc[sub["share"].idxmax()]
            row["Ind 1 — Largest size band"] = f"{top['band']} ({top['share']:.0f}%)"
        else:
            row["Ind 1 — Largest size band"] = "—"

        # Ind 2: Large firm employment share
        if not df_emp_shares.empty and c in df_emp_shares["geo"].values:
            sub = df_emp_shares[(df_emp_shares["geo"] == c) & (df_emp_shares["band"] == "Large (250+)")]
            row["Ind 2 — Large firm emp share"] = f"{sub['share'].sum():.0f}%" if not sub.empty else "—"
        else:
            row["Ind 2 — Large firm emp share"] = "—"

        # Ind 3: established share
        if not df_age_shares.empty and c in df_age_shares["geo"].values:
            sub = df_age_shares[(df_age_shares["geo"] == c) & (df_age_shares["band"] == "Established (5+)")]
            row["Ind 3 — Established firms"] = f"{sub['share'].sum():.0f}%" if not sub.empty else "—"
        else:
            row["Ind 3 — Established firms"] = "—"

        # Ind 5: HGE %
        if not df_hge.empty and c in df_hge["geo"].values:
            val = df_hge[df_hge["geo"] == c]["hge_pct"].iloc[0]
            row["Ind 5 — HGE rate"] = f"{val:.1f}%" if pd.notna(val) else "—"
        else:
            row["Ind 5 — HGE rate"] = "—"

        # Ind 6: exporter %
        if not df_export.empty and c in df_export["geo"].values:
            val = df_export[df_export["geo"] == c]["exporter_pct"].iloc[0]
            row["Ind 6 — Exporter share"] = f"{val:.1f}%" if pd.notna(val) else "—"
        else:
            row["Ind 6 — Exporter share"] = "—"

        # Ind 8: JVR
        if not df_vacancy.empty and c in df_vacancy["geo"].values:
            val = df_vacancy[df_vacancy["geo"] == c]["jvr"].iloc[0]
            row["Ind 8 — Job vacancy rate"] = f"{val:.1f}%" if pd.notna(val) else "—"
        else:
            row["Ind 8 — Job vacancy rate"] = "—"

        summary_rows.append(row)

    if summary_rows:
        st.dataframe(
            pd.DataFrame(summary_rows).set_index("Country").drop(columns=["Code"]),
            use_container_width=True,
        )

    st.markdown("---")
    st.markdown(
        "**GCC note:** Structural business statistics (firm size, age, sector) are not available "
        "for GCC countries in Eurostat or OECD APIs. GCC countries can be benchmarked via "
        "World Bank Enterprise Surveys for some indicators (see README)."
    )
    st.markdown(
        "**Non-EU OECD note:** USA, JPN, KOR, AUS etc. are not covered by Eurostat. "
        "OECD SDBS API was unavailable at build time. This dashboard covers EU + EEA only."
    )


# ── Tab 1: Firm Size ───────────────────────────────────────────────────────

with tabs[1]:
    st.subheader("Firm Composition & Employment Share by Size Class")
    st.caption(INDICATORS[0]["note"])

    c1, c2 = st.columns(2)

    with c1:
        fig1 = stacked_bar_100(
            df_size_shares, "band", SIZE_BAND_COLORS,
            "Indicator 1 — % of Firms by Size Class",
            year_map=year_map_size,
        )
        st.plotly_chart(fig1, use_container_width=True)

    with c2:
        fig2 = stacked_bar_100(
            df_emp_shares, "band", SIZE_BAND_COLORS,
            "Indicator 2 — % of Employment by Size Class",
            year_map=year_map_size,
        )
        st.plotly_chart(fig2, use_container_width=True)

    if df_size_shares.empty and df_emp_shares.empty:
        st.warning("No data loaded for size indicators. Check your country selection and internet connection.")

    with st.expander("Methodology & caveats"):
        st.markdown("""
- **Source:** Eurostat Structural Business Statistics (`sbs_sc_sca_r2`)
- **Coverage:** EU27 + Iceland, Norway, Switzerland
- **Size bands:** Micro = 0–9 employees, Small = 10–49, Medium = 50–249, Large = 250+
- **Caveat:** International standard bands differ from 1–5 / 6–50 / 51–100 / 101+. The "51–100" vs "50–249" split is not available in any harmonized international source.
- **Sector scope:** Business economy (B–S), excluding holding companies (NACE K642)
- **Employment:** Persons employed (headcount, not FTE); includes working owners
        """)


# ── Tab 2: Firm Age ────────────────────────────────────────────────────────

with tabs[2]:
    st.subheader("Firm Age Composition (Survival Proxy)")
    st.caption(INDICATORS[2]["note"])

    fig3 = stacked_bar_100(
        df_age_shares, "band", AGE_BAND_COLORS,
        "Indicator 3 — % of Firms by Age Cohort (Survival Proxy)",
        year_map=year_map_age,
    )
    st.plotly_chart(fig3, use_container_width=True)

    if df_age_shares.empty:
        st.warning("No age composition data loaded. Check country selection.")

    with st.expander("How age is estimated"):
        st.markdown("""
**Source:** Eurostat Business Demography by Size Class (`bd_9bd_sz_cl_r2`)

This dataset does not contain a direct "age of firm" dimension.
Age distribution is **proxied from birth cohort survival data**:

| Age band | Derived from |
|----------|-------------|
| Startup (≤1 yr) | Enterprises born in year *t* (V11920) |
| Young (2–5 yr) | Enterprises born in *t-1* through *t-4* that survived to *t* (V11941–V11944) |
| Established (5+) | Enterprises born in *t-5* that survived to *t* (V11945) |

Totals are expressed as % of the active enterprise population (V11910).

**Caveat:** "Established (5+)" is a lower bound — it only captures the t-5 surviving cohort, not all firms older than 5 years. The Maturing (6–10 yr) vs Mature (>10 yr) split is not available in harmonized international data.
        """)


# ── Tab 3: Dynamics ────────────────────────────────────────────────────────

with tabs[3]:
    st.subheader("Firm Dynamics: High-Growth Enterprises & Exporting Firms")

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("**Indicator 5 — High-Growth Enterprise Rate (%)**")
        st.caption(INDICATORS[4]["note"])
        if not df_hge.empty and "hge_pct" in df_hge.columns:
            df_hge_plot = df_hge[df_hge["hge_pct"].notna()].copy()
            fig5 = horizontal_bar(
                df_hge_plot, "hge_pct", "geo",
                "#4e79a7",
                "Indicator 5 — HGE Rate (% of active enterprises)",
                "HGE %",
            )
            st.plotly_chart(fig5, use_container_width=True)
        else:
            st.info("HGE data not available for selected countries.")

        # Birth/death rates as supplementary
        if not df_bdr.empty:
            with st.expander("Supplementary: Enterprise birth & death rates"):
                df_bdr_plot = df_bdr.copy()
                df_bdr_melted = df_bdr_plot.melt(
                    id_vars=["geo", "time"],
                    value_vars=["birth_rate", "death_rate"],
                    var_name="metric", value_name="rate",
                )
                df_bdr_melted["metric"] = df_bdr_melted["metric"].map({
                    "birth_rate": "Birth rate", "death_rate": "Death rate"
                })
                fig_bdr = grouped_bar(
                    df_bdr_melted, "metric", "rate", "geo",
                    {"Birth rate": "#59a14f", "Death rate": "#e15759"},
                    "Enterprise Birth & Death Rates (% of active enterprises)",
                )
                st.plotly_chart(fig_bdr, use_container_width=True)

    with col_b:
        st.markdown("**Indicator 6 — Exporting Firms Share (%)**")
        st.caption(INDICATORS[5]["note"])
        if not df_export.empty and "exporter_pct" in df_export.columns:
            df_exp_plot = df_export[df_export["exporter_pct"].notna()].copy()
            fig6 = horizontal_bar(
                df_exp_plot, "exporter_pct", "geo",
                "#f28e2b",
                "Indicator 6 — Exporting Firms (% of total firms)",
                "Exporter share %",
            )
            st.plotly_chart(fig6, use_container_width=True)
        else:
            st.info("Export data not available for selected countries.")

    with st.expander("Methodology & caveats"):
        st.markdown("""
**Indicator 5 — HGE:**
- Source: `bd_9pm_r2` (Eurostat). Definition: enterprises with ≥10 employees growing >20% annually for 3 consecutive years.
- Denominator: active enterprise population from `bd_9bd_sz_cl_r2`.
- This captures only the *top* growth tier — not a simple growing/stable/shrinking split.

**Indicator 6 — Exporters:**
- Source: `ext_tec01` (Eurostat ITEC). Goods exporters linked to business register via customs data.
- Covers direct goods exports only; services exports and indirect exporters may be excluded.
- Denominator: total enterprises from `sbs_sc_sca_r2`.
- Coverage varies: some countries report only selected years (2012–2017 for many).
        """)


# ── Tab 4: Sector ──────────────────────────────────────────────────────────

with tabs[4]:
    st.subheader("Firm Distribution by Economic Sector")
    st.caption(INDICATORS[6]["note"])

    fig7 = stacked_bar_100(
        df_sector, "sector", SECTOR_COLORS,
        "Indicator 7 — % of Firms by NACE Sector",
    )
    st.plotly_chart(fig7, use_container_width=True)

    if df_sector.empty:
        st.warning("No sector data loaded.")

    with st.expander("Sector definitions"):
        st.markdown("""
| NACE Code | Sector label |
|-----------|-------------|
| C | Manufacturing |
| F | Construction |
| G | Wholesale & Retail Trade |
| H | Transport & Storage |
| I | Accommodation & Food Services |
| J | Information & Communication |
| M | Professional, Scientific & Technical |
| N | Administrative & Support Services |
| Other | All other NACE divisions |

Source: Eurostat SBS (`sbs_sc_sca_r2`). Agriculture, public administration, and financial holding companies excluded.
        """)


# ── Tab 5: Skills & Hiring ─────────────────────────────────────────────────

with tabs[5]:
    st.subheader("Job Vacancy Rate (Proxy for Skills & Hiring Pressure)")
    st.caption(INDICATORS[7]["note"])

    if not df_vacancy.empty and "jvr" in df_vacancy.columns:
        df_vac_plot = df_vacancy[df_vacancy["jvr"].notna()].copy()
        # Add year to country label
        df_vac_plot["country_label"] = df_vac_plot.apply(
            lambda r: f"{label(r['geo'])} ({r['time']})", axis=1
        )
        df_vac_sorted = df_vac_plot.sort_values("jvr", ascending=True)

        fig8 = go.Figure(go.Bar(
            x=df_vac_sorted["jvr"],
            y=df_vac_sorted["country_label"],
            orientation="h",
            marker_color="#4e79a7",
            text=[f"{v:.1f}%" for v in df_vac_sorted["jvr"]],
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>Job Vacancy Rate: %{x:.2f}%<extra></extra>",
        ))
        fig8.update_layout(
            title="Indicator 8 — Job Vacancy Rate (annual average, %)",
            xaxis_title="Job Vacancy Rate (%)",
            yaxis_title="",
            height=max(350, len(df_vac_sorted) * 38 + 120),
            margin=dict(l=10, r=10, t=60, b=40),
        )
        st.plotly_chart(fig8, use_container_width=True)
    else:
        st.warning("No job vacancy data loaded for selected countries.")

    with st.expander("Methodology & caveats"):
        st.markdown("""
- **Source:** Eurostat Job Vacancy Survey (`jvs_q_nace2`), not seasonally adjusted (NSA).
- **Definition:** Job Vacancy Rate = unfilled job posts / (occupied + unfilled) posts × 100
- **Coverage:** EU27 + Norway, Iceland, and others. Quarterly data averaged to annual.
- **Sector:** Business economy (NACE B–S aggregate).
- **Interpretation:** Higher JVR = greater difficulty filling roles = proxy for skills/labour shortages.
- **Caveat:** JVR measures *unfilled* vacancies, not total firms recruiting. A firm may be recruiting successfully and not appear in this metric. World Bank Enterprise Surveys offer a direct "skills as a constraint" measure for broader country coverage including some GCC (not yet integrated).
        """)


# ── Tab 6: Data download ───────────────────────────────────────────────────

with tabs[6]:
    st.subheader("Download Raw Data")

    datasets = {
        "Firm size composition (% of firms)": df_size_shares,
        "Employment share by size (% of employment)": df_emp_shares,
        "Age composition (% of firms, survival proxy)": df_age_shares,
        "High-growth enterprises": df_hge,
        "Birth & death rates": df_bdr,
        "Exporting firms share": df_export,
        "Sector distribution": df_sector,
        "Job vacancy rate": df_vacancy,
    }

    # Combine into one CSV
    all_frames = []
    for name, df in datasets.items():
        if not df.empty:
            tmp = df.copy()
            tmp.insert(0, "indicator", name)
            all_frames.append(tmp)

    if all_frames:
        combined = pd.concat(all_frames, ignore_index=True)
        csv_bytes = combined.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download all data as CSV",
            data=csv_bytes,
            file_name="benchmarking_dashboard_data.csv",
            mime="text/csv",
        )
        st.dataframe(combined, use_container_width=True)
    else:
        st.info("No data loaded yet. Select countries and wait for data to load.")

    st.markdown("---")
    st.markdown("""
**Data sources:**
- Eurostat SBS: `sbs_sc_sca_r2` — Structural Business Statistics by size class
- Eurostat BD: `bd_9bd_sz_cl_r2` — Business Demography by size class
- Eurostat HGE: `bd_9pm_r2` — High-growth enterprises
- Eurostat ITEC: `ext_tec01` — International trade by enterprise characteristics
- Eurostat JVS: `jvs_q_nace2` — Job Vacancy Survey (quarterly)

All data fetched live via Eurostat json-stat2 API and cached locally for 24 hours.
    """)
