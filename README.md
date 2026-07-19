# Prostate cancer care in England — a two-part portfolio

<!-- Live demo badge: added once the dashboard is deployed to Streamlit Community Cloud, see Future work. -->

Built to align with the [NPCA / Prostate Cancer UK / NATCAN Data Scientist role](https://www.natcan.org.uk/)
at the Royal College of Surgeons of England. Everything here runs on **public data only**
(no linked patient-level data was accessed) — it's a demonstration of the analytical and
technical approach, not a substitute for it.

## What's here

| Folder | What it is | Job description criteria it targets |
|---|---|---|
| [`inequalities-analysis/`](inequalities-analysis/) | Regression analysis of deprivation and ethnicity gradients in prostate cancer stage-at-diagnosis and treatment access, England 2018–present | The essential research questions named directly in the JD: *"How can we best capture ethnicity, deprivation and regional characteristics in the available linked data?"* and *"What is the impact of deprivation, ethnicity and health service region on access to treatment?"* |
| [`dashboard/`](dashboard/) | Streamlit app: (1) the same inequality trends, interactive; (2) risk-adjusted funnel plots of NPCA's own published performance indicators, by trust/SMDT | "Automated reports, dashboards and data visualisations to support local quality improvement" — the JD's own phrasing — and mirrors the purpose of NPCA's real dashboard ([rcs-ceu.shinyapps.io/NPCA](https://rcs-ceu.shinyapps.io/NPCA/)) |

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

## How each JD criterion maps to a concrete deliverable

**Essential — "Experience of undertaking analyses using large complex datasets in a
statistical package"** → `inequalities-analysis/02_analysis.py`, quasi-binomial GLMs across
8 outcome/breakdown combinations, ~200k monthly rows in the raw source files.

**Essential — "Strong statistical analysis skills, including multivariable regression
analyses"** → same script: deprivation modelled as an ordinal dose-response term, ethnicity
as categorical against a reference group, both adjusted for a national secular time trend.

**Essential — "Proven ability to communicate statistical concepts and results to
non-statisticians"** → [`inequalities-analysis/RESULTS.md`](inequalities-analysis/RESULTS.md)
deliberately does *not* stop at reporting odds ratios: it explains why the raw ethnicity
result is easy to misread, and names the specific confounder (age structure) responsible.

**Desirable — "Understanding of advanced statistical techniques such as... multilevel
modelling"** → RESULTS.md's limitations section states explicitly what a multilevel model
with patient-level linked data would add here, and why the marginal-only public data
can't support it — grounded in NPCA's own stated risk-adjustment variables (age, comorbidity,
socio-economic status, cancer stage/risk), which I read directly out of their published
methodology.

**Desirable — "Data visualisation skills"** and the JD's own duty — *"contributing to
developing automated reports, dashboards and data visualisations to support local
quality improvement"* → `dashboard/app.py`: funnel plots with proper binomial control
limits (95%/99.8%), the same statistical logic NHS audits use to flag true outliers
rather than noise.

**Desirable — "Experience of analysing routine national datasets such as Hospital Episode
Statistics or Cancer Registry data"** → both data sources here are exactly that class of
dataset (NDRS Cancer Registry outputs; NPCA's own audit extract).

## Quick start

```bash
pip install -r requirements.txt

# Reproduce the regression analysis
cd inequalities-analysis
python 01_load_data.py
python 02_analysis.py     # writes outputs/*.png and model_results_odds_ratios.csv

# Run the dashboard
cd ../dashboard
streamlit run app.py
```

## Honest limitations

This is a two-day public-data project, not a finished audit. The main methodological
gap — no cross-tabulation between deprivation, ethnicity, age, and region in the public
feed — is discussed candidly in `inequalities-analysis/RESULTS.md` rather than glossed
over, because recognising what a dataset *can't* tell you is as much a part of this job
as running the model.

## Future work

- **Rebuild the dashboard in R + Shiny.** NPCA's own live dashboard
  ([rcs-ceu.shinyapps.io/NPCA](https://rcs-ceu.shinyapps.io/NPCA/)) is Shiny — this
  project used Python/Streamlit only because R wasn't set up on the machine it was
  built on under a two-day deadline. Re-implementing `dashboard/app.py` in Shiny is the
  natural next step, both to match NATCAN's actual tech stack and to compare the two
  ecosystems directly.
- Deploy the Streamlit dashboard to Streamlit Community Cloud for a live, clickable
  demo link (badge to follow once deployed).
- Fit a proper multilevel/multivariable model once patient-level linked data (age,
  comorbidity, stage, deprivation, ethnicity, trust — all on the same patient) is
  available, resolving the age-confounding limitation flagged in
  [`inequalities-analysis/RESULTS.md`](inequalities-analysis/RESULTS.md).
- Extend the funnel-plot dashboard tab to all 8 NPCA performance indicators over time
  (currently a snapshot per indicator, not a trend).
- Add unit tests for the GLM pipeline and the funnel-plot control-limit calculations,
  mirroring the test coverage in the sign-up funnel and NL2SQL projects.
