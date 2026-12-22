# Northern beef breeding decisions: herd performance, interventions, emissions and carbon

[![tests](https://github.com/PeterDong1997/northern-beef-herd-efficiency/actions/workflows/tests.yml/badge.svg)](https://github.com/PeterDong1997/northern-beef-herd-efficiency/actions/workflows/tests.yml)

A decision framework for a northern breeding station: which herd changes pay once costs and time are counted, what each one does to emissions, and what it costs to avoid a tonne of CO2e.

**With carrying capacity fixed, better breeder performance lifts liveweight output and cuts emissions intensity, while total emissions barely change. Most of the changes that cut emissions intensity also make money; the ones that lose money do so because of the herd change, not the carbon.**

All figures are modelled data for a representative breeding station on the Barkly Tableland. They do not describe any real business's performance.

**Start here:** [the project in one page](#the-project-in-one-page), [five business conclusions](#five-business-conclusions), [which changes to start with](#which-changes-to-start-with), [how it was analysed](#how-it-was-analysed), [what it cannot tell you yet](#what-it-cannot-tell-you-yet) and [the diagrams](#the-diagrams-and-what-each-explains). Everything after that is the detail behind them.

## The project in one page

![Project map: the question, six levers, the herd engine, outcomes, decision tests and the answer](docs/diagrams/04-project-map.png)

**Why now.** The beef cattle herd management ACCU (Australian Carbon Credit Unit) method expired on 30 September 2025 and is closed to new projects. New applications had been suspended from 17 December 2024, after the Emissions Reduction Assurance Committee found it did not meet the conservative and the measurable and verifiable offsets integrity standards. Meat & Livestock Australia is developing a replacement livestock method, but as at December 2026 no start date has been set; MLA has estimated 18 to 24 months ([joint ministerial media release](https://minister.agriculture.gov.au/collins/media-releases/carbon-credits-livestock-farmers); [DCCEEW method page](https://www.dcceew.gov.au/climate-change/emissions-reduction/accu-scheme/methods-closed/beef-cattle-herd-management)). A station that improves its herd now cannot count on carbon income.

**The business question.** Is improving breeder performance still worth it on productivity alone, and what does each specific change do to cash, liveweight and emissions?

**What it considers.**

- **Fixed carrying capacity:** the land carries 50,000 adult equivalents (AE) in every case, so more calves mean fewer breeders, and total emissions barely move.
- **Time:** a herd takes years to respond. Each change is followed year by year for 30 years and discounted at 5% real, so slow gains and early cash dips both count.
- **Carbon policy:** no ACCU method is open to new herd management projects. Carbon is shown as a reference price, never as income.
- **Emissions boundary:** on-farm (scope 1) enteric methane, manure methane, nitrous oxide and diesel; no supplement, purchased inputs, land use or soil carbon.
- **Conservative inputs:** the baseline is Northern Downs median performance, and every response and cost comes from a published trial or case study with its source in the [assumptions register](docs/assumptions_register.md).
- **Data the station would need:** no real records are used. A records checker is tested on synthetic muster data, and a [data capture plan](docs/data_capture_plan.md) lists what to record at each muster.
- **What it leaves out:** drought and seasonal variation, and calibration to any real property.

**Files to open:** the [decision memo](docs/decision_memo.md) (the short business view), the [Excel workbook](model/herd_efficiency_model.xlsx) with a cost and net benefit calculator ([walkthrough](docs/excel_walkthrough.md)), the [operations calendar](docs/operations_calendar.md) and the [data capture plan](docs/data_capture_plan.md).

## Five business conclusions

Baseline S0 is Northern Downs median breeding performance with half of empty cows culled. S3 is achievable performance (the better quarter of producers in the Cash Cow study) with all empty cows culled.

1. **Better breeding pays on productivity, not carbon.** At the same 50,000 AE, S3 lifts liveweight produced per AE 16% (110 to 128 kg), cuts emissions intensity 13% (16.2 to 14.1 kg CO2e per kg liveweight, all on-farm sources) and adds $65 of gross margin per AE, about $3.2 million a year. Total emissions rise 0.6% because the land stays fully stocked. Almost all the gain comes from reproduction and breeder survival; culling all empty cows on its own loses money.
2. **Time takes about a quarter of the value, so the budget is a ceiling.** Phased in from year 2 to year 10 and discounted at 5%, S3 is worth about $36 million over 30 years, or $87 per breeder joined per year ($83 when the herd is followed year by year). Waiting for the herd to respond removes about 27% of the value. That ceiling has to cover the whole package of measures, not one of them.
3. **Test before feeding phosphorus.** The Barkly downs trial found no response, so feeding it would lose about $1.36 million a year. On deficient country it returns about $0.90 million a year and pays back in year 8. One test settles the largest swing in the results.
4. **Bulls are the cheapest proven step; deaths and calf loss only below their break-even.** Fertility-selected bulls return about $0.27 million a year with no large deficit, paying back in year 11. Halving female deaths pays only if a method costs under $35.06 per female a year, and halving calf loss under $14.35; no proven method exists for either. Culling all empties on its own, holding steers to 3 and feeding first-calf heifers lose money at base prices.
5. **Carbon is small and uncertain.** On an illustrative intensity basis the S3 change avoids about 13,400 t CO2e a year, worth about $0.51 million at $37.75 per ACCU, against a $3.2 million gain in gross margin; on an absolute basis it is zero. Culling all empties is the only case with a positive cost per tonne (about $23). If carrying capacity is trimmed so total emissions stay at the S0 level, S3 keeps about 97% of its margin gain.

## Which changes to start with

![Ten Barkly interventions by annualised NPV and tonnes of CO2e avoided](docs/diagrams/05-intervention-quadrant.png)

![A suggested order: test for phosphorus, then station records, then bulls, then deaths and calf loss](docs/diagrams/06-decision-order.png)

The quadrant places each case by what it earns and what it avoids; the decision order turns that into a sequence. The table below gives the numbers behind both.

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

## How it was analysed

| Method | Business question it answers | Where | Checked against |
|---|---|---|---|
| Cohort herd model at a fixed carrying capacity | How much liveweight and margin a herd makes on 50,000 AE | `model.py`; register H, M, F | Cash Cow weaning rates and Barkly liveweight per AE (V01 to V03) |
| National inventory emissions equations (DCCEEW, Northern Territory defaults) | What the herd emits, by source, and its emissions intensity | `emissions.py`, `benchmarks.py`; E, N, D | Three published intensity studies, each on its own basis (V04 to V06) |
| Sequential decomposition | How much of the change comes from breeding and how much from culling | `decompose.py` | The two effects add to the S0 to S3 total (tested) |
| Discounted cash flow with phase-in | What a change is worth after time; the most a program can cost per breeder | `econ.py`; R | Phase-in, prices and discount rate in the sensitivity tests |
| 30-year year-by-year herd engine, as in Investan | What happens during the transition: cash dips, herd dips, peak deficit, payback | `dynamic.py`; Y | Published Northern Gulf cases, within about $150 a year (V07, V08) |
| Intervention library and marginal abatement cost curve | Which specific changes pay, and the cost per tonne of CO2e avoided | `interventions.py`; I | Published Katherine cases: 12 of 12 the same direction, rank correlation 0.98 (V09, V10) |
| One-at-a-time sensitivity and stress tests | Which inputs could change the answer | `sens.py`, `stress.py`; T | The S3 gain stays positive in every one-at-a-time test ($2.6 million to $3.9 million a year) |
| Records checker with 95% confidence intervals | Whether station records are good enough to calibrate the model | `records.py` | Synthetic muster records with planted errors |
| Assumptions register | Where every number comes from, and whether it is sourced, derived or assumed | [docs/assumptions_register.md](docs/assumptions_register.md) | A test fails if a parameter in the code has no register row |

The checks against published studies test the engine, not the Barkly inputs: the Northern Gulf and Katherine herds are rebuilt from their reports and run through the same code. The Katherine phosphorus case is the largest gap (32% above the published value); see [the Katherine check](#checking-against-a-second-published-study-katherine).

![How model inputs flow to liveweight, emissions, gross margin and emissions intensity](docs/diagrams/01-parameter-flow.png)

## What it cannot tell you yet

- **No real station data:** the inputs are regional medians and published trials, and the model is not calibrated to any property. The results show direction and size, not a forecast for one station.
- **No drought years:** every year has the same rainfall and prices, so the cash dips and payback years are for an average run of seasons.
- **No cost for two of the changes:** halving female deaths or calf loss has no proven method, so the model gives the most a program could cost, not what it would cost.
- **Responses come from other regions:** the phosphorus and bull responses are from trials elsewhere; only the phosphorus no-response case is from the Barkly.
- **Emissions module not cross-checked:** it has not yet been run against the official herd management calculator, and nitrous oxide is lower than one published study.

The next step is to calibrate with station records (see [calibrating](#calibrating-with-station-records)). The full list is under [limitations](#limitations).

## The diagrams and what each explains

| Diagram | What it shows | What it answers |
|---|---|---|
| [Project map](docs/diagrams/04-project-map.png) | The question, six levers, the herd engine, four outcomes, four decision tests and the answer | What the project does, in one picture |
| [Intervention quadrant](docs/diagrams/05-intervention-quadrant.png) | Ten interventions by annualised NPV and tonnes of CO2e avoided a year | Which changes pay and cut emissions intensity, and which lose money |
| [Decision order](docs/diagrams/06-decision-order.png) | Test for phosphorus, then station records, then bulls, then deaths and calf loss; what not to do | What a station would do first, and why |
| [Parameter flow](docs/diagrams/01-parameter-flow.png) | Inputs grouped by source status, flowing through the model to the outcomes | How much of the model is sourced, derived or assumed |
| [Same 100 cows](docs/diagrams/02-hundred-cows.png) | One year for 100 mature cows in S0 and S3 | Why the same cows turn off more calves and liveweight |
| [Data lineage](docs/diagrams/03-data-lineage.png) | Published sources to the register, the model and the outputs | How every figure can be traced |

## How the model works

1. **Cohort:** follow a group of 2-year-old heifers to age 10, applying pregnancy, calf loss, mortality and culling each year.
2. **Self-replacing herd:** female calves supply the replacement heifers, and the surplus is sold. The model stops with an error if there are too few.
3. **Scale:** size the herd to a fixed 50,000 AE.
4. **Methane:** estimate enteric methane with the DCCEEW (Department of Climate Change, Energy, the Environment and Water) Methodological Guidance, Release V1.2 (Chapter 3 equations, Appendix A defaults for NT: Barkly), at 20.7 g CH4 per kg dry matter intake and a 100-year GWP of 28 (IPCC AR5). Each factor, equation number and page is listed in the [assumptions register](docs/assumptions_register.md#enteric-methane-e).
5. **Other emissions:** add manure methane and nitrous oxide from the same intake, crude protein and liveweight gain, plus diesel per AE (`src/herd/emissions.py`).
6. **Gross margin:** cattle sales less direct cattle costs and bull purchases.
7. **Value over time:** phase each change in, then discount 30 years of it (`src/herd/econ.py`).
8. **Year by year:** project the herd through the transition and compare two 30-year runs, as Investan does (`src/herd/dynamic.py`).
9. **Interventions and abatement cost:** run each change through the engine, then divide its annualised NPV by the emissions it avoids (`src/herd/interventions.py`).

![One year for 100 mature cows in S0 and S3](docs/diagrams/02-hundred-cows.png)

Culling empty cows adds no calves on its own. It changes which cows stay for next year. In S1, where it is the only change, the weaning rate does not improve.

## Scenarios

Emissions in this table count all on-farm sources (enteric and manure methane, nitrous oxide and diesel, AR5); the split by source is in [the next section](#emissions-boundary-and-benchmarks).

| Scenario | Definition | Liveweight per AE (kg) | Emissions intensity (kg CO2e per kg liveweight) | Total emissions (t CO2e) | Gross margin change per AE from S0 |
|---|---|---|---|---|---|
| S0 | Northern Downs median performance, half of empty cows culled | 110 | 16.2 | 89,204 | Baseline |
| S1 | S0 with all empty cows culled | 115 | 15.5 | 89,257 | -$3 |
| S2 | Achievable performance, half of empty cows culled | 126 | 14.3 | 89,719 | +$66 |
| S3 | Achievable performance, all empty cows culled | 128 | 14.1 | 89,738 | +$65 |
| NF | Northern Forest median performance, no empty cows culled | 73 | 24.2 | 88,054 | -$120 |

"Achievable" means the level reached by the better quarter of producers in the Cash Cow study of northern breeding herds. NF represents a harsher region, so it is a contrast rather than a management option.

| Modelled change | Breeding performance effect (reproduction and breeder survival), S0 to S2 | Culling effect, S2 to S3 | Total, S0 to S3 |
|---|---|---|---|
| Gross margin per AE | +$66 | -$1 | +$65 |
| Liveweight produced per AE (kg) | +15 | +2 | +17 |
| Emissions intensity, all on-farm sources (kg CO2e per kg liveweight) | -1.9 | -0.2 | -2.1 |

Figures are rounded, so the parts may not add exactly to the totals in the five business conclusions.

Almost all of the gain comes from better breeding performance (reproduction and breeder survival): about 90% of the liveweight and emissions intensity gains, and all of the gross margin gain (culling all empties slightly reduces it). Culling policy matters less as fertility improves: culling all empty cows adds 5 kg of liveweight per AE at median performance but 2 kg at achievable performance, because there are about half as many empty cows.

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

## Value over time: phase-in and the herd in transition

### Phase-in and break-even cost

The scenarios above compare steady states. A station does not get there in a year: heifers have to be retained, bred and calve before pregnancy and survival rates show up in sales. The economic layer (`src/herd/econ.py`, register R01 to R06) ramps each change in from the first year of effect to the year of full effect, then discounts 30 years of the change in gross margin at a 5% real rate, the rate used in the Northern Gulf report [S17].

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

The table above ramps the steady-state gain. The year-by-year engine below follows the herd through the transition instead, and puts the S3 value about 4% lower.

### Year by year

`src/herd/dynamic.py` (register Y01 to Y09) projects the herd one year at a time for 30 years: cows by age, weaners, yearlings, steers and bulls, with sales and costs each year. Each year it joins the number of heifers that the new settings need and never goes over 50,000 AE; when the herd would go over, it sells the oldest cows first, then joins fewer heifers. Held at constant settings it gives exactly the steady state for every scenario (tested).

| Change from S0 | Phase-in ramp, annualised NPV | Year-by-year engine, annualised NPV | Engine as share of ramp | Lowest AE in transition |
|---|---|---|---|---|
| S1: cull all empty cows | -$157,000 | -$80,000 | 51% of the loss | 49,600 |
| S2: achievable performance | +$2.40 million | +$2.25 million | 94% | 49,800 |
| S3: achievable performance, cull all empties | +$2.35 million | +$2.24 million | 95% | 49,975 |

Engine figures leave out the change in year-30 herd value; with it, S1 is -$104,000 and S3 is +$2.28 million. The S3 break-even falls from $87 to about $83 per breeder per year.

**What the transition shows.** Culling every empty cow (S1) brings in extra cash in years 1 to 4 (up to $0.5 million in year 2) from the extra cows sold, then loses money in every year from year 5, because fewer cows are left to breed replacements; the herd dips to about 49,600 AE in year 7. The cash looks good early and the decision is still a loss. Better breeding (S2, S3) dips under 50,000 AE only briefly in years 2 and 3.

## Validation

These checks compare model output with published benchmarks that are not model inputs. They run in pytest.

| Check | Target | Model | Tolerance | Result |
|---|---|---|---|---|
| S0 weaning rate | 72 to 77% | 70.0% | 5 percentage points either side of the range | Pass |
| NF weaning rate | 53% | 48.2% | 5 percentage points | Pass |
| Liveweight per AE before improvement (NF) | 75 kg | 72.7 kg | 10% | Pass |
| Liveweight per AE after improvement (S3) | 128 kg | 127.5 kg | 5% | Pass |

The "before improvement" check is for plausibility only, because its target comes from a single property. Both weaning rates sit below their published figures, most likely because the Cash Cow mortality rate for pregnant cows is applied to all breeders and calf loss is counted on top.

The year-by-year engine has two more checks against published Breedcow and Investan results (V07 to V10), below.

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

All twelve have the same sign, and the rank correlation is 0.98. The phosphorus case is 32% high. The engine splits steer sales into the report's two age groups (J13) and sells 902 and 1,209 steers a year against the published 903 and 1,209. The peak deficit is within 2% of the published figure, but payback comes in year 3 rather than year 2, because cumulative cash is still about $5,000 short at the end of year 2. The rest of the gap is not explained by the report: in the engine, lower deaths give about half of the yearly benefit, while the report says about a third (p.127), and the report does not give the case's year-by-year cash flow to compare. Female deaths run $8,000 to $12,000 a year high and gradual bull replacement 16% low. The direction and order of the cases are what the Barkly results rely on, not the exact amounts.

## Checking the model against market prices and farm survey data

No model parameter or result changed because of these checks. They are comparisons, and they are reported as changes from S0.

### Price ratios and price stress (MLA data, local only)

**Method.** The MLA Statistics API gives daily national indicator prices from 2010 (restocker yearling steer, restocker yearling heifer, processor cow). For each full year the annual mean is calculated two ways: the plain mean of daily values and a head-count-weighted mean, which is the headline because some days trade very few head. The heifer-to-steer and cull cow-to-steer ratios from 2016 are compared with F02 (0.95) and F03 (0.60). For the stress test, the real (CPI-deflated) weighted steer price in each year from 2010, relative to the latest full year, scales the steer price F01 and the bull price F04 together (F02 and F03 follow as ratios, as R05 does), and the 30-year engine is rerun for S3 against S0.

**Result, in words.** The ratios were checked locally against F02 and F03, and both were kept. The national indicators are mostly eastern saleyard prices and differ from Barkly live export prices, so they do not settle the question; F02 and F03 should be reviewed against a northern or live export price series before any change. The S3 gain over S0 stays positive at every historical price level since 2010, and it rises and falls with the steer price.

**Figures are not published here.** MLA's terms allow personal use only, so no MLA data and no figure derived from it is committed. Figures will be added only with MLA's written consent. The tables are rebuilt locally (see [Data access](#data-access)) and appear on the Power BI page "Market and survey check". Source: MLA Statistics API, daily from 2010-01-04. Reproduced courtesy of Meat & Livestock Australia Limited - www.mla.com.au

### The ABARES Barkly survey beside the model

Source: ABARES Farm Data Portal, regional historical estimates, NT Barkly Tablelands, 2016 to 2025 (real published statistics, CC BY 4.0). Sample: 7 to 10 farms a year. Each survey figure is flagged by its relative standard error (RSE: 25% or less reliable, above 25% to 50% use with caution, above 50% unreliable). A derived figure takes the worst RSE of its components, which is conservative because the survey publishes no covariance. The model columns are modelled data for a representative station at 2026 prices. Dollar measures are shown in 2025 dollars (the latest full CPI year, ABS all groups CPI) so they are comparable with the model's prices; the nominal median is beside them.

| Measure | Survey, 2016 to 2025: median (range) | Nominal median | Reliable / use with caution | Model S0 | Model S3 |
|---|---|---|---|---|---|
| Turnoff, sold plus transferred off farm, share of herd at 30 June | 0.46 (0.38 to 1.23) | 0.46 | 5 / 5 years | 0.25 | 0.28 |
| Turnoff, sold only | 0.16 (0.11 to 0.36) | 0.16 | 5 / 5 years | 0.25 | 0.28 |
| Beef cattle receipts per head sold (2025 $) | 1,561 (1,177 to 2,055) | 1,292 | 5 / 5 years | 1,236 | 1,234 |
| Total cash costs per head of herd (2025 $; model: direct costs only) | 399 (325 to 587) | 372 | 6 / 4 years | 75 | 74 |

**What it shows.** Receipts per head sold are the same order of magnitude in the survey and the model. The model's $1,236 sits 21% below the real survey median of $1,561, so its revenue per head looks conservative. That is a plausibility check on the price and weight inputs, not a calibration. **What it does not show.** The model's turnoff sits between the survey's sold-only and sold-plus-transferred figures, and the survey year-to-year swings (for example 2019, a drought year with turnoff above 1) are not in a steady-state model. Cost scopes differ: ABARES total cash costs include labour, fuel, repairs and interest, while the model's direct costs do not, so the cost gap says nothing about the model's error, and gross margin is not farm profit. The survey is a regional mean over a handful of farms, not the representative station, and it does not test the S3 gain.

## Sensitivity

Steer price, cull cow price, direct cost, young stock mortality, cull age, steer sale weight and bull ratio (3% vs 4%) were each varied one at a time. Comparing S3 with S0:

- the gross margin gain ranges from $52 to $78 per AE ($2.6 million to $3.9 million)
- the reduction in emissions intensity ranges from 12.8% to 13.4%

The conclusions are about **differences between scenarios**. Absolute profit is much more sensitive to price and cost inputs and should not be quoted.

## The station year

Breeders are handled in only two mustering rounds a year, so every record and every herd decision has to fit into these windows.

| Months | Season | Muster | Recorded |
|---|---|---|---|
| Nov to Mar | Wet | None, little or no handling | Supplement intake, rainfall |
| Apr to Jun | End of the wet to early dry | First round: brand, wean, draft | Weights, body condition, lactation status, calf counts |
| Jul | Mid dry | None, sales and live export | Sale weights and prices |
| Aug to Oct | Late dry to the start of the wet | Second round: pregnancy test, cull, select heifers | Pregnancy status, body condition, weights |

Timing varies by property and season. Full detail: [operations calendar](docs/operations_calendar.md) and [data capture plan](docs/data_capture_plan.md).

## Calibrating with station records

`src/herd/records.py` checks muster records against the seven validation rules in the [data capture plan](docs/data_capture_plan.md) and estimates pregnancy rates, calf loss, cow mortality and the culling of empty cows, each with its count and a 95% confidence interval. It has only been run on **synthetic** records ([data/synthetic/](data/synthetic/README.md)), generated from the S0 inputs with a few planted errors. These records are not from any real property. With about 300 cows the estimates are noisy, so read each one with its count.

## Data and assumptions

![Data lineage from published sources to the report](docs/diagrams/03-data-lineage.png)

Every model parameter has an ID in the [assumptions register](docs/assumptions_register.md), with its source, page and status. The Barkly model has 80 inputs, excluding the test case and benchmarks: 36 **Sourced**, 28 **Derived** and 16 **Assumptions**. Six published cost references (R07 to R12, adjusted to current dollars with the ABS CPI) are kept for comparison and are not model inputs. A further 33 entries describe the two published herds used only to check the engine: Northern Gulf (G01 to G20) and Katherine (J01 to J13). The Excel workbook adds stress test levels (T01 to T04), six cost items left blank for the user (K01 to K06) and a check tolerance (X01); they are counted separately. How the model and the register changed over time is in the [development notes](docs/development_notes.md).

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

## Data access

The model's own outputs are modelled data. The checks against markets and surveys use three outside sources, each with different terms.

| Source | Licence or terms | Committed here | Not committed |
|---|---|---|---|
| Model outputs (`data/processed/`, `data/marts/`) | This project | Yes. Modelled data for a representative station | |
| ABARES Farm Data Portal, regional historical estimates | CC BY 4.0 ([agriculture.gov.au/copyright](https://www.agriculture.gov.au/copyright)) | `data/external/abares_regional_nt_qld.csv`: the 12 NT and Queensland regions and ten variables, 1990 to 2025, and `tests/fixtures/abares_sample.csv` (25 real rows) | The full file, which is downloaded to `data/raw/abares/` |
| ABS Consumer Price Index, all groups, quarterly | CC BY 4.0 ([abs.gov.au](https://www.abs.gov.au/website-privacy-copyright-and-disclaimer)) | `data/external/abs_cpi_all_groups_quarterly.csv` and six quarters in `tests/fixtures/` | |
| MLA Statistics API, national cattle indicators | MLA's Market Reports, Data and Information Terms of Use: personal use only; publishing or passing on the data or information in it needs MLA's written consent | **Nothing.** No raw data, no summary, no figure derived from it. The MLA test fixtures are synthetic | Raw responses (`data/raw/mla/`), the local tables and marts (`v_price_annual.csv`, `v_price_stress.csv`) and every result built from them are gitignored |

Attribution. ABARES: "Source: ABARES Farm Data Portal, regional historical estimates, Department of Agriculture, Fisheries and Forestry, licensed CC BY 4.0. Subset and calculations by this project." ABS: "Source: Australian Bureau of Statistics, Consumer Price Index, Australia, CC BY 4.0. Annual means and ratios calculated by this project." MLA: "Reproduced courtesy of Meat & Livestock Australia Limited - www.mla.com.au" appears wherever the Power BI page or a local output would show MLA-based figures. This project is not endorsed by ABARES, the ABS or MLA.

**What a fresh clone does.** Every committed table and test works without MLA data. The warehouse build prints "MLA tables skipped" and leaves out the MLA tables and views, the tests use synthetic MLA data, and CI never calls MLA, ABARES or the ABS. The two MLA visuals on the Power BI page stay empty, and a text box says why.

**How to rebuild the MLA tables with your own access.** You need to be entitled to use the data under MLA's terms for your own purposes.

```bash
.venv/bin/pip install -e '.[dev,ingest]'   # the ingest extra installs a certificate bundle for Python builds that lack one
.venv/bin/python -m herd.ingest_mla         # one calendar year per request window from 2010, about 1 second between calls: expect over an hour
.venv/bin/python -m herd.warehouse          # builds dim_date, dim_price_indicator, fact_price_daily, fact_price_stress and the two local views
.venv/bin/python -m herd.market             # prints the ratio and price stress tables from the warehouse (local output, not for publication)
```

Then refresh the Power BI project. Figures from MLA data will be added to this README only with MLA's written consent.

## Data pipeline

The model's data is modelled for a representative enterprise, not observed from any real business. Two public data sources (ABARES farm survey estimates and the ABS CPI) and, locally only, MLA price indicators are used to check it; they are real published statistics and are labelled as such. The model writes CSVs, a DuckDB star schema holds them, SQL views shape the reporting tables, and Power BI reads the exported views.

```
Python model (src/herd)                  Public data (real statistics, not modelled)
   |  python -m herd.export                 ABARES Farm Data Portal (CC BY 4.0)  --python -m herd.ingest_abares-->  data/external/  (committed)
   v                                        ABS CPI, all groups (CC BY 4.0)      --python -m herd.ingest_abs------->  data/external/  (committed)
data/processed/*.csv                        MLA price indicators (personal use)  --python -m herd.ingest_mla------->  data/raw/mla/   (local only, gitignored)
   |  python -m herd.warehouse                                                    |
   v                                                                              v
data/warehouse/herd.duckdb    star schema (not committed): modelled facts, the ABARES and CPI tables, and, only if raw MLA
   |                          data is present, the MLA price tables (sql/schema.sql, load.sql, *_mla.sql)
   |  sql/views.sql, views_mla.sql
   v
SQL views  ->  data/marts/*.csv    18 committed reporting views; v_price_annual.csv and v_price_stress.csv are built from
   |                               MLA data only when present, and gitignored
   |  python -m herd.powerbi
   v
Power BI project (powerbi/)   reads data/marts
```


The star schema has dimensions for scenario, intervention, animal class, emission source, GWP set, year and the assumptions register (one row per register ID, with a simplified status), and facts that hold keys rather than names. Five fact tables have no dimension keys because the source has none to give: `fact_sensitivity`, `fact_carbon` and `fact_waterfall` carry no scenario or intervention, and the two validation tables (`fact_intervention_validation`, `fact_dynamic_reproduction`) are keyed by published case names that do not match the intervention names. Two views are new: `v_register_status` (register rows by section and status) and `v_intervention_quadrant` (annualised NPV against annualised avoided t CO2e, labelled by sign alone, with no threshold).

```bash
.venv/bin/python -m herd.export      # model -> data/processed/
.venv/bin/python -m herd.warehouse   # data/processed/ and the register -> DuckDB -> data/marts/
.venv/bin/python -m herd.powerbi     # rewrites the Power BI project (only after a column change)
.venv/bin/pytest -q                  # includes the warehouse checks
```

What the checks prove (`tests/test_warehouse.py`, with the SQL in `sql/checks.sql`):

- Every primary key and every fact's grain is unique, no foreign key is orphaned, and no key column is NULL.
- Every fact has the row count of the CSV it came from, and every reporting view exported to `data/marts/` equals the CSV it replaces (same columns and rows, numbers within 1e-9). The model's numbers did not change when the data moved into the warehouse.
- Every register ID cited by an intervention exists in the register table.

The CI workflow ([tests.yml](.github/workflows/tests.yml)) runs the tests on every push, then reruns the export and the warehouse and fails if `data/processed` or `data/marts` differs from what is committed.

## Repository structure and how to run

```
src/herd/        model, emissions, economics, year-by-year engine, interventions, benchmarks, CSV export, sensitivity,
                 DuckDB warehouse, ingest commands (MLA, ABARES, ABS), market and survey checks
scripts/         synthetic muster record generator
tests/           pytest checks
data/processed/  generated CSVs of modelled data
data/marts/      reporting views exported from the DuckDB warehouse (Power BI reads these)
data/external/   public ABARES survey subset and ABS CPI (real statistics, CC BY 4.0, committed)
sql/             star schema, load, views and data checks (SQL)
data/synthetic/  synthetic muster records
docs/            decision memo, operations calendar, data capture plan,
                 assumptions register, model development notes, diagrams
powerbi/         Power BI dashboard (project built by src/herd/powerbi.py)
model/           Excel workbook (built by src/herd/workbook.py)
```

`data/raw/` (downloads) and `data/local/` are gitignored and hold nothing that may be committed.

Requires Python 3.10 or later. The workbook tests recalculate the file with LibreOffice (`soffice`) and are skipped, with a message, if it is not installed (`brew install --cask libreoffice` on macOS).

```bash
git clone https://github.com/PeterDong1997/northern-beef-herd-efficiency.git
cd northern-beef-herd-efficiency
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest -q
.venv/bin/python -m herd.export                      # regenerates data/processed/
.venv/bin/python -m herd.warehouse                   # builds data/warehouse/herd.duckdb and regenerates data/marts/
.venv/bin/python scripts/make_synthetic_records.py   # regenerates the synthetic records
.venv/bin/python -m herd.sens                        # sensitivity table, console only
.venv/bin/python -m herd.econ                        # NPV, break-even and emissions cap, console only
.venv/bin/python -m herd.dynamic                     # Northern Gulf base herd from the year-by-year engine
.venv/bin/python -m herd.interventions               # Katherine check and the Barkly intervention table
.venv/bin/python -m herd.workbook                    # rebuilds model/herd_efficiency_model.xlsx
```

Then open `powerbi/northern_beef_herd_efficiency.pbip` in Power BI Desktop, set the **DataFolder** parameter to your `data/marts` folder and select **Refresh**. The seven pages follow the order of this README, with the market and survey check last. [`powerbi/README.md`](powerbi/README.md) gives the steps and the figures each page should show.

## How this was built

Designed and validated by Peter (Jhe-Wu) Dong. Model built in Python with AI-assisted coding; every parameter is traceable in the assumptions register.

## Author

Peter (Jhe-Wu) Dong: [LinkedIn](https://www.linkedin.com/in/jhe-wu-dong/)
