"""Download the ABARES Farm Data Portal regional historical estimates and keep the NT and Queensland subset.

    python -m herd.ingest_abares

Source: ABARES Farm Data Portal, regional historical estimates (fdp-regional-historical.csv), Department of
Agriculture, Fisheries and Forestry. CC BY 4.0 (agriculture.gov.au/copyright). The full file goes to
data/raw/abares/ (gitignored); the subset goes to data/external/abares_regional_nt_qld.csv (committed).
"""
from datetime import date
from pathlib import Path

import pandas as pd

from herd import _http

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "abares" / "fdp-regional-historical.csv"
OUT = ROOT / "data" / "external" / "abares_regional_nt_qld.csv"
URL = "https://www.agriculture.gov.au/sites/default/files/documents/fdp-regional-historical.csv"
COLUMNS = ["Variable", "Year", "ABARES region", "Value", "RSE"]
# P05: the survey variables used (names exactly as in the file)
VARIABLES = ["Beef cattle receipts ($)", "Beef cattle sold (no.)", "Beef cattle transferred off farm (no.)",
             "Beef herd at 30 June (no.)", "Total cash costs ($)", "Total cash receipts ($)",
             "Farm cash income ($)", "Rate of return ex. capital appreciation (%)",
             "Area operated at 30 June (ha)", "Sample Contributing"]
STATES = ("NT ", "QLD ")
OUT_COLUMNS = ["region", "variable", "year", "value", "rse", "retrieved"]


class StructureError(RuntimeError):
    """The file no longer has the columns, variables or regions this module expects."""


def subset(df, retrieved):
    if list(df.columns) != COLUMNS:
        raise StructureError(f"ABARES file columns are {list(df.columns)}, expected {COLUMNS}")
    missing = [v for v in VARIABLES if v not in set(df.Variable)]
    if missing:
        raise StructureError(f"ABARES file lacks variables {missing}")
    if "NT Barkly Tablelands" not in set(df["ABARES region"]):
        raise StructureError("ABARES file lacks the region 'NT Barkly Tablelands'")
    keep = df[df.Variable.isin(VARIABLES) & df["ABARES region"].str.startswith(STATES)]
    out = keep.rename(columns={"ABARES region": "region", "Variable": "variable", "Year": "year",
                               "Value": "value", "RSE": "rse"}).assign(retrieved=retrieved)
    return out[OUT_COLUMNS].sort_values(["region", "variable", "year"]).reset_index(drop=True)


def main():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    RAW.write_bytes(_http.get_bytes(URL, timeout=180))
    out = subset(pd.read_csv(RAW), date.today().isoformat())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{len(out)} rows, {out.region.nunique()} regions, years {out.year.min()} to {out.year.max()}")


if __name__ == "__main__":
    main()
