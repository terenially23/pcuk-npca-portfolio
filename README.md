# Prostate Cancer Inequalities & Audit Analytics

<p align="center">
  <a href="https://prostate-cancer-inequalities-analytics-tlly23.streamlit.app/">
    <img src="https://img.shields.io/badge/Live%20Demo-Open%20Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Live Demo">
  </a>
</p>

A public-data health analytics project in two parts: a regression analysis of
deprivation and ethnicity gradients in prostate cancer care in England, and an
audit-style dashboard — built twice, once in Python/Streamlit and once in
R/Shiny — that surfaces risk-adjusted variation between hospital providers.
Built entirely on public NHS data — no linked patient-level data was accessed.

## The problem

Two questions national cancer audits care about:

1. Does where you live, or your ethnic background, change how early your prostate
   cancer is caught or what treatment you get?
2. Is the variation between hospitals in treatment outcomes just noise, or a real
   signal worth investigating?

This project answers both using two public datasets: NHS England's Rapid Cancer
Registration Data (national monthly counts by deprivation/ethnicity, 2018–present)
and the National Prostate Cancer Audit's own published, risk-adjusted trust-level
performance data.

## What's here

| Folder | What it does |
|---|---|
| [`inequalities-analysis/`](inequalities-analysis/) | Quasi-binomial regression of deprivation and ethnicity gradients in stage-at-diagnosis and treatment access, with a candid discussion of a real confounding trap in the ethnicity result |
| [`dashboard/`](dashboard/) | Streamlit app (Python): (1) the same inequality trends, interactive; (2) risk-adjusted funnel plots of published provider-level performance indicators, flagging statistical outliers for quality improvement |
| [`dashboard-r-shiny/`](dashboard-r-shiny/) | The same dashboard, re-implemented in R + Shiny — matching the framework NPCA's own real dashboard is built in |

## Key finding

There's a persistent, real deprivation gradient: men in the most deprived areas of
England are diagnosed later and are less likely to receive surgery (OR 1.16 and 1.29
respectively, comparing least- to most-deprived quintile). The ethnicity result looks
different at face value — Black men appear to have *better* access on some measures —
but that's very likely an artifact of an age-structure confounder the public data can't
adjust for, not a real effect. Getting that distinction right, rather than reporting
the raw number, is the actual point of the analysis. Full write-up:
[`inequalities-analysis/RESULTS.md`](inequalities-analysis/RESULTS.md).

## Data sources (both public)

- **NHS England NDRS Rapid Cancer Registration Data (RCRD)** — national monthly counts
  by deprivation quintile, ethnicity, stage at diagnosis, and treatment, prostate cancer
  only. Downloaded from the [stable machine-readable CSV endpoints](https://nhsd-ndrs.shinyapps.io/rcrd/)
  behind the public dashboard, not scraped from the interactive tool.
- **NPCA State of the Nation Report 2025 — Data Tables** — risk-adjusted, trust/SMDT-level
  results for all 8 published performance indicators (metastatic diagnosis, over/under-treatment,
  systemic treatment intensification, 90-day readmission, surgical/radiotherapy complications).

Prostate-filtered CSVs are in [`data/`](data/) (`prostate_*.csv`). The full England-wide
RCRD extracts (all cancer types, ~70MB combined) aren't committed — regenerate them with
[`data/00_download_and_filter.py`](data/00_download_and_filter.py), which re-downloads from
the stable URLs above and re-applies the prostate filter.

## Design notes

- Deprivation is modelled as an ordinal dose-response term (quintile 1–5); ethnicity is
  categorical against a White reference group — both adjusted for a national secular
  time trend (there's a sharp, visible COVID diagnostic dip in every chart).
  Quasi-binomial GLMs on monthly numerator/denominator counts, not per-patient rows,
  since the public feed only exposes aggregate counts.
- The funnel plots use proper binomial control limits (95%/99.8%) rather than a fixed
  threshold — the same logic NHS clinical audits use to separate real outliers from
  sampling noise in small-denominator providers.
- A plain-language version of the inequalities findings, without any statistical
  jargon, is in [`LAY_SUMMARY.md`](LAY_SUMMARY.md).

## Quick start

The regression analysis and both dashboards are independent — pick whichever
stack you want to try. Python (`dashboard/`) and R (`dashboard-r-shiny/`) read
the same public data and produce the same two views.

```bash
pip install -r requirements.txt

# Reproduce the regression analysis
cd inequalities-analysis
python 01_load_data.py
python 02_analysis.py     # writes outputs/*.png and model_results_odds_ratios.csv

# Run the dashboard (Python / Streamlit)
cd ../dashboard
streamlit run app.py
```

```r
# Run the dashboard (R / Shiny) — from dashboard-r-shiny/
install.packages(c("shiny", "plotly", "DT", "dplyr", "openxlsx"))
shiny::runApp(".")
```

## Honest limitations

This is a two-day public-data project, not a finished audit. The main methodological
gap — no cross-tabulation between deprivation, ethnicity, age, and region in the public
feed — is discussed candidly in `inequalities-analysis/RESULTS.md` rather than glossed
over, because recognising what a dataset *can't* tell you matters as much as running
the model.

## Future work

- ~~**Rebuild the dashboard in R + Shiny.** The real National Prostate Cancer Audit
  dashboard is built in Shiny — this project used Python/Streamlit only because R
  wasn't set up on the machine it was built on under a two-day deadline.~~
  **✅ Done (22/07/2026)** — [`dashboard-r-shiny/`](dashboard-r-shiny/), same two views,
  re-implemented in R + Shiny + plotly.
- ~~Deploy the Streamlit dashboard to Streamlit Community Cloud for a live, clickable
  demo link (badge to follow once deployed).~~
  **✅ Done (19/07/2026)** — [live demo](https://prostate-cancer-inequalities-analytics-tlly23.streamlit.app/)
- Deploy `dashboard-r-shiny/` to shinyapps.io for a live R demo link, mirroring the
  Streamlit deployment above.
- Fit a proper multilevel/multivariable model once patient-level linked data (age,
  comorbidity, stage, deprivation, ethnicity, trust — all on the same patient) is
  available, resolving the age-confounding limitation flagged in
  [`inequalities-analysis/RESULTS.md`](inequalities-analysis/RESULTS.md).
- Extend the funnel-plot dashboard tab to all 8 performance indicators over time
  (currently a snapshot per indicator, not a trend).
- Add unit tests for the GLM pipeline and the funnel-plot control-limit calculations,
  mirroring the test coverage in the sign-up funnel and NL2SQL projects.
