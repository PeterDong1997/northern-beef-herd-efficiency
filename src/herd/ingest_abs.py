"""Download the ABS all groups CPI (quarterly index, Australia) and write the committed CSV.

    python -m herd.ingest_abs

Source: Australian Bureau of Statistics, Consumer Price Index, Australia (dataflow ABS,CPI,2.0.0), CC BY 4.0.
The series key is 1.10001.10.50.Q: measure 1 (index numbers), all groups CPI, original series, Australia,
quarterly. The API flags this dataflow as "NonProductionDataflow"; the series is used only to deflate prices
for the stress test. The ingest stops with a clear message if the key or the structure changes.
"""
import csv
import io
import re
from datetime import date
from pathlib import Path

from herd import _http

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "external" / "abs_cpi_all_groups_quarterly.csv"
SERIES_KEY = "1.10001.10.50.Q"   # P08
URL = f"https://data.api.abs.gov.au/rest/data/ABS,CPI,2.0.0/{SERIES_KEY}?startPeriod=2009-Q1"
HEADERS = {"Accept": "application/vnd.sdmx.data+csv"}
EXPECT_COLUMNS = ["DATAFLOW", "MEASURE", "INDEX", "TSEST", "REGION", "FREQ", "TIME_PERIOD", "OBS_VALUE",
                  "UNIT_MEASURE", "OBS_STATUS", "DECIMALS", "OBS_COMMENT", "BASE_PERIOD"]
EXPECT_CODES = {"MEASURE": "1", "INDEX": "10001", "TSEST": "10", "REGION": "50", "FREQ": "Q", "UNIT_MEASURE": "IN"}
OUT_COLUMNS = ["quarter", "cpi_index", "base_period", "retrieved"]


class StructureError(RuntimeError):
    """The series key or the layout of the ABS response is not what this module was written for."""


def parse(text, retrieved, min_quarters=40):
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != EXPECT_COLUMNS:
        raise StructureError(f"ABS CPI response columns changed: {reader.fieldnames}, expected {EXPECT_COLUMNS}. "
                             f"Check the dataflow structure for ABS,CPI,2.0.0 before using series {SERIES_KEY}.")
    rows = []
    for r in reader:
        if not r["DATAFLOW"].startswith("ABS:CPI("):
            raise StructureError(f"unexpected dataflow {r['DATAFLOW']!r}")
        for col, code in EXPECT_CODES.items():
            if r[col] != code:
                raise StructureError(f"series key changed: {col} is {r[col]!r}, expected {code!r} (key {SERIES_KEY})")
        if not re.fullmatch(r"\d{4}-Q[1-4]", r["TIME_PERIOD"]):
            raise StructureError(f"unexpected period {r['TIME_PERIOD']!r}")
        rows.append((r["TIME_PERIOD"], float(r["OBS_VALUE"]), r["BASE_PERIOD"], retrieved))
    if len(rows) < min_quarters:
        raise StructureError(f"only {len(rows)} quarters returned; expected at least {min_quarters}")
    rows.sort()
    quarters = [(int(q[:4]), int(q[-1])) for q, *_ in rows]
    for (y0, q0), (y1, q1) in zip(quarters, quarters[1:]):
        if (y1 * 4 + q1) - (y0 * 4 + q0) != 1:
            raise StructureError(f"gap in the quarterly series between {y0}-Q{q0} and {y1}-Q{q1}")
    if len({r[2] for r in rows}) != 1:
        raise StructureError("the index base period changed within the series")
    return rows


def main():
    rows = parse(_http.get_bytes(URL, HEADERS).decode("utf-8"), date.today().isoformat())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(OUT_COLUMNS)
        w.writerows(rows)
    print(f"{len(rows)} quarters, {rows[0][0]} to {rows[-1][0]}")


if __name__ == "__main__":
    main()
