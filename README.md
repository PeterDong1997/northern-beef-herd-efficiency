# Northern beef breeding decisions: herd performance, interventions, emissions and carbon

A decision framework for a northern breeding station: which herd changes pay once costs and time are counted, what each one does to emissions, and what it costs to avoid a tonne of CO2e.

**With carrying capacity fixed, better breeder performance lifts liveweight output and cuts emissions intensity, while total emissions barely change. Most of the changes that cut emissions intensity also make money; the ones that lose money do so because of the herd change, not the carbon.**

All figures are modelled data for a representative breeding station on the Barkly Tableland. They do not describe any real business's performance.

**Scope:** the model covers on-farm (scope 1) livestock and fuel emissions: enteric methane, manure methane, nitrous oxide from dung and urine, and diesel. It leaves out supplement, purchased inputs, land use and soil carbon. Scenario tables compare steady states; a 30-year year-by-year herd engine follows the transition, prices ten specific interventions, and is checked against published Northern Gulf and Katherine studies. There are no drought years. It is not calibrated to any property, and it is not a complete life cycle assessment or a natural capital assessment. The Cash Cow Northern Downs values are a proxy benchmark for the Barkly, not confirmed regional values.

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
- **Enteric methane dominates:** across all on-farm sources, S0 emits about 89,200 t CO2e a year (16.2 kg CO2e per kg liveweight). Enteric methane is 95% of it; manure methane, nitrous oxide and diesel together are 5%.
- **The gain is worth about $87 per breeder per year, after time:** phased in over 10 years and discounted at 5%, the S3 change is worth $36 million over 30 years. A station could spend up to about $87 per breeder per year on everything needed to reach it before it stops paying. Waiting for the herd to respond removes about 27% of the value.
- **Following the herd year by year trims that a little:** the transition engine puts S3 at about $83 per breeder per year. The same engine reproduces a published Northern Gulf calf-loss case to within about $150 a year, and gives the same direction for all twelve cases in a published Katherine study.
- **Specific interventions, priced:** on Barkly downs country, phosphorus supplement is the costliest mistake ($1.4 million a year lost if the country is not deficient). Fertility-selected bulls pay and cut intensity (+$0.27 million a year, payback in year 11). Halving female deaths is worth up to $35 per female a year, and halving calf loss up to $14, before either stops paying; no proven method exists for either.
- **Cost of abatement:** culling all empty cows avoids about 4,500 t CO2e a year at about $23 a tonne, the only case here with a positive cost below the $37.75 reference carbon price. Holding steers a year longer raises intensity even when it makes money.
- **Holding total emissions flat costs little:** if carrying capacity is trimmed so total emissions stay at the S0 level, S3 keeps about 97% of its gross margin gain.
- **Carbon value is small:** on an illustrative intensity basis, about 12,700 t CO2e, worth about $0.48 million at $37.75 per ACCU, against a $3.2 million gain in gross margin. On an absolute basis it is zero. No ACCU method is open to new herd management projects today, although projects already registered under the closed method can still earn credits during their crediting period. The intensity-basis figure follows the logic of the expired method, but the new method is expected to emphasise direct, verifiable methane abatement, so herd efficiency may be credited differently or not at all.

![How model inputs flow to liveweight, emissions, gross margin and emissions intensity](docs/diagrams/01-parameter-flow.png)

## Improving cow performance: what it is worth after costs and time

The scenario tables below compare steady states. A station does not get there in a year: heifers have to be retained, bred and calve before pregnancy and survival rates show up in sales. The economic layer (`src/herd/econ.py`, register R01 to R06) ramps each change in from the first year of effect to the year of full effect, then discounts 30 years of the change in gross margin at a 5% real rate, the rate used in the Northern Gulf report [S17].

| Change from S0 | Gross margin change at full effect | Phase-in (first to full year) | 30-year NPV | Break-even cost per breeder per year | Share of the value if the change came at once |
|---|---|---|---|---|---|
| S1: cull all empty cows | -$0.16 million a year | 1 to 2 | -$2.4 million | none (loses money) | n/a |
| S2: achievable performance | +$3.30 million a year | 2 to 10 | +$36.8 million | $89 | 73% |
| S3: achievable performance, cull all empties | +$3.23 million a year | 2 to 10 | +$36.1 million | $87 | 73% |

The break-even cost is the annualised NPV divided by the 27,035 breeders joined in S0. It is the most a station could spend each year, on everything needed to move breeder performance from the Northern Downs median to the top quarter, before the change stops paying.

How sensitive the S3 break-even is (one change at a time):

- **Phase-in:** $102 if full effect comes by year 5; $75 if it starts in year 4 and is full by year 12.
- **Cattle prices 20% lower or higher:** $69 to $105.
- **Discount rate 3% or 7%:** $92 to $82.

**What this means.** The ceiling is high, but it is a ceiling for a large package. For comparison, the Northern Gulf report found that halving calf loss alone is worth about $9 to $10 per breeder per year and suggested spending no more than $7.50 (2019 prices). S3 changes pregnancy, calf loss and mortality across every age class at once, and this model does not identify a program that delivers all of it. Read $87 as the budget for a whole set of measures, each of which must be costed and shown to work, not as a return from any one of them. Culling all empty cows on its own (S1) loses a little money at median performance, as in the scenario table, so it is not a shortcut.

The table above ramps the steady-state gain. The year-by-year engine in the next section follows the herd through the transition instead, and puts the S3 value about 4% lower.

## Year by year: the herd in transition

`src/herd/dynamic.py` (register Y01 to Y09) projects the herd one year at a time for 30 years: cows by age, weaners, yearlings, steers and bulls, with sales and costs each year. Each year it joins the number of heifers that the new settings need and never goes over 50,000 AE; when the herd would go over, it sells the oldest cows first, then joins fewer heifers. Held at constant settings it gives exactly the stage 1 steady state for every scenario (tested).

| Change from S0 | Stage 1 ramp, annualised NPV | Year-by-year engine, annualised NPV | Engine as share of ramp | Lowest AE in transition |
|---|---|---|---|---|
| S1: cull all empty cows | -$157,000 | -$80,000 | 51% of the loss | 49,600 |
| S2: achievable performance | +$2.40 million | +$2.25 million | 94% | 49,800 |
| S3: achievable performance, cull all empties | +$2.35 million | +$2.24 million | 95% | 49,975 |

Engine figures leave out the change in year-30 herd value; with it, S1 is -$104,000 and S3 is +$2.28 million. The S3 break-even falls from $87 to about $83 per breeder per year.

**What the transition shows.** Culling every empty cow (S1) brings in extra cash in years 1 to 4 (up to $0.5 million in year 2) from the extra cows sold, then loses money in every year from year 5, because fewer cows are left to breed replacements; the herd dips to about 49,600 AE in year 7. The cash looks good early and the decision is still a loss. Better breeding (S2, S3) dips under 50,000 AE only briefly in years 2 and 3.

**Change in stage 3.** Until version 1.3 of the register the engine held back heifers before selling cows when the herd was over capacity. That left long gaps in the herd's age structure when a change added AE in year 1, so stage 3 changed the rule to sell the oldest cows first (Y01). S1 moved from -$122,000 to -$80,000 a year; S2 and S3 changed by less than 1%.

### Reproducing a published case

The engine was run on the published Northern Gulf section 5 base herd [S17] (1,500 AE, weaning about 58%; register G01 to G20) and asked to reproduce the report's Breedcow, Dynama and Investan results. Its settled base herd is within 6% of the report's herd numbers (Table 23) and 3.6% of its gross margin.

| Halve calf loss (Table 82, 2019 prices) | Report: NPV / annualised | Engine: NPV / annualised |
|---|---|---|
| $5 per female a year | $80,900 / $5,300 | $82,600 / $5,400 |
| $7.50 per female a year | $35,000 / $2,300 | $36,600 / $2,400 |
| $10 per female a year | -$11,000 / -$700 | -$9,300 / -$600 |
| $50,000 once | $125,000 / $8,100 | $126,800 / $8,300 |
| $75,000 once | $101,300 / $6,600 | $103,000 / $6,700 |
| $100,000 once | $77,500 / $5,000 | $79,200 / $5,200 |
| Feed first-calf heifers (Table 80) | -$53,500 / -$3,500 | -$101,300 / -$6,600 |

**Why they differ.**

- **Calf loss: within about $70 to $150 a year.** The cost side matches: each extra $2.50 per female costs $45,900 of NPV here and $45,900 to $46,000 in the report. Break-even is about $9.50 per female here and about $9.40 in the report. The engine still counts a calf in the year its dam is mated, a year earlier than Breedcow (Y05).
- **First-calf heifer feeding: same answer, bigger loss.** Both say it never pays back. The engine's loss is about twice the report's, mainly because the extra calves take up carrying capacity that cows would otherwise use.
- **Same direction in all seven cases.**

### Checking against a second published study: Katherine

The engine was also run on the Katherine region starting herd in Chudleigh, Oxley and Bowen (2019) [S22] (7,400 AE, weaning 54.67%; register J01 to J13). Its settled herd mates 4,722 breeders and weans 2,582 calves, as the report does, with gross margin within 0.3%. The twelve published cases were then rerun:

| Case (2019 prices) | Report annualised | Engine annualised |
|---|---|---|
| Fix phosphorus deficiency | $332,200 | $438,900 |
| Halve female deaths, $5 / $10 / $20 per female | $63,700 / $31,000 / -$34,300 | $72,000 / $40,500 / -$22,500 |
| Fertility-selected bulls, gradual / all in year 1 | $46,300 / $22,500 | $38,800 / $23,800 |
| Halve calf loss, $5 / $10 / $15 per female | $38,600 / $12,400 / -$13,600 | $36,500 / $11,600 / -$13,400 |
| Sell all steers at 3, same $/kg / 10 c/kg less | -$2,100 / -$42,200 | -$8,800 / -$50,300 |
| Feed first-calf heifers | -$70,000 | -$70,400 |

All twelve have the same sign, and the rank correlation is 0.98. The phosphorus case is 32% high. An earlier version sold every steer at the oldest age and was 44% high; the report's turnoff tables split steers into two age groups (J13), and with that split the engine sells 902 and 1,209 steers a year against the published 903 and 1,209. The peak deficit is within 2% of the published figure, but payback comes in year 3 rather than year 2, because cumulative cash is still about $5,000 short at the end of year 2. The rest of the gap is not explained by the report: in the engine, lower deaths give about half of the yearly benefit, while the report says about a third (p.127), and the report does not give the case's year-by-year cash flow to compare. Female deaths run $8,000 to $12,000 a year high and gradual bull replacement 16% low. The direction and order of the cases are what the Barkly results rely on, not the exact amounts.

## Which changes pay, and what they cost per tonne of CO2e

`src/herd/interventions.py` (register I01 to I17) runs ten cases through the year-by-year engine against S0 for 30 years, at October 2026 prices (2019 costs moved by the ABS CPI, I17). Each case is a change a Barkly station could make, with its response, timing and cost taken from published trials.

| Intervention (base cases in bold) | Annualised NPV | Payback year | Avoided t CO2e a year | Cost per t CO2e |
|---|---|---|---|---|
| **Phosphorus supplement, no response** (Barkly downs country) | -$1,362,000 | never | 0 | n/a |
| Phosphorus supplement, deficient-country response | +$904,000 | 8 | 8,200 | -$110 |
| **Sell all steers at 3, 13 c/kg less** | -$276,000 | never | -200 | intensity rises |
| Sell all steers at 3, same $/kg | +$125,000 | 3 | -200 | intensity rises |
| **Fertility-selected bulls, +4 points conception** | +$271,000 | 11 | 800 | -$338 |
| Fertility-selected bulls, +6 points | +$454,000 | 10 | 1,200 | -$379 |
| **Cull all empty cows (S1)** | -$104,000 | never | 4,500 | +$23 |
| **Feed first-calf heifers before calving** | -$575,000 | never | 100 | +$6,047 |
| Halve female deaths, at $13.16 per female a year | +$998,000 | 3 | 7,400 | -$135 |
| Halve calf loss, at $13.16 per female a year | +$43,000 | 15 | 1,900 | -$22 |

Annualised NPV includes the change in year-30 herd value. A negative cost per tonne means the change pays for itself. The two "halve" rows have no proven method or cost; the cost shown is the middle of the Katherine range, and the break-even cost is the more useful figure: $35.06 per female a year for female deaths and $14.35 for calf loss.

**What this means.**

- **Test before supplementing phosphorus.** On the Barkly the published trial found no response, so feeding it costs about $1.4 million a year. Where soil and blood tests show deficiency it is one of the best changes here.
- **Bulls are the cheapest proven step.** The gain is slow because daughters first join in year 4, but there is no large deficit.
- **Holding steers longer is a price bet, not an emissions measure.** It makes money only if heavier steers keep the same price per kg, and it raises emissions intensity, because breeders give way to steers on the same AE.
- **Culling all empties is the only case with a small positive cost per tonne**, about $23, below the $37.75 reference carbon price. Under the closed ACCU method's 4% baseline discount it rises to about $131.

**How abatement is counted (I16).** Each year, avoided t CO2e = S0 emissions intensity x the case's liveweight produced, less the case's emissions, on the full on-farm boundary (AR5). That follows the closed beef herd management method (sections 19 and 21 of the 2015 Determination). Cost per tonne = minus the annualised NPV divided by the annualised tonnes avoided. No carbon income is counted, because the method is closed to new projects; the carbon price is a reference line only. The marginal abatement cost curve is in `data/processed/fact_macc.csv` and on the workbook's Interventions sheet.

**Not modelled:** selling steers younger (it loses money in the Katherine study), a heifer cull before mating, tail-end concentrates, legumes and stylo, herd segregation, home-bred bulls and floodplain agistment.

## Emissions boundary and benchmarks

| Source (S0, AR5) | t CO2e a year | Share |
|---|---|---|
| Enteric methane | 84,761 | 95.0% |
| Manure methane | 1,078 | 1.2% |
| Nitrous oxide (direct, volatilised; no leaching on the Barkly) | 1,454 | 1.6% |
| Diesel (14 L per AE, a low back-calculated value) | 1,910 | 2.1% |
| **Total** | **89,204** | |

Methods follow the DCCEEW National Inventory methodological guidance, Chapter 4, with Northern Territory defaults (register N01 to N12, D01 to D04). Urea and other supplement are not counted (D03).

Emissions intensity on three published bases:

| Benchmark | Basis | Published | Model S0 | Model S3 |
|---|---|---|---|---|
| Kimberley beef, FY2018 and FY2019 (AN23111, Table 2) | All sources, AR5, live export included | 19.2 | 16.2 | 14.1 |
| Australian beef, 2010 (Wiedemann et al. 2015) | All sources, AR4, live export herd excluded | 13.1 | 11.5 | 9.7 |
| Ash et al. 2015, Table 7 baseline | Enteric methane only, GWP 21 | 21.9 (VRD), 18.7 (NQ) | 11.5 | 10.0 |

Units are kg CO2e per kg liveweight (Ash: per kg of beef turned off). Wiedemann includes southern and grain-finished systems; Ash used an older methane equation that gives roughly 1.45 times the current inventory value for the same intake, and a different package of changes (their reduction was 24% to 27%, against 13% here). So the comparisons test the order of magnitude and direction, not the exact level.

The model sits below the Kimberley study mainly because of nitrous oxide: 1.6% of the total here against 9% there. This model uses the DCCEEW direct factor for dung and urine in dry tropical zones (0.002) and no leaching. Raising that factor to 0.006 lifts the nitrous oxide share to 4.3% and S0 intensity to 16.6. The reason for the remaining gap has not been identified yet.

**Live export:** with all steers counted as live export, removing them and their share of breeder emissions takes S0 intensity from 16.2 to 12.8. Allocation of breeder emissions between live export steers and other sales is a modelling choice (D04).

**Total emissions held at S0** (Ash et al. 2015 call this "methane = baseline"): S3 needs 49,702 AE instead of 50,000, and keeps 97% of its gross margin gain. Ash et al. found the same constraint cut the gain by about 10% (Northern Queensland) to 25% (Victoria River District).

## How the model works

1. **Cohort:** follow a group of 2-year-old heifers to age 10, applying pregnancy, calf loss, mortality and culling each year.
2. **Self-replacing herd:** female calves supply the replacement heifers, and the surplus is sold. The model stops with an error if there are too few.
3. **Scale:** size the herd to a fixed 50,000 AE.
4. **Methane:** estimate enteric methane with the DCCEEW (Department of Climate Change, Energy, the Environment and Water) equations and Northern Territory Barkly defaults.
5. **Other emissions:** add manure methane and nitrous oxide from the same intake, crude protein and liveweight gain, plus diesel per AE (`src/herd/emissions.py`).
6. **Gross margin:** cattle sales less direct cattle costs and bull purchases.
7. **Value over time:** phase each change in, then discount 30 years of it (`src/herd/econ.py`).
8. **Year by year:** project the herd through the transition and compare two 30-year runs, as Investan does (`src/herd/dynamic.py`).
9. **Interventions and abatement cost:** run each change through the engine, then divide its annualised NPV by the emissions it avoids (`src/herd/interventions.py`).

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

Emissions in this table are enteric methane only, for comparison with earlier versions; all sources are in the section above.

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

Every model parameter has an ID in the [assumptions register](docs/assumptions_register.md). The Barkly model has 80 parameter entries, excluding the test case and benchmarks: 36 **Sourced**, 28 **Derived**, 16 **Assumptions**. The herd, price, carbon and enteric methane entries (31) are shown in the first diagram; stage 1 added 23 for manure and nitrous oxide (N), diesel, supplement and live export (D) and the economic layer (R); stage 2 added 8 for the year-by-year engine (Y), and one more engine option (Y09) came with the Katherine steer fix; stage 3 added 17 for the interventions (I). Six published cost references (R07 to R12, adjusted to current dollars with the ABS CPI) are kept for comparison and are not model inputs. A further 33 entries describe the two published herds used only to check the engine: Northern Gulf (G01 to G20) and Katherine (J01 to J13). The Excel workbook adds stress test levels (T01 to T04), six cost items left blank for the user (K01 to K06) and a check tolerance (X01); they are counted separately.

## Validation

These checks compare model output with published benchmarks that are not model inputs. They run in pytest.

| Check | Target | Model | Tolerance | Result |
|---|---|---|---|---|
| S0 weaning rate | 72 to 77% | 70.0% | 5 percentage points either side of the range | Pass |
| NF weaning rate | 53% | 48.2% | 5 percentage points | Pass |
| Liveweight per AE before improvement (NF) | 75 kg | 72.7 kg | 10% | Pass |
| Liveweight per AE after improvement (S3) | 128 kg | 127.5 kg | 5% | Pass |

The "before improvement" check is for plausibility only, because its target comes from a single property. Both weaning rates sit below their published figures.

The year-by-year engine has two more checks against published Breedcow and Investan results (V07 to V10): the Northern Gulf cases and the Katherine cases above.

## Calibrating with station records

`src/herd/records.py` checks muster records against the seven validation rules in the [data capture plan](docs/data_capture_plan.md) and estimates pregnancy rates, calf loss, cow mortality and the culling of empty cows, each with its count and a 95% confidence interval. It has only been run on **synthetic** records ([data/synthetic/](data/synthetic/README.md)), generated from the S0 inputs with a few planted errors. These records are not from any real property. With about 300 cows the estimates are noisy, so read each one with its count.

## Sensitivity

Steer price, cull cow price, direct cost, young stock mortality, cull age, steer sale weight and bull ratio (3% vs 4%) were each varied one at a time. Comparing S3 with S0:

- the gross margin gain ranges from $52 to $78 per AE ($2.6 million to $3.9 million)
- the reduction in emissions intensity ranges from 12.8% to 13.4%

**Power BI gap:** the Power BI report leaves out the bull ratio test (3% vs 4%). It is in `data/processed/fact_sensitivity.csv` and in `python -m herd.sens`, but not on the dashboard's sensitivity page.

The conclusions are about **differences between scenarios**. Absolute profit is much more sensitive to price and cost inputs and should not be quoted.

## Limitations

- **No drought or seasonal variation:** the year-by-year engine follows the herd through a change, but every year has the same rainfall and prices.
- **Engine timing:** calves count in the year their dam is mated, which brings benefits forward about a year compared with Breedcow (register Y05).
- **Representative enterprise:** it is not calibrated to any property.
- **Proxy regional values:** the Cash Cow Northern Downs values stand in for the Barkly. They are a proxy benchmark, not confirmed regional values.
- **Dated cost benchmark:** direct costs come from a case study of unknown year, with much lower cattle prices. Freight is not deducted.
- **Mortality measure:** Cash Cow reports pregnant cows that died or went missing. The model applies that rate to all cows.
- **Assumption parameters:** some have no direct source, and not all are sensitivity tested.
- **Empty cows:** they are not split by lactation status, so culling all empties may overstate what a station would cull.
- **Simplified AE:** there is no extra feed demand for lactation in the carrying capacity calculation.
- **Emissions boundary:** on-farm livestock and diesel only. No supplement, purchased inputs, land use or soil carbon, so it is not a complete life cycle assessment or a natural capital assessment.
- **Nitrous oxide is lower than one published study:** 1.6% of the total here against 9% in AN23111 (Kimberley). The cause is not yet identified.
- **Diesel is a low estimate:** 14 L per AE was back-calculated from a published share; 37 L per AE raises S0 intensity from 16.2 to 16.8.
- **Live export allocation:** splitting breeder emissions between steers and other sales by liveweight is a modelling choice.
- **Implementation costs unknown:** the break-even cost says how much a program could cost, not what it would cost. Halving female deaths or calf loss has no proven method.
- **Intervention responses come from other regions:** the phosphorus response is from deficient country elsewhere, and the bull lift is scaled down from the Katherine study because the Barkly starts at higher fertility (I08). None is calibrated to Barkly trial data except the phosphorus no-response case.
- **Older steer class is derived:** the DCCEEW Barkly defaults have no steers over 2, so their weights are carried forward one year (I07).
- **Katherine gaps:** the phosphorus case is 32% higher than published, so treat the size of the deficient-country phosphorus result with caution.
- **Carbon value:** illustrative only.
- **Emissions module not yet cross-checked:** a next step is to validate it against the official Beef Cattle Herd Management Calculator (XLSX, updated 7 November 2024) published on the [DCCEEW method page](https://www.dcceew.gov.au/climate-change/emissions-reduction/accu-scheme/methods-closed/beef-cattle-herd-management).

## Extending the framework to other livestock systems

The parts that do not depend on cattle can be reused: the cohort engine (`dynamic.py`), the Investan-style appraisal (Y02), the abatement cost method (I16), the reproduction tests against published case studies, and the register rule that every number has a source. What changes for each system has not been built:

- **Sheep (wool or meat):** dry sheep equivalents (DSE) instead of AE, the DCCEEW sheep methane equations, marking and weaning rates instead of pregnancy and calf loss, and wool income by age.
- **Aquaculture (prawns, barramundi):** a crop or batch replaces the breeding cow, survival and feed conversion ratio replace reproduction, and the emissions boundary shifts from enteric methane to feed and pond energy. Pond area or biomass replaces AE as the capacity limit.

## Repository structure and how to run

```
src/herd/        model, emissions, economics, year-by-year engine, interventions, benchmarks, CSV export, sensitivity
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
.venv/bin/python -m herd.econ                        # NPV, break-even and emissions cap, console only
.venv/bin/python -m herd.dynamic                     # Northern Gulf base herd from the year-by-year engine
.venv/bin/python -m herd.interventions               # Katherine check and the Barkly intervention table
.venv/bin/python -m herd.workbook                    # rebuilds model/herd_efficiency_model.xlsx
```

Then open `powerbi/northern_beef_herd_efficiency.pbix` in Power BI Desktop. The CSV file paths may need updating in Power Query.

The dashboard's sensitivity page shows the original set; bull ratio is in the CSV only, until the next dashboard refresh.

## How this was built

Designed and validated by Peter (Jhe-Wu) Dong. Model built in Python with AI-assisted coding; every parameter is traceable in the assumptions register.

## Author

Peter (Jhe-Wu) Dong: [LinkedIn](https://www.linkedin.com/in/jhe-wu-dong/)
