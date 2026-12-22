# Northern beef herd efficiency

Steady-state herd model plus enteric methane for a representative northern breeding enterprise.

## Rules

1. Every model parameter must have an ID in `docs/assumptions_register.md`, with a source or an explicit "assumption" status.
2. Label simulated or representative data as such, in data folders, charts, dashboards and written outputs. No output describes a real business's performance.
3. No employer names (or their brands or property names) anywhere outside `private/`. This includes code, docs, data, file names and commit messages.
4. Use Australian English.
5. Report deltas between scenarios, not absolute profit.
6. No MLA data, raw or summarised, and no figure derived from it, in anything committed (MLA terms: personal use). MLA tables, marts and results stay local and gitignored. ABARES and ABS CPI data (CC BY 4.0) may be committed with attribution.

7. **.pbix and screenshots:** `powerbi/northern_beef_herd_efficiency.pbix` is tracked, and a refresh with local MLA marts embeds MLA data in it. Any .pbix or screenshot to be committed must come from a fresh clone with no `data/marts/v_price_*.csv`, and the two price visuals must be empty.

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest -q
.venv/bin/python -m herd.export   # regenerates data/processed/*.csv
.venv/bin/python -m herd.warehouse # rebuilds data/warehouse/herd.duckdb and data/marts/*.csv from data/processed
.venv/bin/python -m herd.powerbi   # rewrites the Power BI project (only after a column change)
.venv/bin/python -m herd.sens     # one-at-a-time sensitivity, console only
.venv/bin/python -m herd.ingest_abares  # ABARES regional survey subset -> data/external/ (network, CC BY 4.0)
.venv/bin/python -m herd.ingest_abs     # ABS all groups CPI -> data/external/ (network, CC BY 4.0)
.venv/bin/python -m herd.ingest_mla     # MLA price indicators -> data/raw/mla/ (network, local only, personal use)
.venv/bin/python -m herd.market         # prints the local MLA comparison from the warehouse (not for publication)
```

## Layout

- `src/herd/` model, CSV export, sensitivity, DuckDB warehouse (`warehouse.py`), ingest commands (`ingest_*.py`), market and survey checks (`market.py`)
- `data/processed/` generated CSVs (do not edit by hand)
- `data/marts/` reporting views exported by the warehouse; Power BI reads these (do not edit by hand)
- `data/warehouse/` DuckDB file, rebuilt from source and not committed
- `data/external/` public survey and CPI data (ABARES, ABS; committed, real statistics, not modelled)
- `data/raw/` downloaded source files (gitignored); `data/local/` local MLA outputs (gitignored)
- `sql/` star schema, load, views and data checks; `*_mla.sql` files build the local-only MLA tables
- `docs/` assumptions register and model development notes
- `tests/` pytest; `tests/fixtures/` recorded ABARES and ABS rows (real) and synthetic MLA files; no network calls in tests or CI
- `powerbi/` dashboard
- `private/` never committed
