# Northern beef herd efficiency

Steady-state herd model plus enteric methane for a representative northern breeding enterprise.

## Rules

1. Every model parameter must have an ID in `docs/assumptions_register.md`, with a source or an explicit "assumption" status.
2. Label simulated or representative data as such, in data folders, charts, dashboards and written outputs. No output describes a real business's performance.
3. No employer names (or their brands or property names) anywhere outside `private/`. This includes code, docs, data, file names and commit messages.
4. Use Australian English.
5. Report deltas between scenarios, not absolute profit.

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest -q
.venv/bin/python -m herd.export   # regenerates data/processed/*.csv
.venv/bin/python -m herd.warehouse # rebuilds data/warehouse/herd.duckdb and data/marts/*.csv from data/processed
.venv/bin/python -m herd.powerbi   # rewrites the Power BI project (only after a column change)
.venv/bin/python -m herd.sens     # one-at-a-time sensitivity, console only
```

## Layout

- `src/herd/` model, CSV export, sensitivity, DuckDB warehouse (`warehouse.py`)
- `data/processed/` generated CSVs (do not edit by hand)
- `data/marts/` reporting views exported by the warehouse; Power BI reads these (do not edit by hand)
- `data/warehouse/` DuckDB file, rebuilt from source and not committed
- `sql/` star schema, load, views and data checks
- `docs/` assumptions register and model development notes
- `tests/` pytest
- `powerbi/` dashboard
- `private/` never committed
