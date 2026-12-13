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
.venv/bin/python -m herd.sens     # one-at-a-time sensitivity, console only
```

## Layout

- `src/herd/` model, CSV export, sensitivity
- `data/processed/` generated CSVs (do not edit by hand)
- `docs/` assumptions register and prototype findings
- `tests/` pytest
- `model/` Excel model (to come)
- `powerbi/` dashboard
- `private/` never committed
