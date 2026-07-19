"""
Parse NPCA State of the Nation 2025 Data Tables (trust/cancer-alliance/SMDT level
performance indicators) into tidy dataframes for the dashboard.

Source: https://www.natcan.org.uk/wp-content/uploads/2025/10/NPCA-SotN-2025-Data-Tables.xlsx
"""
import openpyxl
import pandas as pd
from pathlib import Path
from functools import lru_cache

XLSX = Path(__file__).resolve().parent.parent / "data" / "NPCA-SotN-2025-Data-Tables.xlsx"

PI_SHEETS = {
    "PI1": ("PI1_M1_SMDT_Results_ENG", "Proportion of men diagnosed with metastatic disease"),
    "PI2": ("PI2_Over_SMDT_Results_ENG", "Proportion of low-risk men undergoing radical treatment (overtreatment)"),
    "PI3": ("PI3_Under_SMDT_Results_ENG", "Proportion of high-risk men not receiving radical treatment (undertreatment)"),
    "PI4_u75": ("PI4_SACT_Under75_Results_ENG", "Systemic treatment intensification within 12 months, under 75"),
    "PI4_o75": ("PI4_SACT_Over75_Results_ENG", "Systemic treatment intensification within 12 months, 75+"),
    "PI5": ("PI5_90-day_Trust_Results_ENG", "Emergency readmission within 90 days of radical prostatectomy"),
    "PI6": ("PI6_RP_comp_Trust_Results_ENG", "GU complication within 2 years of radical prostatectomy"),
    "PI7": ("PI7_RT_GIcomp_Trust_Results_ENG", "GI complication within 2 years of radical radiotherapy"),
    "PI8": ("PI8_RT_GUcomp_Trust_Results_ENG", "GU complication within 2 years of radical radiotherapy"),
}


def _read_metadata(ws):
    meta = {}
    for row in ws.iter_rows(min_row=2, max_row=6, values_only=True):
        text = row[1]
        if not text:
            continue
        if text.startswith("Performance indicator"):
            meta["indicator"] = text.split(":", 1)[1].strip()
        elif text.startswith("Time period"):
            meta["time_period"] = text.split(":", 1)[1].strip()
        elif text.startswith("Reporting level"):
            meta["reporting_level"] = text.split(":", 1)[1].strip()
        elif text.startswith("Risk adjusted"):
            meta["risk_adjusted"] = text.split(":", 1)[1].strip()
    return meta


@lru_cache(maxsize=None)
def load_pi(pi_key):
    sheet_name, label = PI_SHEETS[pi_key]
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    ws = wb[sheet_name]
    meta = _read_metadata(ws)
    meta["label"] = label

    rows = list(ws.iter_rows(values_only=True))
    header_row = rows[7][1:]  # row index 7 = 8th row, skip leading None col
    header = [h for h in header_row if h is not None]
    n_cols = len(header)

    data = []
    for row in rows[8:]:
        vals = row[1:1 + n_cols]
        if vals[0] is None:
            continue
        data.append(vals)

    df = pd.DataFrame(data, columns=header)
    # normalise column names across sheets
    rename = {}
    for c in df.columns:
        if c.startswith("Trust Name") or c.startswith("Specialist Multidisciplinary Team Name"):
            rename[c] = "provider"
        elif c.startswith("Trust Code"):
            rename[c] = "trust_code"
        elif c.startswith("Cancer Alliance Name"):
            rename[c] = "cancer_alliance"
        elif c.startswith("Denominator"):
            rename[c] = "denominator"
        elif c.startswith("Adjusted percentage") or c.startswith("Unadjusted percentage"):
            rename[c] = "percentage"
    df = df.rename(columns=rename)
    df["percentage"] = pd.to_numeric(df["percentage"], errors="coerce")
    df["denominator"] = pd.to_numeric(df["denominator"], errors="coerce")
    df = df.dropna(subset=["percentage", "denominator"])
    df = df[df["denominator"] > 0]
    return df, meta


def funnel_limits(denominators, overall_rate, z=1.96):
    """Simple binomial funnel control limits around the overall (national) rate."""
    import numpy as np
    n = np.sort(np.unique(denominators))
    se = np.sqrt(overall_rate * (1 - overall_rate) / n)
    lo = np.clip((overall_rate - z * se) * 100, 0, 100)
    hi = np.clip((overall_rate + z * se) * 100, 0, 100)
    return n, lo, hi
