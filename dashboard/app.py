"""
NPCA-style prostate cancer audit dashboard (portfolio demo).

Two views:
  1. National inequalities: deprivation / ethnicity trends in stage at diagnosis and
     treatment access (NHS England RCRD data).
  2. Provider variation: risk-adjusted funnel plots of NPCA's own published
     performance indicators by trust / diagnosing SMDT, to flag outliers for local
     quality improvement -- the same purpose as NPCA's real dashboard
     (https://rcs-ceu.shinyapps.io/NPCA/), rebuilt here from their public data tables.

Run: streamlit run app.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "inequalities-analysis"))
from npca_data import load_pi, PI_SHEETS, funnel_limits
from importlib.machinery import SourceFileLoader

ld = SourceFileLoader(
    "load_data", str(Path(__file__).resolve().parent.parent / "inequalities-analysis" / "01_load_data.py")
).load_module()

st.set_page_config(page_title="NPCA Prostate Cancer Audit Explorer (demo)", layout="wide")

st.title("Prostate cancer care in England: an audit-style explorer")
st.caption(
    "Portfolio demo built on public NHS England / NPCA data — modelled on the National Prostate "
    "Cancer Audit's own reporting (national inequalities + risk-adjusted provider variation). "
    "Not an official NPCA/NATCAN product."
)

tab1, tab2 = st.tabs(["National inequalities", "Provider variation (funnel plots)"])

# ---------------------------------------------------------------------------
# TAB 1: national deprivation / ethnicity trends
# ---------------------------------------------------------------------------
with tab1:
    st.subheader("Deprivation and ethnicity gradients over time")
    st.markdown(
        "Source: [NHS England NDRS Rapid Cancer Registration Data]"
        "(https://nhsd-ndrs.shinyapps.io/rcrd/), national monthly counts, England."
    )

    outcome = st.selectbox(
        "Outcome",
        [
            "Early-stage diagnosis (stage 1-2)",
            "Radical treatment: resection",
            "Radiotherapy",
            "Systemic anti-cancer therapy",
        ],
    )
    breakdown = st.radio("Breakdown", ["Deprivation", "Ethnicity"], horizontal=True)

    loaders = {
        "Early-stage diagnosis (stage 1-2)": (ld.build_early_stage, "early_stage_n", "diagnosed_n"),
        "Radical treatment: resection": (lambda b: ld.build_treatment(b, "Tumour resection proportion"), "treated_n", "eligible_n"),
        "Radiotherapy": (lambda b: ld.build_treatment(b, "Radiotherapy proportion"), "treated_n", "eligible_n"),
        "Systemic anti-cancer therapy": (lambda b: ld.build_treatment(b, "Systemic anti-cancer therapy proportion"), "treated_n", "eligible_n"),
    }
    build_fn, n_col, d_col = loaders[outcome]
    df = build_fn(breakdown)
    df = df[df["group"] != "Unknown"] if breakdown == "Ethnicity" else df

    order = (
        ["1 - most deprived", "2", "3", "4", "5 - least deprived"]
        if breakdown == "Deprivation"
        else ["White", "Asian", "Black", "Mixed and Other"]
    )
    df = df[df["group"].isin(order)].copy()
    df["pct"] = 100 * df[n_col] / df[d_col]
    df["group"] = pd.Categorical(df["group"], categories=order, ordered=True)
    df = df.sort_values(["group", "date"])
    df["pct_3m"] = df.groupby("group", observed=True)["pct"].transform(lambda s: s.rolling(3, min_periods=1).mean())

    fig = px.line(
        df, x="date", y="pct_3m", color="group",
        labels={"pct_3m": "%", "date": "", "group": breakdown},
        title=f"{outcome} — 3-month rolling average, by {breakdown.lower()}",
    )
    st.plotly_chart(fig, width='stretch')

    latest = df[df["date"] == df["date"].max()][["group", "pct"]].sort_values("group")
    st.markdown(f"**Most recent month ({df['date'].max().strftime('%b %Y')}):**")
    st.dataframe(latest.rename(columns={"group": breakdown, "pct": "%"}).set_index(breakdown), width='content')

    st.info(
        "See [inequalities-analysis/RESULTS.md](../inequalities-analysis/RESULTS.md) for the "
        "regression models behind these trends, including why the ethnicity pattern needs careful, "
        "age-confounding-aware interpretation rather than a face-value reading."
    )

# ---------------------------------------------------------------------------
# TAB 2: provider-level funnel plots (NPCA's own risk-adjusted PI data)
# ---------------------------------------------------------------------------
with tab2:
    st.subheader("Variation between providers, risk-adjusted")
    st.markdown(
        "Source: [NPCA State of the Nation Report 2025 — Data Tables]"
        "(https://www.natcan.org.uk/wp-content/uploads/2025/10/NPCA-SotN-2025-Data-Tables.xlsx). "
        "Each point is one hospital trust / diagnosing team; dashed lines are 95% and 99.8% control "
        "limits around the national rate, following standard clinical-audit funnel-plot methodology."
    )

    pi_labels = {k: f"{k}: {label}" for k, (_, label) in PI_SHEETS.items()}
    pi_key = st.selectbox("Performance indicator", list(pi_labels.keys()), format_func=lambda k: pi_labels[k])

    df, meta = load_pi(pi_key)
    st.caption(
        f"**Time period:** {meta.get('time_period','—')}   "
        f"**Reporting level:** {meta.get('reporting_level','—')}   "
        f"**Risk adjusted:** {meta.get('risk_adjusted','—')}"
    )

    overall_rate = (df["percentage"] / 100 * df["denominator"]).sum() / df["denominator"].sum()
    n_grid = np.linspace(df["denominator"].min(), df["denominator"].max(), 200)
    se95 = np.sqrt(overall_rate * (1 - overall_rate) / n_grid)
    lo95 = np.clip((overall_rate - 1.96 * se95) * 100, 0, 100)
    hi95 = np.clip((overall_rate + 1.96 * se95) * 100, 0, 100)
    lo998 = np.clip((overall_rate - 3.09 * se95) * 100, 0, 100)
    hi998 = np.clip((overall_rate + 3.09 * se95) * 100, 0, 100)

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=n_grid, y=[overall_rate * 100] * len(n_grid), mode="lines",
                              line=dict(color="grey", dash="dot"), name="National rate"))
    fig.add_trace(go.Scatter(x=n_grid, y=lo95, mode="lines", line=dict(color="orange", dash="dash"), name="95% limit"))
    fig.add_trace(go.Scatter(x=n_grid, y=hi95, mode="lines", line=dict(color="orange", dash="dash"), showlegend=False))
    fig.add_trace(go.Scatter(x=n_grid, y=lo998, mode="lines", line=dict(color="red", dash="dash"), name="99.8% limit"))
    fig.add_trace(go.Scatter(x=n_grid, y=hi998, mode="lines", line=dict(color="red", dash="dash"), showlegend=False))

    outside_998 = (df["percentage"] > np.interp(df["denominator"], n_grid, hi998)) | (
        df["percentage"] < np.interp(df["denominator"], n_grid, lo998)
    )
    fig.add_trace(go.Scatter(
        x=df.loc[~outside_998, "denominator"], y=df.loc[~outside_998, "percentage"],
        mode="markers", marker=dict(color="steelblue"), name="Within limits",
        text=df.loc[~outside_998, "provider"], hovertemplate="%{text}<br>n=%{x}, %{y:.1f}%<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=df.loc[outside_998, "denominator"], y=df.loc[outside_998, "percentage"],
        mode="markers", marker=dict(color="crimson", size=10, symbol="diamond"), name="Outside 99.8% limit",
        text=df.loc[outside_998, "provider"], hovertemplate="%{text}<br>n=%{x}, %{y:.1f}%<extra></extra>",
    ))
    fig.update_layout(
        title=pi_labels[pi_key],
        xaxis_title="Denominator (cases per provider)",
        yaxis_title="%",
        height=550,
    )
    st.plotly_chart(fig, width='stretch')

    n_outliers = int(outside_998.sum())
    st.markdown(f"**{n_outliers} of {len(df)} providers** fall outside the 99.8% control limit (national rate: {overall_rate*100:.1f}%).")
    with st.expander("Show outlier providers"):
        st.dataframe(
            df.loc[outside_998, ["provider", "denominator", "percentage"]].sort_values("percentage", ascending=False),
            width='stretch',
        )
