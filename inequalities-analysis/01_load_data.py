"""
Load and reshape NHS England Rapid Cancer Registration Data (RCRD) for prostate cancer.
Source: NDRS RCRD dashboard (https://nhsd-ndrs.shinyapps.io/rcrd/), England, Jan 2018 onwards.
"""
import pandas as pd
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

def load_metric(path, breakdown, metric=None):
    df = pd.read_csv(path)
    df = df[df["Breakdown"] == breakdown].copy()
    if metric:
        df = df[df["Metric"] == metric].copy()
    df["date"] = pd.to_datetime(df["Date"], format="%b %Y")
    return df


def build_early_stage(breakdown):
    df = load_metric(DATA / "prostate_early_stage.csv", breakdown)
    df = df.rename(columns={"Numerator": "early_stage_n", "Denominator": "diagnosed_n", "Statistic": "early_stage_pct"})
    cols = ["date", "Demographic", "Data completeness", "early_stage_n", "diagnosed_n", "early_stage_pct"]
    return df[cols].rename(columns={"Demographic": "group"})


def build_treatment(breakdown, metric):
    df = load_metric(DATA / "prostate_treatment.csv", breakdown, metric)
    df = df.rename(columns={"Numerator": "treated_n", "Denominator": "eligible_n", "Statistic": "treated_pct"})
    cols = ["date", "Demographic", "Data completeness", "treated_n", "eligible_n", "treated_pct"]
    return df[cols].rename(columns={"Demographic": "group"})


def build_route_to_diagnosis(breakdown="Route to Diagnosis"):
    """Emergency presentation share, by deprivation/ethnicity -- an access/lateness proxy."""
    df = load_metric(DATA / "prostate_incidence.csv", "Deprivation" if breakdown == "Deprivation" else "Ethnicity",
                      metric="New cancer diagnoses (observed)")
    return df


if __name__ == "__main__":
    for name, breakdown in [("Deprivation", "Deprivation"), ("Ethnicity", "Ethnicity")]:
        es = build_early_stage(breakdown)
        print(f"\n=== Early stage, by {name} ===")
        print(es.groupby("group")[["early_stage_n", "diagnosed_n"]].sum())

        for metric in ["Tumour resection proportion", "Radiotherapy proportion", "Systemic anti-cancer therapy proportion"]:
            tr = build_treatment(breakdown, metric)
            print(f"\n=== {metric}, by {name} ===")
            print(tr.groupby("group")[["treated_n", "eligible_n"]].sum())
