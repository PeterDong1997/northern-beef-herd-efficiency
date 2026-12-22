# Model development notes

How the model changed, and the problems found along the way. The current results are in the [README](../README.md) and the [decision memo](decision_memo.md); figures quoted below for earlier versions are kept only to explain a change. Version numbers refer to the [assumptions register](assumptions_register.md), which notes what each version added.

All figures are modelled data for a representative Barkly breeding station, not the performance of any real business.

## How the model was built up

| Step | Register | What changed |
|---|---|---|
| First version | H, M, F, C, E | Steady-state cohort herd model at 50,000 AE with DCCEEW enteric methane, five scenarios, one-at-a-time sensitivity, the breeding and culling split, and the records checker on synthetic muster data. |
| Excel workbook | T, K, X | Workbook with a cost and net benefit calculator; stress test levels, user cost items and a check tolerance. |
| Emissions and value | Version 1.2: N, D, R | Full on-farm emissions (manure methane, nitrous oxide, diesel), supplement and live export settings, the economic layer and the published intensity benchmarks. |
| Year-by-year engine | Version 1.3: Y01 to Y08, G | The 30-year engine and the Northern Gulf reproduction. |
| Interventions | Version 1.4: I, J | Intervention library, abatement cost curve and the Katherine check. |
| Katherine steers | Version 1.5: Y09, J13 | Katherine steer sales split into two age groups. |
| Emissions basis | No register change | Headline emissions intensity, carbon value and sensitivity moved from enteric methane only to all on-farm sources (18 December 2026). |
| Warehouse and CI | No register change (22 December 2026) | Stage 4. The processed CSVs load into a DuckDB star schema (`src/herd/warehouse.py`, SQL in `sql/`), SQL views are exported to `data/marts/`, and the Power BI project reads those marts. A GitHub Actions workflow runs the tests and checks that the committed CSVs match a fresh export. No model number changed: every mart equals the CSV it replaces. |
| Market and survey checks | Version 1.6: P01 to P13 (22 December 2026) | No model parameter changed. Ingest commands for MLA, ABARES and ABS data, ABARES and CPI tables and a Barkly benchmark view in the warehouse, local-only MLA price tables, ratio comparison and a price stress test, and a seventh Power BI page. |

## Changes that moved a result

- **Engine sells the oldest cows first (Y01, version 1.4).** Earlier the engine held back heifers before selling cows when the herd was over capacity. That left long gaps in the herd's age structure when a change added AE in year 1. With the new rule, S1 (cull all empties) moved from -$122,000 to -$80,000 a year in annualised NPV; S2 and S3 changed by less than 1%.
- **Katherine steers in two age groups (J13, version 1.5).** Earlier versions sold every steer at the oldest age, which put the fix-phosphorus case 44% above the published value. With the report's split it is 32% above, and steers sold match the published 903 and 1,209 a year to within one head.
- **Northern Forest set to cull no empty cows.** At median Northern Forest performance the herd cannot replace its own heifers when half of empties are culled (P2). The NF weaning rate moved from 47% to 48.2%.
- **Headline emissions on all on-farm sources (18 Dec 2026).** The first version reported enteric methane only: S0 15.4 and S3 13.4 kg CO2e per kg liveweight, about 12,700 t CO2e a year on the illustrative intensity basis, worth about $0.48 million at $37.75. On all on-farm sources the figures are 16.2 and 14.1, about 13,400 t CO2e and $0.51 million. The 13% reduction and the sensitivity range (12.8% to 13.4%) did not change. `fact_carbon.csv` gained an `emissions_scope` column; `fact_scenario.csv` now gives all-source `t_co2e` and intensity, with the enteric-only values in two new columns at the end; `fact_waterfall.csv` splits the all-source intensity. The workbook's Summary, Scenarios and Stress test sheets read emissions from its Emissions sheet, which now also covers the four stress cases. The Power BI chart and card titles say all on-farm sources.

## Market data and survey comparison (22 December 2026)

Naming: the register's P01 to P13 are inputs for these checks. The P1 to P7 in the problems table below are numbered findings, a separate list.

- **MLA terms.** The MLA Market Reports, Data and Information Terms of Use limit the data to personal use and need MLA's written consent to publish it or information in it. The decision is the conservative one: no MLA data, raw or summarised, and no MLA-derived figure in the README, docs or committed marts. The tables, views and stress test are built locally (gitignored) and skipped, with a message, when raw data is absent. MLA test fixtures are synthetic. The README describes the method and a qualitative result.
- **Annual mean.** Both the plain daily mean and the head-count-weighted mean are reported. The weighted mean is the headline and drives the stress test. The series has a row for most calendar days, and some days trade very few head at odd prices, which distorts a plain mean (P04). Low-volume days are counted in `v_price_annual`.
- **Survey RSE.** Each derived figure takes the worst RSE of its components (P10). This is conservative: the survey gives no covariance between components.
- **ABARES.** All required variables exist for the Barkly in every year from 1992 with an RSE. Blanks in the Barkly rows are in other variables only. The file gives a negative RSE for a negative estimate, so flags use the absolute value.
- **ABS CPI.** The all groups index (ABS,CPI,2.0.0, key 1.10001.10.50.Q) is flagged `NonProductionDataflow` by the ABS API. Only ratios between years are used. `herd.ingest_abs` stops with a clear message if the key or the response layout changes.
- **ABARES saleyard series.** The ABARES December quarter 2025 statistical tables hold no annual saleyard indicator series such as the EYCI. Table 6 gives a gross unit value for cattle and calves slaughtered (c/kg, financial years), which is not a saleyard price, and the "Saleyard cattle" row in the commodity tables covers three years and is an average of two MLA indicators. It has not been used.
- **Attribution.** ABARES and ABS wording is in `data/external/README.md` and the README Data access section.
- **Python certificates.** Some Python builds lack a CA bundle, so the ingest commands use `certifi` when the `ingest` extra is installed. Verification is never turned off.

## Warehouse design notes (stage 4)

Choices that are not obvious from the SQL.

- **Scenario keys.** Some CSVs name scenarios in full ("S0 Baseline (ND median)") and others use the two-letter code ("S1"). `dim_scenario` holds both, and each load joins on the form its CSV uses, so a mismatch fails the load instead of dropping rows.
- **Benchmark key.** `fact_benchmark` is keyed by register ID and region, because V06 has two regions.
- **Validation tables.** `fact_intervention_validation` and `fact_dynamic_reproduction` use published case names that do not match the intervention names, so they have no intervention key.
- **Register status.** `dim_register.status_simple` is `sourced`, `derived`, `assumption` or `mixed` (the text before any colon names more than one), plus `not_applicable` for rows with no Status column (V01 to V10 and R07 to R12) and `test_anchor` for E08. Only the first word group is read, so an explanation after a colon cannot turn a row into `mixed`.
- **Quadrant labels.** `v_intervention_quadrant` uses the sign of annualised NPV and annualised avoided t CO2e, with no threshold. Avoided t within 1e-9 of zero counts as zero, which only absorbs floating-point noise: the phosphorus no-response case avoids -8.6e-13 t, not exactly 0. This is not a model parameter.
- **Row order.** Facts keep a `row_order` column so the views return rows in the CSV's order. Power BI numbers the abatement cost curve from row order.

## Known gaps in the outputs

- **Power BI:** the seven-page project (`powerbi/northern_beef_herd_efficiency.pbip`) is written by `src/herd/powerbi.py` without Power BI Desktop. Its files are checked by tests, but the queries and measures have only run once it is refreshed in Desktop. The earlier three-page `.pbix` stays in the folder until the project is saved over it.
- **Power BI reads the marts:** the project now loads `data/marts/v_*.csv` (changed in stage 4). The marts are tested against the old CSVs, but the project has not been refreshed in Power BI Desktop since the change.

## Problems found and how they were handled

Status reflects the current code and README (18 December 2026).

| # | Problem | Impact | Action taken or proposed | Status |
|---|---|---|---|---|
| P1 | Direct cost ($65/head) comes from an MLA case study of unknown year with steer prices of $2.00/kg, while prices are 2026 ($4.00/kg) | Absolute GM overstated | Report deltas only; direct cost is sensitivity tested. A recent cost benchmark (ABARES or NB2 program) is still needed | Documented as a limitation |
| P2 | Northern Forest median inputs are not self-replacing when half of empty cows are culled | Model would sell negative heifers | NF runs with no empty-cow culling, and `run()` raises `ValueError` when surplus heifers < 0 | Fixed |
| P3 | Youngstock mortality (3%) has no source | Low (sensitivity shows small effect) | Recorded as an assumption (register M01) and sensitivity tested. Could be sourced from MLA B.NBP.0664 total female death rates | Open (source to be found, e.g. MLA B.NBP.0664) |
| P4 | Culling all empties alone (S1) lowers GM by 1% | Real result at a 0.60 cull price ratio, but counter-intuitive | Explained in the README and decision memo: the gain comes from better breeding performance | Explained (a model result, covered in README and memo) |
| P5 | AE uses (W/450)^0.75 with no lactation loading | Lactating cows under-weighted in carrying capacity | MLA AE tables (Northern Beef Report appendix 8.1) could replace the formula | Documented as a limitation |
| P6 | Steer price is Darwin ex-ship; no freight from the Barkly deducted | Revenue slightly overstated | A freight assumption ($/head) could be added | Documented as a limitation |
| P7 | Intensity-based carbon value is illustrative, not the rules of any open ACCU method | Must not be presented as eligible revenue | Labelled as illustrative in the README and decision memo; no ACCU method is open to new herd management projects (projects already registered under the closed method can still earn credits) | Labelled as illustrative |
