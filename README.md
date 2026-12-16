# Northern beef herd efficiency: productivity, emissions intensity and carbon value

**With carrying capacity fixed, better breeder performance lifts liveweight output and cuts emissions intensity, while total emissions barely change.**

All figures are modelled data for a representative breeding station on the Barkly Tableland. They do not describe any real business's performance.

**Scope:** the model covers enteric methane only and is steady state (no drought or transition years). It is not calibrated to any property, and it is not a complete greenhouse gas inventory or a natural capital assessment. The Cash Cow Northern Downs values are a proxy benchmark for the Barkly, not confirmed regional values.

An Excel version with a cost and net benefit calculator is in [model/herd_efficiency_model.xlsx](model/herd_efficiency_model.xlsx); see the [workbook walkthrough](docs/excel_walkthrough.md).

For the short business view, read the [decision memo](docs/decision_memo.md).

How each scenario lever fits the station's operating year: [docs/operations_calendar.md](docs/operations_calendar.md)

What to record at each muster to calibrate the model: [docs/data_capture_plan.md](docs/data_capture_plan.md)

## The question

The beef cattle herd management ACCU (Australian Carbon Credit Unit) method expired on 30 September 2025, so it is closed to new projects. Projects already registered under it can still earn credits during their crediting period. The Australian Government has prioritised a new livestock method, being developed by Meat & Livestock Australia, to replace it. The closed method credited reductions in emissions intensity achieved through herd management, and the new one is to build on it ([joint ministerial media release](https://minister.agriculture.gov.au/collins/media-releases/carbon-credits-livestock-farmers); [DCCEEW method page](https://www.dcceew.gov.au/climate-change/emissions-reduction/accu-scheme/methods-closed/beef-cattle-herd-management)). The Emissions Reduction Assurance Committee found that the method did not comply with the conservative or the measurable and verifiable offsets integrity standards, and new applications were suspended from 17 December 2024. Is reducing unproductive breeders still worth it when a new project cannot start under that method? This model estimates what it does to gross margin, liveweight output and emissions intensity when the land carries the same number of adult equivalents (AE).

As at December 2026, the replacement method is still in development and no start date has been set; MLA has estimated 18 to 24 months.

## Key findings

Baseline (S0) compared with achievable breeding performance plus culling all empty cows (S3):

- **Productivity and margin:** liveweight produced per AE rises 16% (110 to 128 kg), emissions intensity falls 13% (15.4 to 13.4 kg CO2e per kg liveweight) and gross margin rises by $65 per AE.
- **Total emissions barely change:** they rise 0.6%, because the property stays fully stocked.
- **Carbon value is small:** on an illustrative intensity basis, about 12,700 t CO2e, worth about $0.48 million at $37.75 per ACCU, against a $3.2 million gain in gross margin. On an absolute basis it is zero. No ACCU method is open to new herd management projects today, although projects already registered under the closed method can still earn credits during their crediting period. The intensity-basis figure follows the logic of the expired method, but the new method is expected to emphasise direct, verifiable methane abatement, so herd efficiency may be credited differently or not at all.

![How model inputs flow to liveweight, emissions, gross margin and emissions intensity](docs/diagrams/01-parameter-flow.png)

## How the model works

1. **Cohort:** follow a group of 2-year-old heifers to age 10, applying pregnancy, calf loss, mortality and culling each year.
2. **Self-replacing herd:** female calves supply the replacement heifers, and the surplus is sold. The model stops with an error if there are too few.
3. **Scale:** size the herd to a fixed 50,000 AE.
4. **Methane:** estimate enteric methane with the DCCEEW (Department of Climate Change, Energy, the Environment and Water) equations and Northern Territory Barkly defaults.
5. **Gross margin:** cattle sales less direct cattle costs and bull purchases.

![One year for 100 mature cows in S0 and S3](docs/diagrams/02-hundred-cows.png)

Culling empty cows adds no calves on its own. It changes which cows stay for next year. In S1, where it is the only change, the weaning rate does not improve.

## The station year

Breeders are handled in only two mustering rounds a year, so every record and every herd decision has to fit into these windows.

| Months | Season | Muster | Recorded |
|---|---|---|---|
| Nov to Mar | Wet | None, little or no handling | Supplement intake, rainfall |
| Apr to Jun | End of the wet to early dry | First round: brand, wean, draft | Weights, body condition, lactation status, calf counts |
| Jul | Mid dry | None, sales and live export | Sale weights and prices |
| Aug to Oct | Late dry to the start of the wet | Second round: pregnancy test, cull, select heifers | Pregnancy status, body condition, weights |

Timing varies by property and season. Full detail: [operations calendar](docs/operations_calendar.md) and [data capture plan](docs/data_capture_plan.md).

## Scenarios

| Scenario | Definition | Liveweight per AE (kg) | Emissions intensity (kg CO2e per kg liveweight) | Total emissions (t CO2e) | Gross margin change per AE from S0 |
|---|---|---|---|---|---|
| S0 | Northern Downs median performance, half of empty cows culled | 110 | 15.4 | 84,761 | Baseline |
| S1 | S0 with all empty cows culled | 115 | 14.7 | 84,814 | -$3 |
| S2 | Achievable performance, half of empty cows culled | 126 | 13.6 | 85,268 | +$66 |
| S3 | Achievable performance, all empty cows culled | 128 | 13.4 | 85,287 | +$65 |
| NF | Northern Forest median performance, no empty cows culled | 73 | 23.0 | 83,628 | -$120 |

"Achievable" means the level reached by the better quarter of producers in the Cash Cow study of northern breeding herds. NF represents a harsher region, so it is a contrast rather than a management option.

| Modelled change | Breeding performance effect (reproduction and breeder survival), S0 to S2 | Culling effect, S2 to S3 | Total, S0 to S3 |
|---|---|---|---|
| Gross margin per AE | +$66 | -$1 | +$65 |
| Liveweight produced per AE (kg) | +15 | +2 | +17 |
| Emissions intensity (kg CO2e per kg liveweight) | -1.8 | -0.2 | -2.0 |

Figures are rounded, so the parts may not add exactly to the totals in Key findings.

Almost all of the gain comes from better breeding performance (reproduction and breeder survival): about 90% of the liveweight and emissions intensity gains, and all of the gross margin gain (culling all empties slightly reduces it). Culling policy matters less as fertility improves: culling all empty cows adds 5 kg of liveweight per AE at median performance but 2 kg at achievable performance, because there are about half as many empty cows.

## Data and assumptions

![Data lineage from published sources to the report](docs/diagrams/03-data-lineage.png)

Every model parameter has an ID in the [assumptions register](docs/assumptions_register.md). Of 31 parameter entries (excluding the test case and benchmarks), 29 are model inputs (shown in the first diagram) and 2 are carbon price settings. Across all 31: 11 **Sourced**, 11 **Derived**, 9 **Assumptions**. The Excel workbook adds stress test levels (T01 to T04), six cost items left blank for the user (K01 to K06) and a check tolerance (X01); they are counted separately.

## Validation

These checks compare model output with published benchmarks that are not model inputs. They run in pytest.

| Check | Target | Model | Tolerance | Result |
|---|---|---|---|---|
| S0 weaning rate | 72 to 77% | 70.0% | 5 percentage points either side of the range | Pass |
| NF weaning rate | 53% | 48.2% | 5 percentage points | Pass |
| Liveweight per AE before improvement (NF) | 75 kg | 72.7 kg | 10% | Pass |
| Liveweight per AE after improvement (S3) | 128 kg | 127.5 kg | 5% | Pass |

The "before improvement" check is for plausibility only, because its target comes from a single property. Both weaning rates sit below their published figures.

## Calibrating with station records

`src/herd/records.py` checks muster records against the seven validation rules in the [data capture plan](docs/data_capture_plan.md) and estimates pregnancy rates, calf loss, cow mortality and the culling of empty cows, each with its count and a 95% confidence interval. It has only been run on **synthetic** records ([data/synthetic/](data/synthetic/README.md)), generated from the S0 inputs with a few planted errors. These records are not from any real property. With about 300 cows the estimates are noisy, so read each one with its count.

## Sensitivity

Steer price, cull cow price, direct cost, young stock mortality, cull age, steer sale weight and bull ratio (3% vs 4%) were each varied one at a time. Comparing S3 with S0:

- the gross margin gain ranges from $52 to $78 per AE ($2.6 million to $3.9 million)
- the reduction in emissions intensity ranges from 12.8% to 13.4%

**Power BI gap:** the Power BI report leaves out the bull ratio test (3% vs 4%). It is in `data/processed/fact_sensitivity.csv` and in `python -m herd.sens`, but not on the dashboard's sensitivity page.

The conclusions are about **differences between scenarios**. Absolute profit is much more sensitive to price and cost inputs and should not be quoted.

## Limitations

- **Steady state:** it shows no transition years, seasonal variability or drought.
- **Representative enterprise:** it is not calibrated to any property.
- **Proxy regional values:** the Cash Cow Northern Downs values stand in for the Barkly. They are a proxy benchmark, not confirmed regional values.
- **Dated cost benchmark:** direct costs come from a case study of unknown year, with much lower cattle prices. Freight is not deducted.
- **Mortality measure:** Cash Cow reports pregnant cows that died or went missing. The model applies that rate to all cows.
- **Assumption parameters:** some have no direct source, and not all are sensitivity tested.
- **Empty cows:** they are not split by lactation status, so culling all empties may overstate what a station would cull.
- **Simplified AE:** there is no extra feed demand for lactation in the carrying capacity calculation.
- **Emissions boundary:** enteric methane only. It is not a complete greenhouse gas inventory (no manure, fuel, land or soil carbon) and not a natural capital assessment.
- **Carbon value:** illustrative only.
- **Emissions module not yet cross-checked:** a next step is to validate it against the official Beef Cattle Herd Management Calculator (XLSX, updated 7 November 2024) published on the [DCCEEW method page](https://www.dcceew.gov.au/climate-change/emissions-reduction/accu-scheme/methods-closed/beef-cattle-herd-management).

## Repository structure and how to run

```
src/herd/        model, CSV export, sensitivity
scripts/         synthetic muster record generator
tests/           pytest checks
data/processed/  generated CSVs of modelled data
data/synthetic/  synthetic muster records
docs/            decision memo, operations calendar, data capture plan,
                 assumptions register, model development notes, diagrams
powerbi/         Power BI dashboard
model/           Excel workbook (built by src/herd/workbook.py)
```

Requires Python 3.10 or later. The workbook tests recalculate the file with LibreOffice (`soffice`) and are skipped, with a message, if it is not installed (`brew install --cask libreoffice` on macOS).

```bash
git clone https://github.com/PeterDong1997/northern-beef-herd-efficiency.git
cd northern-beef-herd-efficiency
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest -q
.venv/bin/python -m herd.export                      # regenerates data/processed/
.venv/bin/python scripts/make_synthetic_records.py   # regenerates the synthetic records
.venv/bin/python -m herd.sens                        # sensitivity table, console only
.venv/bin/python -m herd.workbook                    # rebuilds model/herd_efficiency_model.xlsx
```

Then open `powerbi/northern_beef_herd_efficiency.pbix` in Power BI Desktop. The CSV file paths may need updating in Power Query.

The dashboard's sensitivity page shows the original set; bull ratio is in the CSV only, until the next dashboard refresh.

## How this was built

Designed and validated by Peter (Jhe-Wu) Dong. Model built in Python with AI-assisted coding; every parameter is traceable in the assumptions register.

## Author

Peter (Jhe-Wu) Dong: [LinkedIn](https://www.linkedin.com/in/jhe-wu-dong/)
