# Prostate cancer inequalities in England: deprivation and ethnicity gradients

**Data:** NHS England NDRS Rapid Cancer Registration Data (RCRD), national monthly
counts, January 2018 – most recent complete month. Prostate cancer only (ICD-10 C61).
Source: https://nhsd-ndrs.shinyapps.io/rcrd/

**Method:** Quasi-binomial GLMs on monthly numerator/denominator counts, with a linear
time term to account for the strong secular trend (the 2020 COVID diagnostic dip and
subsequent recovery, visible in every chart). Deprivation is coded as an ordinal score
1–5 (1 = most deprived) to test for a dose-response gradient; ethnicity is modelled
categorically against a White reference group. Full odds ratios with 95% CIs:
[`model_results_odds_ratios.csv`](outputs/model_results_odds_ratios.csv). Charts:
[`outputs/`](outputs/).

## Headline findings

**Deprivation.** Men in the most deprived quintile are consistently less likely to be
diagnosed at an early stage (OR 1.16, 95% CI 1.12–1.19, least- vs most-deprived) and
less likely to receive radical (resection) treatment (OR 1.29, 95% CI 1.24–1.34). The
gradient is a genuine dose-response — each quintile step in the direction of less
deprivation increases the odds — and it persists after accounting for the national
time trend. Radiotherapy and systemic therapy show little to no deprivation gradient,
suggesting the inequality is concentrated in *presentation stage* and *access to
surgery*, not treatment modality generally.

**Ethnicity.** The pattern here is more complex and needs careful interpretation, not
a face-value reading:
- Black and Mixed/Other men show *higher* odds of early-stage diagnosis and resection
  than White men (early-stage OR 1.83 and 1.50 respectively; resection OR 1.60 and
  1.74).
- The same groups show *lower* odds of radiotherapy and systemic anti-cancer therapy.

Read naively, the first bullet looks like Black men have *better* access — that would
be the wrong conclusion. Black men in England are diagnosed with prostate cancer at
younger ages on average than White men (a well-established pattern, linked to
underlying incidence differences and PSA-testing/case-finding patterns), and younger
age at diagnosis is strongly associated with both earlier stage and a preference for
radical local treatment over radiotherapy/systemic therapy. **This dataset only
exposes marginal breakdowns — deprivation, ethnicity, and age are not cross-tabulated
in the public dashboard, so age-structure confounding cannot be adjusted for here.**
That is precisely the methodological problem the job description's first research
question names directly ("how can we best capture ethnicity, deprivation and regional
characteristics in the available linked data?") — with patient-level linked data
(as NPCA holds internally), the fix is straightforward: include age (and ideally
comorbidity, PSA at diagnosis, and stage) as covariates in a multilevel model with
patients nested in diagnosing trust, rather than comparing unadjusted marginals.

## Limitations (by design, not oversight)

- **No cross-tabulation.** Deprivation and ethnicity effects are estimated in
  separate models on separate marginal tables; a joint model (e.g. deprivation ×
  ethnicity × age) is not possible from this public aggregate feed.
- **No region/trust breakdown** in the national demographic file — regional
  variation is addressed separately using NPCA's own risk-adjusted trust-level data
  in the [dashboard project](../dashboard/).
- **Quasi-binomial, not multilevel.** With patient-level data, a multilevel logistic
  model (patients nested in diagnosing trust/SMDT, as NPCA's own risk-adjustment
  methodology already does — see `PI5_90-day_Trust_Results_ENG` risk-adjusting for
  "age, comorbidity, socio-economic status and prostate cancer stage") would be the
  natural next step and would resolve the confounding above.
- **"Unknown" ethnicity excluded** from the ethnicity model (16k diagnoses, ~9% of
  the total) — coding completeness for ethnicity is itself a data-quality issue worth
  flagging, and is discussed candidly in NPCA's own methodology supplement.

## Reproduce

```
cd inequalities-analysis
python 01_load_data.py    # sanity-check aggregate loads
python 02_analysis.py     # fits all models, writes outputs/
```
