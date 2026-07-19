"""
Re-download NHS England NDRS RCRD source files and filter to prostate cancer only.
The full England (all cancer sites) files are ~70MB combined and are not committed to
this repo -- only the prostate-filtered outputs (prostate_*.csv) are. Run this script to
regenerate them, or to pull a fresher month of data.
"""
import csv
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

SOURCES = {
    "Incidence_statistics_England.csv": "https://nhsd-ndrs.shinyapps.io/rcrd/Incidence_statistics_England.csv",
    "Early_stage_statistics_England.csv": "https://nhsd-ndrs.shinyapps.io/rcrd/Early_stage_statistics_England.csv",
    "Treatment_statistics_England.csv": "https://nhsd-ndrs.shinyapps.io/rcrd/Treatment_statistics_England.csv",
}

FILTER_MAP = {
    "Incidence_statistics_England.csv": "prostate_incidence.csv",
    "Early_stage_statistics_England.csv": "prostate_early_stage.csv",
    "Treatment_statistics_England.csv": "prostate_treatment.csv",
}


def download(name, url):
    dest = HERE / name
    print(f"Downloading {url} -> {dest}")
    urllib.request.urlretrieve(url, dest)
    return dest


def filter_prostate(src_path, out_name):
    out_path = HERE / out_name
    with open(src_path, encoding="utf-8") as f, open(out_path, "w", encoding="utf-8", newline="") as out:
        r = csv.reader(f)
        w = csv.writer(out)
        header = next(r)
        w.writerow(header)
        n = 0
        for row in r:
            if row[3] == "Prostate":  # 'Cancer group' column
                w.writerow(row)
                n += 1
    print(f"  {out_name}: {n} rows")


if __name__ == "__main__":
    for name, url in SOURCES.items():
        path = download(name, url)
        filter_prostate(path, FILTER_MAP[name])
        path.unlink()  # drop the large all-cancer file, keep only the prostate filter
