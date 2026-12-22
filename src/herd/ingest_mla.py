"""Pull MLA cattle price indicators (daily, from 2010) into data/raw/mla/. Network access happens here only.

    python -m herd.ingest_mla            # new calendar years, plus the current year again
    python -m herd.ingest_mla --refresh  # every year again

Source: MLA Statistics API (https://api-mlastatistics.mla.com.au). MLA's Market Reports, Data and Information
Terms of Use limit the data to personal use, so data/raw/ is gitignored and nothing from MLA is committed
(docs/development_notes.md, "Market data and survey comparison"). Reproduced courtesy of Meat & Livestock
Australia Limited - www.mla.com.au
"""
import argparse
import json
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from herd import _http

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "mla"
BASE_URL = "https://api-mlastatistics.mla.com.au"
# P01: the cattle indicators used, by MLA indicator ID
INDICATORS = {0: "Eastern Young Cattle Indicator", 2: "National Restocker Yearling Steer Indicator",
              3: "National Feeder Steer Indicator", 12: "National Restocker Yearling Heifer Indicator",
              13: "National Processor Cow Indicator", 14: "National Young Cattle Indicator"}
FIRST_YEAR = 2010             # P02
PAUSE = 1.0                   # seconds between calls, a courtesy to the service (not a model parameter)
FIELDS = ("calendar_date", "species_id", "indicator_id", "indicator_desc", "indicator_units",
          "head_count", "indicator_value")


class StructureError(RuntimeError):
    """The API no longer returns what this module expects."""


def check_payload(payload, what):
    """Raise a clear error if a response is not the structure this module was written for."""
    if not isinstance(payload, dict) or "data" not in payload:
        raise StructureError(f"MLA API {what}: expected an object with a 'data' list, got {str(payload)[:120]!r}")
    if not isinstance(payload["data"], list):
        raise StructureError(f"MLA API {what}: 'data' is not a list ({type(payload['data']).__name__})")
    return payload


def check_row(row):
    missing = [f for f in FIELDS if f not in row]
    if missing:
        raise StructureError(f"MLA API row lacks fields {missing}; found {sorted(row)}")


def get_json(path, params, fetch=_http.get_bytes):
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return json.loads(fetch(f"{BASE_URL}{path}" + (f"?{query}" if query else "")))


def read_indicators(fetch=_http.get_bytes):
    rows = check_payload(get_json("/indicator", {}, fetch), "/indicator")["data"]
    by_id = {r["indicator_id"]: r for r in rows}
    for i, name in INDICATORS.items():
        if i not in by_id or by_id[i]["indicator_desc"] != name:
            raise StructureError(f"indicator {i} is not {name!r} any more (found {by_id.get(i)})")
    return by_id


def fetch_window(indicator, start, end, fetch=_http.get_bytes, pause=PAUSE, sleep=time.sleep):
    """All rows for one indicator between two dates, following the pages."""
    rows, page, total = [], 1, None
    while True:
        payload = check_payload(get_json("/report/5", {"indicatorID": indicator, "fromDate": start,
                                                      "toDate": end, "page": page}, fetch), "/report/5")
        if "total number rows" not in payload:
            raise StructureError("MLA API /report/5 has no 'total number rows' field")
        total = payload["total number rows"]
        for r in payload["data"]:
            check_row(r)
        rows += payload["data"]
        if not payload["data"] or len(rows) >= total:
            break
        page += 1
        sleep(pause)
    if len(rows) != total:
        raise StructureError(f"indicator {indicator} {start} to {end}: {len(rows)} rows against {total} reported")
    return rows


def latest_date(fetch=_http.get_bytes, today=None, sleep=time.sleep, max_back=14):
    """Latest date with data for indicator 2. A toDate on or after today returns HTTP 500, so probe back from yesterday."""
    day = (today or date.today()) - timedelta(days=1)
    for _ in range(max_back):
        try:
            rows = get_json("/report/5", {"indicatorID": 2, "fromDate": day, "toDate": day}, fetch)["data"]
            if rows:
                return day
        except _http.HttpError as e:
            if e.status != 500:
                raise
        day -= timedelta(days=1)
        sleep(PAUSE)
    raise StructureError(f"no data for indicator 2 in the {max_back} days before today")


def windows(last):
    """(year, start, end) per calendar year, the last ending on the latest published date."""
    return [(y, date(y, 1, 1), min(date(y, 12, 31), last)) for y in range(FIRST_YEAR, last.year + 1)]


def save_window(indicator, year, start, end, rows, retrieved, raw=RAW):
    raw.mkdir(parents=True, exist_ok=True)
    path = raw / f"indicator_{indicator:02d}_{year}.json"   # one file per window: a re-run overwrites, never duplicates
    path.write_text(json.dumps({"retrieved_at": retrieved, "indicator_id": indicator, "from": str(start),
                                "to": str(end), "total number rows": len(rows), "data": rows}), encoding="utf-8")
    return path


def read_raw(raw=RAW):
    """All saved rows, one per (indicator_id, calendar_date); a later retrieval wins."""
    import pandas as pd
    frames = []
    for p in sorted(raw.glob("indicator_*.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        df = pd.DataFrame(doc["data"], columns=list(FIELDS))
        df["retrieved_at"] = doc["retrieved_at"]
        frames.append(df)
    if not frames:
        return pd.DataFrame(columns=[*FIELDS, "retrieved_at"])
    df = pd.concat(frames).sort_values("retrieved_at")
    df = df.drop_duplicates(["indicator_id", "calendar_date"], keep="last")
    return df.sort_values(["indicator_id", "calendar_date"]).reset_index(drop=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="pull every year again")
    args = ap.parse_args(argv)
    read_indicators()
    last = latest_date()
    print(f"latest published date for indicator 2: {last}")
    retrieved = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for year, start, end in windows(last):
        for ind in INDICATORS:
            path = RAW / f"indicator_{ind:02d}_{year}.json"
            if path.exists() and year < last.year and not args.refresh:
                continue
            time.sleep(PAUSE)
            rows = fetch_window(ind, start, end)
            save_window(ind, year, start, end, rows, retrieved)
            print(f"indicator {ind:2d} {year}: {len(rows)} rows")
    df = read_raw()
    print(f"{len(df)} rows in {df.indicator_id.nunique()} indicators, {df.calendar_date.min()} to {df.calendar_date.max()}")


if __name__ == "__main__":
    main()
