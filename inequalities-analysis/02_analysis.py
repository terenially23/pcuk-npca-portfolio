"""
Prostate cancer inequalities analysis: deprivation and ethnicity gradients in
stage at diagnosis and treatment access, England, Jan 2018 - most recent complete month.

Data: NHS England NDRS Rapid Cancer Registration Data (RCRD), aggregate monthly
counts by deprivation quintile / ethnicity (marginal breakdowns, not cross-tabulated).

Models: quasi-binomial GLMs on monthly counts (numerator/denominator), covariate for
linear time trend, deprivation coded as an ordinal score (1=most deprived .. 5=least)
to test for a dose-response gradient, and ethnicity as categorical (White = reference).

Because the public dashboard exposes only marginal breakdowns (deprivation and
ethnicity are not cross-tabulated, and no case-mix/PSA/comorbidity data is available),
these models are unadjusted for confounding between the two -- a limitation discussed
in the writeup, and precisely the kind of "how do we best capture ethnicity,
deprivation and regional characteristics in the available linked data" question
NPCA's own data scientists work on with patient-level linked data.
"""
import pandas as pd
import numpy as np
import statsmodels.api as sm
import statsmodels.formula.api as smf
import matplotlib.pyplot as plt
from pathlib import Path
from importlib import import_module
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from importlib.machinery import SourceFileLoader
ld = SourceFileLoader("load_data", str(Path(__file__).resolve().parent / "01_load_data.py")).load_module()

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(exist_ok=True)

DEP_ORDER = ["1 - most deprived", "2", "3", "4", "5 - least deprived"]
DEP_SCORE = {g: i + 1 for i, g in enumerate(DEP_ORDER)}
ETH_ORDER = ["White", "Asian", "Black", "Mixed and Other"]  # Unknown excluded from modelling


def prep(df, group_order, group_col="group", exclude_unknown=True):
    df = df.copy()
    if exclude_unknown:
        df = df[df["group"] != "Unknown"]
    df = df[df["group"].isin(group_order)]
    df["group"] = pd.Categorical(df["group"], categories=group_order, ordered=True)
    df["t"] = (df["date"].dt.year - 2018) * 12 + df["date"].dt.month  # months since Jan 2018
    return df


def fit_binomial(df, n_col, d_col, use_score=False):
    d = df.copy()
    if use_score:
        d["dep_score"] = d["group"].map(DEP_SCORE)
        formula = f"{n_col} + I({d_col} - {n_col}) ~ dep_score + t"
    else:
        formula = f"{n_col} + I({d_col} - {n_col}) ~ C(group, Treatment(reference='White')) + t"
    model = smf.glm(
        formula,
        data=d,
        family=sm.families.Binomial(),
    )
    res = model.fit()
    # quasi-binomial style overdispersion-corrected SEs (Pearson chi2 / df)
    pearson_chi2 = np.sum(res.resid_pearson ** 2)
    dispersion = pearson_chi2 / res.df_resid
    return res, dispersion


def summarise_or(res, dispersion, label):
    params = res.params
    se = res.bse * np.sqrt(dispersion)
    or_ = np.exp(params)
    lo = np.exp(params - 1.96 * se)
    hi = np.exp(params + 1.96 * se)
    out = pd.DataFrame({"term": params.index, "OR": or_.values, "lo95": lo.values, "hi95": hi.values})
    out.insert(0, "outcome", label)
    return out


def run_outcome(build_fn, breakdown, n_col, d_col, label):
    df = build_fn(breakdown)
    if breakdown == "Deprivation":
        df = prep(df, DEP_ORDER)
        res, disp = fit_binomial(df, n_col, d_col, use_score=True)
    else:
        df = prep(df, ETH_ORDER)
        res, disp = fit_binomial(df, n_col, d_col, use_score=False)
    return summarise_or(res, disp, label), df


def main():
    results = []

    jobs = [
        ("Early-stage diagnosis (stage 1-2)", ld.build_early_stage, "early_stage_n", "diagnosed_n"),
        ("Radical treatment: resection", lambda b: ld.build_treatment(b, "Tumour resection proportion"), "treated_n", "eligible_n"),
        ("Radiotherapy", lambda b: ld.build_treatment(b, "Radiotherapy proportion"), "treated_n", "eligible_n"),
        ("Systemic anti-cancer therapy", lambda b: ld.build_treatment(b, "Systemic anti-cancer therapy proportion"), "treated_n", "eligible_n"),
    ]

    plot_data = {}
    for label, build_fn, n_col, d_col in jobs:
        for breakdown in ["Deprivation", "Ethnicity"]:
            summary, df = run_outcome(build_fn, breakdown, n_col, d_col, f"{label} ({breakdown})")
            results.append(summary)
            plot_data[(label, breakdown)] = df

    all_results = pd.concat(results, ignore_index=True)
    all_results.to_csv(OUT / "model_results_odds_ratios.csv", index=False)
    print(all_results.to_string(index=False))

    # --- Plots: crude proportion trends by group, one panel per outcome/breakdown ---
    for (label, breakdown), df in plot_data.items():
        n_col = "early_stage_n" if "Early" in label else "treated_n"
        d_col = "diagnosed_n" if "Early" in label else "eligible_n"
        order = DEP_ORDER if breakdown == "Deprivation" else ETH_ORDER

        fig, ax = plt.subplots(figsize=(8, 4.5))
        for g in order:
            sub = df[df["group"] == g].sort_values("date")
            pct = 100 * sub[n_col] / sub[d_col]
            ax.plot(sub["date"], pct.rolling(3, min_periods=1).mean(), label=g)
        ax.set_title(f"{label}\nby {breakdown.lower()}, England (3-month rolling average)")
        ax.set_ylabel("%")
        ax.legend(fontsize=8, loc="best")
        fig.tight_layout()
        fname = f"{label.split(' (')[0].replace(' ', '_').replace(':','')}_{breakdown}.png".lower()
        fig.savefig(OUT / fname, dpi=150)
        plt.close(fig)

    print(f"\nSaved {len(plot_data)} trend charts and model_results_odds_ratios.csv to {OUT}")


if __name__ == "__main__":
    main()
