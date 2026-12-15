# Assumptions register

Version 1.1, 16 December 2026 (adds T, K and X entries for the Excel workbook).

Rule: every parameter used in `src/herd/` has exactly one row here, with the same ID as in the code.
Status: **Sourced** (value taken directly from the cited source), **Derived** (calculated from a cited source; method stated), **Assumption** (modeller's choice, no direct source; tested in sensitivity analysis where marked).

The modelled enterprise is a **representative** breeding station on the Barkly Tableland. It is not based on any real business's data.

## Herd performance (H)

Source for H01 to H08: Cash Cow technical synopsis [S1], Northern Downs region. Baseline = median; "achievable" = 75th percentile for pregnancy rates and 25th percentile (top quarter of producers) for losses and mortality. Values are per mob-year.

| ID | Code field | Description | Baseline | Achievable | Source | Status |
|---|---|---|---|---|---|---|
| H01 | `preg_heifer` | Annual pregnancy rate, heifers | 0.87 | 0.94 | [S1] Table 6, p.13 | Sourced |
| H02 | `preg_first` | Annual pregnancy rate, first-lactation cows | 0.75 | 0.86 | [S1] Table 7, p.13 | Sourced |
| H03 | `preg_mature` | Annual pregnancy rate, mature and aged cows | 0.82 | 0.91 | [S1] Table 8, p.13 | Sourced |
| H04 | `loss_first` | Foetal and calf loss, pregnancy test to weaning, applied to a female's first calf | 0.149 | 0.073 | [S1] Table 9, p.13 (first-lactation) | Derived: mapping of Cash Cow lactation classes to cow age is a modelling choice |
| H05 | `loss_second` | As H04, second calf | 0.047 | 0.043 | [S1] Table 10, p.14 (second-lactation) | Derived: as H04 |
| H06 | `loss_mature` | As H04, third and later calves | 0.069 | 0.033 | [S1] Table 11, p.14 (mature/aged) | Derived: as H04 |
| H07 | `mort_young_cow` | Annual mortality, cows aged 2 to 3 | 0.067 | 0.038 | [S1] Table 12, p.14 | Derived: Cash Cow measures pregnant cow mortality/missing only; applied here to all cows of this age |
| H08 | `mort_mature` | Annual mortality, cows aged 4 and over | 0.068 | 0.035 | [S1] Table 13, p.14 | Derived: as H07 |

Northern Forest sensitivity scenario (NF) uses the Northern Forest medians from the same tables: H01 0.67, H02 0.43, H03 0.66, H04 0.164, H05 0.095, H06 0.135, H07 0.077, H08 0.122.

## Model structure and herd management (M)

| ID | Code field | Description | Value | Source or rationale | Status |
|---|---|---|---|---|---|
| M01 | `mort_youngstock` | Annual mortality, weaners and yearlings | 0.03 | No direct source yet. Sensitivity tested at 0.01 and 0.06 | Assumption |
| M02 | `cull_empty` | Share of non-pregnant cows culled at pregnancy test | 0.5 (S0, S2); 1.0 (S1, S3); 0.0 (NF) | Scenario lever. NF set to 0.0 because the herd is not self-replacing at 0.5 | Assumption |
| M03 | `cull_age` | Age (years) after which all remaining cows are sold | 10 | Sensitivity tested at 9 and 12 | Assumption |
| M04 | `bull_ratio` | Bulls per cow joined | 0.03 | Common northern practice; no direct source yet. NT research herd mated at 4% (TB325). Sensitivity tested at 0.04 | Assumption |
| M05 | `bull_replace` | Share of bulls replaced each year | 0.2 | No direct source yet | Assumption |
| M06 | `total_ae` | Fixed carrying capacity of the representative station | 50,000 AE | Chosen to represent a large Barkly breeding station. All scenarios hold this constant | Assumption |
| M07 | `w_steer`, `w_heifer`, `w_cull`, `w_bull_buy` | Sale or purchase liveweight (kg): steers 330, surplus heifers 310, cull cows 450, purchased bulls 650 | see left | Rounded from NT Barkly default liveweights [S2] Table A.1.2.2, p.11: steers 1 to 2 years (spring) 334; cows 1 to 2 years (spring) 319; cows over 3 years 430 to 452; bulls over 1 year 620 to 670. Steer weight sensitivity tested at 300 and 360 | Derived |
| M09 | `ae()` | Adult equivalent per head = (mean seasonal liveweight / 450)^0.75 | formula | One AE is a 450 kg steer at maintenance [S7]. The 0.75 exponent and the absence of a lactation loading are simplifications (see Findings P5) | Assumption |
| M10 | `CALVING_SEASON`, `AFTER_SEASON` | Calving in summer (wet season); season after calving is autumn | summer, autumn | Used to apply the lactation feed adjustment (E06) | Assumption |

(M08 is not used.)

## Prices and costs (F)

| ID | Code field | Description | Value | Source or rationale | Status |
|---|---|---|---|---|---|
| F01 | `p_steer` | Steer price, $/kg liveweight | 4.00 | Darwin live export steers traded at about 430 to 460 c/kg between August and October 2026 [S8]. Set below that range for a conservative base and because freight from the Barkly is not deducted (Findings P6). Sensitivity tested at 3.20 and 4.80 | Derived |
| F02 | `heifer_ratio` | Heifer price as a ratio of steer price | 0.95 | MLA northern cost of production case study [S6] Table 4: heifers $1.90/kg vs steers $2.00/kg | Derived |
| F03 | `cull_ratio` | Cull cow price as a ratio of steer price | 0.60 | [S6] Table 4: cull cows $1.20/kg vs steers $2.00/kg. Sensitivity tested at 0.50 and 0.70 | Derived |
| F04 | `bull_price` | Purchased bull price, $/head | 4,000 | No current source. [S6] shows bulls at $3.20/kg x 800 kg at older price levels | Assumption |
| F05 | `cost_per_head` | Direct cattle costs, $/head on hand/year | 65 | [S6]: direct cattle expenses $242,000 plus supplement $93,000, divided by about 5,150 head on hand. Case study year is not stated and its prices are about half of 2026 levels, so this is likely too low (Findings P1). Sensitivity tested at 45 and 120 | Derived |

## Carbon (C)

| ID | Code field | Description | Value | Source | Status |
|---|---|---|---|---|---|
| C01 | `accu_price` | ACCU price for illustrative carbon value, $/t CO2e | 37.75 | Argus generic ACCU assessment, 20 October 2026 [S9] | Sourced |
| C02 | (export only) | ACCU price scenarios in `fact_carbon.csv` | 0, 25, 37.75, 50, 87.72 | 87.72 is the 2026–27 fixed price for ACCUs held in the cost containment measure [S10]; other values are round scenario points | Derived |

## Enteric methane (E)

Source for E01 to E06: DCCEEW Methodological Guidance, Release V1.2, effective 30 November 2026: Chapter 3 [S3] and Appendix A [S2]. Pasture beef, NT: Barkly region.

| ID | Code field | Description | Value | Source | Status |
|---|---|---|---|---|---|
| E01 | `CH4_FACTOR` | Methane per kg dry matter intake | 20.7 g CH4/kg DMI | [S3] eq. 3.2.1.1(2), p.10 | Sourced |
| E02 | `dmi()` | Dry matter intake: I = (1.185 + 0.00454W − 0.0000026W² + 0.315LWG)² × MA | coefficients as shown | [S3] eq. 3.2.1.1(3), p.10 | Sourced |
| E03 | `DAYS` | Days per season | 91.25 | [S3] p.10 | Sourced |
| E04 | `W` | Seasonal liveweight by class, NT: Barkly | table in code | [S2] Table A.1.2.2, p.11 | Sourced |
| E05 | `LWG` | Seasonal liveweight gain by class, NT: Barkly | table in code | [S2] Table A.1.2.4, p.13. The table header gives the unit as kg without "per day"; values are treated as kg/head/day, consistent with the equation in [S3] | Sourced (unit ambiguity noted) |
| E06 | `FA_CALVING`, `FA_AFTER` | Lactation feed adjustment, Northern Brahman cross | 1.3 (calving season); 1.1 (season after) | [S2] Table A.1.2.7, p.15 | Sourced |
| E07 | `GWP_CH4` | Global warming potential of methane (100-year) | 28 | IPCC AR5 value used in Australian reporting since 2020–21 [S4] | Sourced |
| E08 | (test) | Check case: W = 440, LWG = 0.1, MA = 1 gives 7.348 kg DM/day, 152.1 g CH4/day, about 1.55 t CO2e/year | 7.348 | Hand calculation from E01 to E03 | Test anchor |

## Stress test conditions (T), Excel workbook only

Used on the Stress test sheet of `model/herd_efficiency_model.xlsx` (`src/herd/stress.py`). Each condition is applied to S0 and to the chosen scenario together. These are test levels, not forecasts. The test is static: it reruns the steady-state herd with changed inputs, so it shows no destocking or recovery after a drought.

| ID | Code field | Description | Value | Source or rationale | Status |
|---|---|---|---|---|---|
| T01 | `LOW_PRICE_STEER` | Low cattle price: steer price, $/kg liveweight (cull cow and heifer prices follow through F02 and F03) | 3.20 | Equals the low value already tested for F01 in the sensitivity range (20% below 4.00) | Assumption |
| T02 | `POOR_PREG_CUT` | Poor season: cut in every pregnancy rate (H01 to H03), as a fraction | 0.10 | Modeller's test level. No source: the Cash Cow synopsis [S1] gives no season-by-season values | Assumption |
| T03 | `POOR_MORT_ADD` | Poor season: added to breeder mortality (H07 and H08), as a fraction | 0.03 | Modeller's test level. No source | Assumption |
| T04 | `POOR_MORT_YOUNGSTOCK` | Poor season: youngstock mortality (replaces M01), per year | 0.06 | Equals the high value already tested for M01 in the sensitivity range | Assumption |

## Cost items (K), Excel workbook only

Entered on the Costs sheet. **No values are supplied, by design.** The unit cost, number of units and years between payments are left blank for the user to enter their own from quotes or station records. Annual cost = unit cost x number of units / years between payments; a blank years cell counts as 1.

| ID | Cost item | Value | Source or rationale | Status |
|---|---|---|---|---|
| K01 | Pregnancy testing | blank | Enter your own | Assumption (blank by design) |
| K02 | Heifer management | blank | Enter your own | Assumption (blank by design) |
| K03 | Supplementation | blank | Enter your own | Assumption (blank by design) |
| K04 | Genetics | blank | Enter your own | Assumption (blank by design) |
| K05 | Extra labour | blank | Enter your own | Assumption (blank by design) |
| K06 | Record keeping | blank | Enter your own | Assumption (blank by design) |

## Workbook checks (X), Excel workbook only

| ID | Code field | Description | Value | Source or rationale | Status |
|---|---|---|---|---|---|
| X01 | `TOLERANCE` | Largest relative difference allowed between Excel and Python results on the Checks sheet and in `tests/test_workbook.py`. Counts rounded by Python get an extra 0.5 head | 0.001 (0.1%) | Set in the brief for the workbook | Assumption |

## Validation benchmarks (V), not model inputs

| ID | Benchmark | Value | Source |
|---|---|---|---|
| V01 | Weaning rates in Southern Forest, Central Forest and Northern Downs (Cash Cow) | 72 to 77% | MLA B.GBP.0055 final report [S5] |
| V02 | Weaning rate in the harsher Northern Forest region | 53% | [S5] |
| V03 | Liveweight turned off per AE on an improved Barkly property | 128 kg (up from 75 kg) | Walsh, NT Department of Primary Industry and Fisheries [S11] |

### Benchmark tolerances

Tested in `tests/test_benchmarks.py`.

| Check | Model output | Tolerance | Rationale |
|---|---|---|---|
| V01 | S0 weaning rate | ±5 percentage points of the 72 to 77% range (67 to 82%) | Same rule as V02 |
| V02 | NF weaning rate | ±5 percentage points of 53% (48 to 58%) | Same rule as V01 |
| V03, before improvement | NF liveweight per AE | ±10% of 75 kg | Plausibility check only: the 75 kg figure comes from one Barkly property, not Northern Forest herds |
| V03, improved | S3 liveweight per AE | ±5% of 128 kg | Modeller's choice |

## Sources

- [S1] Meat & Livestock Australia. *Technical synopsis: CashCow findings. Insights into the productivity and performance of northern breeding herds.* https://futurebeef.com.au/wp-content/uploads/2020/05/11-10804.pdf
- [S2] Department of Climate Change, Energy, the Environment and Water (2026). *Voluntary Emissions Estimation and Reporting Guidelines for Agriculture, Fisheries and Forestry. Methodological Guidance, Appendix A.* Release V1.2, effective 30 November 2026. https://www.dcceew.gov.au/sites/default/files/documents/methodological-guidance-appendix-a.pdf
- [S3] DCCEEW (2026). *Methodological Guidance, Chapter 3: Enteric Methane.* Release V1.2. https://www.dcceew.gov.au/sites/default/files/documents/methodological-guidance-chapter-3-enteric-methane.pdf
- [S4] Clean Energy Regulator. *Global warming potentials.* https://cer.gov.au/NGER/About-the-National-Greenhouse-and-Energy-Reporting-scheme/global-warming-potentials
- [S5] Meat & Livestock Australia. *B.GBP.0055 final report.* https://www.mla.com.au/globalassets/mla-corporate/research-and-development/final-reports/b.gbp.0055-final-report-final_08032022.pdf
- [S6] Meat & Livestock Australia. *Northern beef cost of production case study.* https://www.mla.com.au/globalassets/mla-corporate/extensions-training-and-tools/documents/cost-of-production-calculator/northern_beef_cop_case_study_final.pdf
- [S7] Meat & Livestock Australia. *Key findings for producers from the Northern Beef Report* (definition of AE). https://www.mla.com.au/link/d8d657001795417f86698e7203445bfe.aspx
- [S8] Beef Central (2026). Live export market reports, 11 September and 14 October 2026. https://www.beefcentral.com/?p=250575 and https://www.beefcentral.com/live-export/live-cattle-exports-ease-but-darwin-prices-hold-ahead-of-ramadan-buying/
- [S9] Argus Media (2026). *Avoided deforestation ACCU supply hits record high.* https://www.argusmedia.com/es/news-and-insights/latest-market-news/2893572-avoided-deforestation-accu-sep-supply-hits-record-high
- [S10] Clean Energy Regulator (2026). *Quarterly Carbon Market Report, September Quarter 2026: Australian environmental markets.* https://cer.gov.au/markets/reports-and-data/quarterly-carbon-market-reports/quarterly-carbon-market-report-september-quarter-2026/australian-environmental-markets
- [S11] Walsh, D. (n.d.). Ahead of the pack: what 30 years of commercial pastoral innovation can teach us. NT Department of Primary Industry and Fisheries. Paper 3.04, Rangelands Gateway. https://rangelandsgateway.org/sites/default/files/2021-01/3.04._Walsh_Dionne.pdf
- [S12] Nason, J. (2025, June 26). Aus red meat sector drops Carbon Neutral 2030 target. *Beef Central*. https://www.beefcentral.com/news/aus-red-meat-sector-drops-carbon-neutral-2030-target/
