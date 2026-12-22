# Assumptions register

Version 1.6, 22 December 2026 (adds the P section for market data and survey comparison inputs, and sources S27 to S29; no model parameter changed). Version 1.5, 18 December 2026 (adds Y09 and J13: Katherine steers now leave in two age groups as the report's turnoff tables show, and the phosphorus supplement is charged on cattle sold during the year; V10 payback test widened to one year). Version 1.4, 18 December 2026 (adds I and J entries, Y07 and Y08, and benchmarks V09 and V10 for stage 3: the intervention library, abatement cost and the Katherine check; Y01 now sells old cows before holding back heifers). Version 1.3, 17 December 2026 (adds Y and G entries and benchmarks V07 and V08 for stage 2: the 30-year dynamic herd engine and the Northern Gulf reproduction). Version 1.2, 17 December 2026 (adds N, D and R entries and benchmarks V04 to V06 for stage 1: manure and nitrous oxide, diesel, live export, and the economic layer). Version 1.1, 16 December 2026, added T, K and X entries for the Excel workbook.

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

## Manure and nitrous oxide (N)

Added in version 1.2 (stage 1). Source: DCCEEW Methodological Guidance V1.2, effective 30 November 2026: Chapter 4, Manure management [S13], and Appendix A [S2], NT defaults. Code: `src/herd/emissions.py`. Manure methane and nitrous oxide use the same seasonal intake (E02), liveweight (E04), liveweight gain (E05) and lactation adjustment (E06) as enteric methane.

| ID | Code field | Description | Value | Source | Status |
|---|---|---|---|---|---|
| N01 | `B0`, `RHO`, `ASH`, `manure_ch4_kg()` | Manure methane: M = VS x B0 x MMS x MCF x ρ, with VS = (I(1 − DMD) + 0.04I)(1 − A). Emissions potential B0, methane density ρ, ash fraction A | B0 0.19 m³ CH4/kg VS; ρ 0.6784 kg/m³; A 0.08 | [S13] eq. 4.2.1.1(2) and (3), pp.26 to 27 | Sourced |
| N02 | `DMD` | Dry matter digestibility of the diet, NT, spring to winter | 0.55, 0.61, 0.57, 0.54 | [S2] Table A.1.2.5, p.14 | Sourced |
| N03 | `MMS_PASTURE` | Share of manure deposited on pasture, NT: Barkly | 0.99994 | [S2] Table A.1.2.9, p.16. The remaining 0.006% in other systems is ignored | Sourced |
| N04 | `MCF_PASTURE` | Methane conversion factor, pasture | 0.0047 | [S2] Table A.1.2.10, p.17. The pasture column is one merged cell for every state, so it applies to the Barkly; the Barkly row's 0.8 is the lagoon column | Sourced |
| N05 | `CP`, `n_excreted_kg()` | Nitrogen excreted: NE = I x CP / 6.25 + 0.032 x MC / 6.38 − NR − 1.1×10⁻⁴ x W^0.75 / 6.25. Crude protein of intake, NT, spring to winter | CP 0.058, 0.092, 0.075, 0.053 | [S13] eq. 4.2.1.3(3), p.28; [S2] Table A.1.2.6, p.14 | Sourced |
| N06 | `SRW`, `n_retained()` | Nitrogen retained (eq. 4.2.1.3(4) to (7)), using relative size Z = W / SRW. Standard reference weight, NT | cows 550, steers 660, bulls 770 kg | [S13] p.28; [S2] Table A.1.2.8, p.15. W is the seasonal liveweight (E04), not the sale weight (M07). Level of feeding L in eq. (6) is read as intake over maintenance intake, both with the lactation adjustment, so L = ((a + 0.315 LWG) / a)²; the printed layout of eq. (6) is unclear. L changes retained nitrogen by about 2% at most | Derived (reading of eq. 6) |
| N07 | `EF_PRP` | Direct nitrous oxide from urine and dung on pasture, kg N2O-N per kg N | 0.002; sensitivity 0.006 | [S2] Table A.2.2.2, p.43; [S14] Table 1.3, p.30. Tropical areas below 1,000 mm a year count as dry; the Barkly averages about 480 mm (1989 to 2018) [S15], so the dry value is used and the wet value is the upper test | Derived |
| N08 | `N2O_PER_N` | Converts nitrogen to nitrous oxide (44/28) | 1.57 | [S13] | Sourced |
| N09 | `FRAC_GASM`, `EF_VOL` | Indirect nitrous oxide from volatilised nitrogen: share volatilised, and emission factor | 0.21; 0.0018 | [S13] p.29 and p.38 (use the Table A.2.2.1 factor that best represents the system); [S2] Table A.2.2.1, p.43, non-irrigated pasture | Sourced |
| N10 | `FRAC_WET`, `FRAC_LEACH`, `EF_LEACH` | Indirect nitrous oxide from leaching: share of area where leaching occurs, share leached, emission factor | 0 (Barkly not a leaching zone); sensitivity 1 with 0.24 and 0.011 | [S13] pp.29 to 30. Leaching zones are where rainfall exceeds evaporation plus soil water holding capacity; the Barkly has low rainfall and high evaporation | Derived |
| N11 | `GWP_SETS` | Global warming potentials (CH4, N2O), 100-year: AR5 28 and 265 (main); AR4 25 and 298 (to compare with V05); AR2 21 and 310 (to compare with V06) | see left | Clean Energy Regulator [S4]. The AR5 methane value is E07 | Sourced |
| N12 | `MILK` | Milk produced per lactating cow, and milk drunk per calf under 1 year, Northern Brahman cross | 4 kg/day in the calving season; 3 kg/day in the season after | [S2] Table A.1.2.7, p.15 (same table as E06). Milk production is lactating share x this value [S13] eq. 4.2.1.3(5) | Sourced |

## Diesel, supplement and live export (D)

| ID | Code field | Description | Value | Source or rationale | Status |
|---|---|---|---|---|---|
| D01 | `DIESEL_GJ_PER_KL`, `DIESEL_KG_PER_GJ` | Diesel energy content and scope 1 emission factors (non-road agricultural use) | 38.6 GJ/kL; CO2 69.9, CH4 0.3, N2O 0.5 kg CO2e/GJ (AR5), about 2.73 kg CO2e per litre. The CH4 and N2O parts are rescaled for other GWP sets | [S2] Table A.4.2.1, p.54. Scope 3 (17.3 kg CO2e/GJ) is not counted | Sourced |
| D02 | `DIESEL_L_PER_AE` | Diesel used per AE per year | 14 L; sensitivity 37 L | No public figure for northern stations was found, so back-calculated: S0 enteric emissions per AE (1,695 kg CO2e) x fuel share / enteric share / 2.73 kg per litre. Low value from V04 (2% / 88%), high value from V05 (5% / 84%, which includes electricity and other fossil sources) | Derived (back-calculated) |
| D03 | (excluded) | Carbon dioxide from urea supplement | not counted in stage 1 | Appendix A gives the nitrogen content of urea (0.46) but no hydrolysis factor. Supplement nitrogen is also not in the nitrogen intake of N05 | Assumption (excluded) |
| D04 | `LIVE_EXPORT_STEERS`, `intensity()` | Share of S0 steers sold to live export, and how they are taken out of the intensity | 1.0 (all steers, consistent with the Darwin price in F01); NT background 41.5% (median 2019 to 2025) | Background: NT cattle exported [S16] / (exported + moved interstate, NT cattle movement statistics). Removal method: all emissions of the steer classes, plus the rest of the station's emissions in proportion to the steers' share of liveweight sold, and the steers' liveweight. This allocation is a modelling choice; with pure liveweight allocation the intensity would not change | Assumption (allocation); background Sourced |

## Economic evaluation (R)

Code: `src/herd/econ.py`. Results are changes from S0 only. Source for R01 to R04 and R07 to R12: Bowen et al. (2019), Northern Gulf regional report [S17].

| ID | Code field | Description | Value | Source or rationale | Status |
|---|---|---|---|---|---|
| R01 | `DISCOUNT_RATE` | Real discount rate | 5%; sensitivity 3% and 7% | [S17] Summary p.iv (Table 1, note A) | Sourced |
| R02 | `YEARS` | Evaluation period | 30 years | [S17] | Sourced |
| R03 | `PHASE_IN`, `PHASE_IN_CASES`, `ramp()` | First year of effect and year of full effect; linear in between | S1: 1 and 2; S2 and S3: 2 and 10; tests: fast 2 and 5, slow 4 and 12 | [S17] p.42: land and phosphorus changes fully in place by about year 10; pp.100 to 103 (Tables 72 and 74): a genetics change first shows in year 4 and is close to full by year 12. S1 is a culling rule applied at the next pregnancy test, so its timing is the modeller's choice | Derived (S2, S3); Assumption (S1) |
| R04 | `NG_BREAK_EVEN`, `NG_SPEND_LIMIT` | Implementation costs K01 to K06 stay blank; the model reports the break-even cost instead. Reference: halving calf loss breaks even at about $9 to $10 per breeder per year; the report suggests spending no more than $7.50 | 2019 prices, not adjusted | [S17] Table 82, p.112 and pp.110 to 111. Not adjusted for CPI because it is a whole-model result on 2019 cattle prices | Derived |
| R05 | `PRICE_RANGE` | Cattle prices (F01 and F04, with F02 and F03 following as ratios) moved together | ±20% | Same range as the F01 sensitivity | Assumption |
| R06 | `accu_price` | ACCU price | as C01 and C02 | Unchanged | Sourced |
| R13 | `emissions_cap()` | Total-emissions scenario: carrying capacity lowered until total emissions equal S0's | AE = 50,000 x S0 emissions / scenario emissions | Exact because the herd model and diesel use are linear in carrying capacity. Mirrors the "methane = baseline" case in Ash et al. (2015) Table 7 [S20] | Assumption (method) |

### Cost references, not model inputs (R07 to R12)

Reference values to set beside the break-even costs. All from [S17], with dollar amounts moved to October 2026 prices by a CPI factor of 1.316 (October 2026 monthly index 104.91 / June quarter 2019 index 79.73 on the same base; ABS CPI [S21]). Original 2019 values in brackets. Percentages and ratios are not adjusted.

| ID | Code field | Reference | 2026 value (2019 value) | Source |
|---|---|---|---|---|
| R07 | (reference only) | Bull costs | $6,580 per bull ($5,000); cull bull sold $1,607 ($1,221); 4% bulls; 5-year working life; 5% deaths per year | [S17] Table 76, p.105 |
| R08 | (reference only) | Breeding own bulls and records | $132 per bull calf kept ($100); yards and water $19,740 once ($15,000); records $66 per cow per year ($50) | [S17] p.106, Table 77 |
| R09 | (reference only) | Molasses and 8% urea for first-calf cows | $98.02 per head fed ($74.49); 1.64 kg a day for 100 days; equipment $6,580 ($5,000) | [S17] pp.106 to 108, Table 80 |
| R10 | (reference only) | Routine husbandry | $52.74 per AE ($40.08); bull replacement, net, $28.79 per AE ($21.88) | [S17] Table 11, p.37 |
| R11 | (reference only) | Selling costs | 8% weight loss in transport; 4% commission; freight about $41 to $59 per head ($31 to $45) | [S17] Table 10, p.36 |
| R12 | (reference only) | Diminishing returns | The same genetics change raises gross margin 8.1% at a 59% base weaning rate, but only 1.2% at 77%, with a negative NPV | [S17] p.104. Not adjusted |

## Dynamic herd engine (Y)

Added in version 1.3 (stage 2). Code: `src/herd/dynamic.py`. The engine projects the herd one year at a time; with constant settings it reproduces the steady-state model exactly (`tests/test_dynamic.py`).

| ID | Code field | Description | Value | Source or rationale | Status |
|---|---|---|---|---|---|
| Y01 | `step()`, `joining_target()`, `unit_herd()` | Each year, join the number of heifers that would hold the herd at its target AE once it settles under that year's settings, or every heifer available if there are fewer. If that would put the herd over the target AE, sell the oldest cows first, then join fewer heifers. The herd can sit below target while it is short of heifers | method | Mirrors the Northern Gulf method, where the new steady-state herd from Breedcow is imported into Dynama as the culling target [S17] pp.110 to 111. A strict AE controller (heifers absorb every change) was tried and oscillated, so it was dropped. Version 1.3 held back heifers before selling cows; when a change added AE in year 1 (holding steers a year longer), that left a gap in the herd's age structure for 25 years. Selling the oldest cows first brings the Katherine older-steer case to within about $7,000 a year of [S22] (from $59,000) and the Table 82 cases to within about $150 a year | Assumption (method) |
| Y02 | `appraise()`, `irr()` | Incremental appraisal of two projections: net cash flow difference each year, discounted at R01 over R02, plus the change in closing herd value in year 30; annualised NPV = NPV / annuity factor; peak deficit = lowest cumulative difference compounded at the discount rate, "never" if still falling in year 30; payback = first year that balance turns positive; IRR by bisection | method | Breedcow, Dynama and Investan method [S17] pp.22 to 25. Opening herd values are identical in both runs, so they cancel | Sourced (method) |
| Y03 | `from_scenario()` `value` | Barkly opening and closing herd value per head: weaners and yearlings at their mean DCCEEW liveweight (E04) times the F01 price (F02 ratio for females); heifers at 2 at the M07 sale weight and F02 price; steers held into a third year at the steer sale value; cows at the cull cow value (F03); bulls at F04 | see code | Only the difference in year-30 herd value enters the result. Reported both with and without it in `fact_dynamic_appraisal.csv` | Derived |
| Y04 | `from_scenario()` | Stage 1 settings with no equivalent take the value that reproduces `run()`: all steers sold at 2, no AE for stock sold during the year, no lactation AE, no old bulls sold, cows counted on hand for the whole year | as listed | Needed for the steady-state check (done criterion) | Assumption |
| Y05 | `_year()` | Calves are counted as weaned in the year their dam is mated | timing | One-year annual step. Breedcow counts the calf in the year after mating, so benefits here start about a year earlier. With the version 1.4 Y01 rule, the gap to Table 82 is about $70 to $150 a year | Assumption |
| Y06 | `Params.blend()`, `barkly_case()` | During the R03 phase-in, every rate is moved linearly from S0 to the scenario value (`econ.ramp()`) | linear | Same ramp as stage 1, so stage 1 and stage 2 differ only in herd dynamics | Derived |
| Y07 | `Params.mort_ys_female`, `Params.ys_female()` | Optional death rate for female weaners and yearlings, separate from males. Empty means the same as `mort_ys` | empty | Needed for I14, where female deaths are halved at every age ([S22] pp.149 to 151) | Derived |
| Y08 | `Params.breedcow_order` | Order within the breeding year for herds checked against Breedcow: cows are tested, empties sold, then deaths fall on the cows kept; calves weaned = cows mated x conception x (1 − loss). Off for Barkly, so stages 1 and 2 are unchanged | False (Barkly); True (Katherine) | Reproduces [S22] Tables 134 to 136: breeder deaths 247 = 6% of the 4,109 cows kept, and weaning 54.67% per cow mated | Derived |
| Y09 | `Params.steer_sell_at_1` | Share of steers sold as yearlings; the rest are kept to 2, where `steer_sell_at_2` applies. Added in version 1.5 | 0 (Barkly and Northern Gulf, unchanged); see J13 for Katherine | Needed for the fed Katherine herd, where some steers reach the sale weight at about 18 months ([S22] Table 146) | Derived |

## Northern Gulf reproduction (G)

Added in version 1.3 (stage 2). Source: Bowen et al. (2019) [S17], section 5 base herd (adequate wet-season phosphorus plus 10 years of land condition improvement). PDF page numbers equal printed page numbers. These values describe the report's published representative herd and are used only to check the engine; they are not Barkly inputs. Prices and costs are 2019 values, not adjusted.

| ID | Code field | Description | Value | Source | Status |
|---|---|---|---|---|---|
| G01 | `NG_AE` | Carrying capacity | 1,500 AE | [S17] Table 24, p.54 | Sourced |
| G02 | `northern_gulf()` `preg`, `loss` | Conception by mating age: 2: 78%; 3: 45%; 4 to 7: 70%; 8 and 9: 65%; 10: 60%. Calf loss: 2: 16.4%; 3: 9.5%; 4 to 7: 11.8%; 8 to 10: 13.7% | see left | [S17] Table 22, p.53 (age bands weaners, 1 to 2, 2 to 3, 3 to 4, 4 to 8, 8 to 11, plus 60% for 10 to 11-year-old cows) | Sourced; mapping of bands to mating ages Derived |
| G03 | `northern_gulf()` `max_age` | Last mating age; cows sold at 11 | 10 | [S17] Table 24, p.54 (maximum cow age 11, heifers joined at 2) | Sourced |
| G04 | `northern_gulf()` `mort`, `mort_ys` | Deaths, all female and male classes | 2.5% a year | [S17] Table 22, p.53; p.51 | Sourced |
| G05 | `northern_gulf()` `pte_cull` | Empties sold at pregnancy test: heifers 100%, cows 10% | see left | [S17] Table 22, p.53 | Sourced |
| G06 | `northern_gulf()` `steer_sell_at_2` | Share of steers sold at about 29 months; the rest are sold a year later as bullocks | 0.83 | [S17] p.52 text. Table 21 says 97% are above the 320 kg cut-off; the text's 83% matches Table 23 (183 of 221) | Sourced (report inconsistency noted) |
| G07 | `northern_gulf()` `bull_ratio`, `bull_replace`, `bull_price`, `bull_salvage_share` | Bulls 4% of cows mated; 6 bought a year per 32 bulls at $5,000; 5 old bulls sold at $1,221 | see left | [S17] Table 76, p.105 (net replacement $26,309, matches Table 24) | Sourced |
| G08 | `northern_gulf()` `ae_held`, `ae_sold`, `ae_lact` | AE per head kept / sold during the year: weaners .20/.03; heifers 1 to 2 .47/.23; heifers 2 to 3 .65/.26; cows .90/.45, plus .35 per calf weaned; steers 1 to 2 .49/.20; steers 2 to 3 .68/.29; bullocks .74/.30; bulls 1.43/.71 | see left | [S17] Table 7, p.33 (base herd) | Sourced |
| G09 | `NG_AE_SCALE` | Scale on G08 so the Table 23 herd carries 1,500 AE: the Table 7 weights give about 1,331 AE for that herd, which carries heavier cattle after the phosphorus and land changes | 1.1266 | Calculated from [S17] Tables 7 and 23 (`tests/test_dynamic.py`) | Derived |
| G10 | `northern_gulf()` `price` (steers) | Net steer value per head: sold at 2, 418 kg paddock weight, $837.69; sold at 3, 414 kg, $829.22 | see left | [S17] Table 10, p.36 formula: kg x 0.92 x $2.40 x (1 − 4%) − $15 − $33.33 freight; weights p.52. Weighted $836.27 against $841.87 in Table 24 (0.7% low) | Derived |
| G11 | `northern_gulf()` `price` (cows) | Net cull cow value, 450 kg | $661.76 | [S17] Table 10, p.36: 450 x 0.92 x $1.70 − $5 − $37.04; weight p.51 | Derived |
| G12 | `northern_gulf()` `price` (heifers) | Net heifer value | $678.50 (about 391 kg paddock weight) | Back-solved so 115 heifers and 87 cows average $671.27, the Table 24 average female price | Derived |
| G13 | `northern_gulf()` `p_supp` | Phosphorus supplement, $ per head a year: weaners 3.33; young stock 8.33; breeders, including heifers joined, 11.83 | see left | [S17] Table 20, p.50. On the Table 23 herd these give $14,531 | Sourced |
| G14 | `northern_gulf()` `husbandry` | Other direct costs per head on hand a year, excluding bulls | $28.46 | Back-solved: Table 24 direct costs excluding bulls $63,107 less G13 $14,531, divided by 1,707 head on hand excluding bulls | Derived |
| G15 | `northern_gulf()` `held_after_pte` | Cows culled at pregnancy test, and cows sold at the maximum age, count as sold during the year, not as on hand | True | Matches the kept/sold split in [S17] Tables 7 and 23 | Derived |
| G16 | `NG_VALUE_PER_AE` | Herd value per held AE (G08 x G09), set so the settled base herd is worth the Table 24 herd capital | $749.07 | [S17] Table 24, p.54: herd capital $996,850. Investan values each class separately; only the year-30 difference matters here, and it is small (about $4,000 to $4,400) | Derived |
| G17 | `NG_LOSS_COSTS`, `NG_LOSS_CAPEX` | Calf-loss cases: $5, $7.50 and $10 per female a year; or $50,000, $75,000 and $100,000 spent once in year 1 with no running cost | see left | [S17] Table 82, p.112 | Sourced |
| G18 | `NG_LOSS_COST_FEMALES` | Females treated: all breeders on hand plus weaner and yearling heifers | about 1,202 | Back-solved from Table 82: each $2.50 step lowers NPV by about $45,950, i.e. about 1,196 females | Derived |
| G19 | `NG_LOSS_LAG` | Years before calf loss falls; costs start in year 1 | 1 | [S17] pp.110 to 111 ("at least a one-year lag") | Sourced |
| G20 | `NG_M8U_COST`, `NG_M8U_CAPEX`, `NG_M8U_PREG_3` | First-calf heifer feeding: $74.49 per pregnant heifer fed a year; $5,000 troughs in year 1; conception at 3 rises from 45% to 51% from year 2 | see left | [S17] p.107; Tables 79 and 80, p.108 (100 heifers, $7,449 a year) | Sourced |

## Intervention library (I)

Added in version 1.4 (stage 3). Code: `src/herd/interventions.py`, with the derived steer class in `src/herd/model.py`. Each case runs through the stage 2 engine for 30 years against the S0 herd. Dollar amounts from 2019 reports are moved to October 2026 prices by I17 (original 2019 values in brackets). K01 to K06 stay blank: where a change has no proven method or cost, the result is a break-even cost.

| ID | Code field | Description | Value | Source | Status |
|---|---|---|---|---|---|
| I01 | `barkly_cases()` (phosphorus, no response) | Base case for phosphorus on the Barkly: no herd response; the supplement is a cost only | no response | NT trial on Barkly downs country (Brunchilly): no response in cow reproduction or steer growth [S25] pp.13 to 15; cattle grazing red ridges with 9 mg/kg Colwell P did not respond [S24] p.8 | Sourced |
| I02 | `P_COST` | Wet-season phosphorus supplement, $ per head on hand a year, every class | $20.92 ($15.90) | [S22] p.92, Table 103 (Fitzroy acute phosphorus: $1,309 a tonne, 150 days) | Sourced |
| I03 | `P_RESPONSE`, `p_response()` | Sensitivity, only where soil and blood tests show deficiency: weaning up 9% relative, applied to conception at every age and capped at the H achievable rates; breeder deaths down a third; sale weights up 10 kg | conception x 1.09; deaths x 0.67; +10 kg | [S23] p.688, Table 4 (deficient country, weaning 67 to 73%) | Sourced; applying the weaning change to conception Derived |
| I04 | `P_PHASE` | Phosphorus response from year 2, full by year 5; costs in full from year 1 | 2 and 5 | [S22] p.127 (benefits over the first 5 years, costs from year 1); J10 reproduces the published peak deficit in year 1 (within 2%) and payback within one year of the published year 2 with this timing | Derived |
| I05 | `STEER3_KG`, `barkly()` | Older steers: every steer held a third year and sold at 3 | 438 kg | Barkly steer 1 to 2 winter weight 326 kg [S2] Table A.1.2.2, p.11, plus one year at the mean steer 1 to 2 gain (I07). Katherine sells at 445 kg in the same case [S22] p.153 | Derived |
| I06 | `STEER3_DISCOUNT` | Price cut for heavy steers, $ per kg liveweight; the sensitivity uses the same $ per kg | 0.13 (0.10) | [S22] p.153, Table 180 (12 months older, 10 c/kg less) | Sourced |
| I07 | `STEER_2_3_GAIN`, `EMISSION_CLASS` | Derived class "steer_2_3" for emissions, AE and herd value: steer 1 to 2 liveweights plus 112 kg in each season, same daily gains | +112 kg | Barkly has no default for steers over 2 ([S2] Tables A.1.2.2 and A.1.2.4, pp.11 and 13, "NO"). 112 kg = mean steer 1 to 2 gain 0.3075 kg a day x 365 | Derived |
| I08 | `GENETICS_LIFT` | Fertility-selected bulls: conception lift at every mating age, base and sensitivity | +4 and +6 points | [S22] pp.139 to 145: replacing bulls lifts Katherine weaning by 5.25 to 5.34 points, which J11 reproduces with +5.9 points of conception. The Barkly base starts at 82% conception, and gains shrink as fertility rises (R12), so the base case uses about two thirds of that | Derived |
| I09 | `GENETICS_PHASE` | Bulls replaced gradually at the normal 20% a year: first daughters mated in year 4, full effect in year 13 | 4 and 13 | [S22] pp.144 to 145, Tables 170 and 171 (converted by year 13, no deficit) | Sourced |
| I10 | `BULL_PREMIUM` | Extra price per fertility-selected bull bought, from year 1 | $658 ($500) | [S22] p.142 (case 1b) | Sourced |
| I11 | `barkly_cases()` (S1) | Cull all empty cows: the S1 scenario with the R03 timing | as S1 | Stage 1 | Derived |
| I12 | `FIRST_CALF_LIFT` | Feeding first-calf heifers before calving: first-lactation conception (mating age 3) | +2 points | Pregnancy +4 to 4.6% per 10 kg gained before calving; about +20 kg gives 78 to 80% [S22] p.95 (Schatz 2010) | Sourced |
| I13 | `FIRST_CALF_COST`, `FIRST_CALF_CAPEX` | Cost per pregnant heifer fed a year; troughs in year 1, scaled from 756 heifers to the Barkly number | $144.18 ($109.56); $34.82 ($26.46) per heifer | [S22] pp.136 to 137, Table 161 ($82,825 for 756 heifers; troughs $20,000) | Sourced |
| I14 | `MORT_FACTOR`, `HEALTH_LAG`, `HEALTH_COSTS`, `HEALTH_TREATED`, `half_female_deaths()` | Halve female deaths at every age; benefits from year 2; cost per female on hand. Reported as the break-even cost; the MACC prices it at the middle Katherine cost | x 0.5; $13.16 ($10) a female | [S22] pp.149 to 151, Table 177 ($5, $10 and $20 a female). No proven method | Sourced (case); break-even Derived |
| I15 | `LOSS_FACTOR`, `half_calf_loss()` | Halve calf loss at every age; benefits from year 2; cost per female over 12 months kept all year | x 0.5; $13.16 ($10) a female | [S22] pp.147 to 149, Tables 174 and 175 ($5, $10 and $15 a female). No proven method | Sourced (case); break-even Derived |
| I16 | `abatement()`, `year_emissions()`, `year_liveweight()`, `VARIANCE_DISCOUNT` | Avoided emissions in a year = S0 emissions intensity x the case's liveweight produced − the case's emissions (full on-farm scope, AR5). Cost of abatement = − annualised NPV / annualised avoided t CO2e (levelised at R01 over R02). No carbon income: C01 is a reference line only. The method's 4% discount on the baseline is a sensitivity | method; 4% | ERF beef cattle herd management method [S26] s.19 (abatement) and s.21 (baseline, 4% discount). The method closed on 30 September 2025 [S26] | Sourced (method) |
| I17 | `CPI_2019` | CPI factor, 2019 to October 2026 prices | 1.316 | October 2026 monthly index 104.91 / June quarter 2019 index 79.73 on the same base [S21] | Derived |

Cases not modelled: younger steer sales ([S22] p.153, loses money in Katherine), a heifer cull before mating (no performance response is assumed in [S22] p.133, so it is close to zero here), tail-end concentrates, legumes and stylo on Mitchell grass downs, herd segregation, home-bred bulls and floodplain agistment.

## Katherine check (J)

Added in version 1.4 (stage 3). Source: Chudleigh, Oxley and Bowen (2019) [S22], section 6 starting herd for the Katherine region (PDF page numbers). Used only to check that the engine ranks the published cases the same way (V09, V10); not Barkly inputs. 2019 prices, not adjusted.

| ID | Code field | Description | Value | Source | Status |
|---|---|---|---|---|---|
| J01 | `KATH_AE` | Carrying capacity | 7,400 AE | [S22] Table 136, p.118 | Sourced |
| J02 | `katherine()` `preg`, `loss`, `mort`, `pte_cull`, `max_age` | By mating age 2 to 10: conception 70, 20, 75, 75, 75, 70, 70, 65, 60%; calf loss 16.4, 9.5, 11.8 (ages 4 to 7), 13.7% (8 to 10); empties sold 100% at 2, 20% after; deaths 6% all classes; cows sold at 11 | see left | [S22] Table 134, p.117 | Sourced |
| J03 | `katherine()` `steer_sell_at_2` | Share of steers sold at 2; the rest at 3 | 0.81 | [S22] Table 135, p.118 (924 and 204) | Sourced |
| J04 | `katherine()` `bull_ratio`, `bull_replace`, `bull_price`, `bull_salvage_share` | Bulls 4% of cows mated, 20% replaced a year at $2,500; 28 old bulls sold per 37.8 bought | see left | [S22] Tables 128, 136 and 137 (189 bulls; net replacement $61,433) | Sourced |
| J05 | `katherine()` `ae_held`, `ae_sold`, `ae_lact`, `KATH_AE_SCALE` | AE per head kept / sold: weaners .20; heifers 1 to 2 .46; heifers 2 to 3 .65/.33; cows .92/.53, plus .35 per calf weaned; steers 1 to 2 .48; steers 2 to 3 .68/.35; bullocks .76/.38; bulls 1.43/.83. Scaled by 1.0367 so the settled herd mates 4,722 breeders | see left | [S22] Table 136, p.118. Scale back-solved (`tests/test_interventions.py`) | Sourced; scale Derived |
| J06 | `katherine()` `price` | Net $ per head: steers at 2 $802.69, at 3 $849.27; heifers $670.67; cows $612.86; cull bulls $1,165 | see left | [S22] Table 128, p.114 (gross less selling and freight), less $2.50 a head on sold females (Table 131) | Sourced |
| J07 | `katherine()` `cost_held`, `KATH_HUSBANDRY`, `KATH_COST_SCALE` | Husbandry and supplement $ per head a year: heifer weaners 17.29; steer weaners 25.29; heifers and steers 1 to 2 and steers 2 to 3 19.10; heifers 2 to 3 31.61; cows 29.11; bulls 39.11. Scaled by about 1.08 so the total is $245,248 | see left | [S22] Tables 131 and 137, pp.114 and 119. Breedcow also charges cattle sold during the year, which the engine counts as sold, not on hand | Sourced; scale Derived |
| J08 | `katherine()` `held_after_pte` | Cows culled at test and cows sold at the maximum age count as sold, not on hand | True | Matches the 4,109 cows kept of 4,722 mated, [S22] Table 136 | Derived |
| J09 | `KATH_HERD_VALUE`, `KATH_VALUE_PER_AE` | Herd value per held AE, so the settled herd is worth the published herd capital | about $800 | [S22] Table 137, p.119: $5,097,616 | Derived |
| J10 | `KATH_P_MINUS`, `KATH_P_PLUS`, `KATH_P_COST`, `KATH_P_PHASE` | Fixing phosphorus deficiency. Deficient herd: conception 55, 20, 60 (4 to 8), 55%; empties sold 25% at 2, 5% after; deaths 10%; steers sold as J13; average prices $593.24 (females), $784.47 (steers). Fed herd: 70, 35, 70, 65%; empties sold 100%, 50%, 25%; deaths 3%; steers sold as J13; $715.88 and $820.98. Cows sold at 12. AE weights rescaled so each herd mates the published breeders (5,117 and 4,616). Supplement: wet P $8.04 (yearlings), $16.08 (cows and bulls); dry N and P $8.74 (weaners), $19.11 (yearlings), $29.12 (cows and bulls) | see left | [S22] Tables 147 to 152, pp.125 to 127 | Sourced; AE rescale Derived |
| J11 | `KATH_GENETICS_WEANING`, `KATH_GENETICS_CAPEX`, `_kath_genetics()` | Fertility bulls: conception lift that raises weaning by 5.25 points (about +5.9 points); gradual case full by year 13; replacing all 206 bulls in year 1 costs $257,500 and is full by year 10. Both first show in year 4 | see left | [S22] pp.139 to 145, Tables 165, 170 and 171 | Sourced; lift Derived |
| J12 | `KATH_FIRST_CALF`, `KATH_STEER3` | First-calf heifers: conception at 3 rises from 20% to 26%, $109.56 per heifer fed, troughs $20,000. Older steers: all sold at 3 at 445 kg, at the same gross $ per kg as 3-year-olds (388 kg, $958.36) less $109.09 selling costs, or 10 c/kg less | see left | [S22] pp.135 to 137 (Tables 160 to 162) and p.153 (Table 180) | Sourced |
| J13 | `KATH_P_MINUS`, `KATH_P_PLUS` (`sell_at_1`, `sell_at_2`), `katherine()` `ae_sold` steer1 | Steer turnoff in the phosphorus case. Deficient herd: 56% of steers reach 320 kg and are sold at about 30 months, the rest a year later at 370 kg. Fed herd: 35% are sold at about 18 months, the rest a year later at 390 kg. One price per herd for all steers (J10). Yearlings sold count 0.24 AE (half the held 0.48, as for other sold classes). The extra supplement is scaled by J07's `KATH_COST_SCALE`, because Breedcow charges cattle sold during the year too. Added in version 1.5; earlier versions sold every steer at the oldest age, which put the case 44% high | see left | [S22] Tables 145 and 146, p.124. Steers sold come out at 902 and 1,209 a year against the published 903 and 1,209 (Table 151) | Sourced; AE and cost scale Derived |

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
| V04 | Emissions intensity, Kimberley beef (FY2018 and FY2019), excluding land use and land use change, including live export cattle, AR5 | 19.2 kg CO2e/kg liveweight; methane 88%, nitrous oxide 9%, carbon dioxide 2%. Arid region 18.3, agricultural region 11.8 | AN23111 [S18] Table 2 (the abstract gives 18.2 and 11.7) |
| V05 | Emissions intensity, Australian beef 1981 to 2010, cradle to farm gate, excluding land use change and the live export herd, AR4 | 15.3 falling to 13.1 kg CO2e/kg liveweight; enteric methane 84 to 88%, nitrous oxide 10 to 11%, fossil carbon dioxide 3 to 5% | Wiedemann et al. (2015) [S19] |
| V06 | Enteric methane intensity, northern case-study properties, baseline and best integrated strategy (Victoria River District and Northern Queensland) | VRD 21.9 to 16.0; NQ 18.7 to 14.3 kg CO2e per kg beef turned off (methane held at baseline: 15.9 and 14.2). GWP 21 inferred: the paper cites the 2006 national inventory method and states no GWP; Australia used AR2 (21) before 2015–16 [S4]. To convert to GWP 28, multiply by 1.33. Methane per day = 35.16 x intake − 34.8 g (Appendix A.8, p.63), about 211 g at 7 kg intake against about 145 g from E01 and E02 | Ash et al. (2015) [S20] Table 7, p.58; p.57 |
| V07 | Halving calf loss in the Northern Gulf section 5 herd: NPV / annualised NPV at $5, $7.50 and $10 per female a year, and $50k, $75k and $100k capital | $80,900 / $5,300; $35,000 / $2,300; −$11,000 / −$700; $125,000 / $8,100; $101,300 / $6,600; $77,500 / $5,000. Peak deficits and payback years in `fact_dynamic_reproduction.csv` | [S17] Table 82, p.112 |
| V08 | Feeding first-calf heifers molasses and urea, same herd | NPV −$53,500; annualised −$3,500; peak deficit −$147,100, still growing in year 30; no payback | [S17] Table 80, p.108 |
| V09 | Katherine starting herd, settled | 4,722 breeders mated; 2,582 weaned (54.67%); 247 breeder deaths; 924 steers sold at 2 and 204 at 3; 371 heifers and 523 cows sold; gross margin $1,179,459; herd capital $5,097,616 | [S22] Tables 134 to 137, pp.117 to 119 |
| V10 | Katherine cases, annualised NPV: phosphorus $332,173; gradual fertility bulls $46,329; all bulls in year 1 $22,464; calf loss halved at $5, $10, $15 a female $38,605, $12,449, −$13,607; female deaths halved at $5, $10, $20 $63,707, $31,048, −$34,268; first-calf feeding −$69,977; steers sold at 3, same price −$2,080, 10 c/kg less −$42,232 | see left; model results in `fact_intervention_validation.csv` | [S22] Table 2 and section 6 |

### Benchmark tolerances

Tested in `tests/test_benchmarks.py`.

| Check | Model output | Tolerance | Rationale |
|---|---|---|---|
| V01 | S0 weaning rate | ±5 percentage points of the 72 to 77% range (67 to 82%) | Same rule as V02 |
| V02 | NF weaning rate | ±5 percentage points of 53% (48 to 58%) | Same rule as V01 |
| V03, before improvement | NF liveweight per AE | ±10% of 75 kg | Plausibility check only: the 75 kg figure comes from one Barkly property, not Northern Forest herds |
| V03, improved | S3 liveweight per AE | ±5% of 128 kg | Modeller's choice |
| V09 | Katherine settled herd | breeders ±0.1%; weaners ±0.5%; weaning ±0.1 point; sales ±1%; gross margin ±1% (`tests/test_interventions.py`) | Calibrated through J05, J07 and J09 |
| V10 | Katherine cases | Every case the same sign; rank correlation of at least 0.95; phosphorus peak deficit ±5% and payback within one year of the published year 2 | Direction and ranking are the test, not the exact amount |

## Market data and survey comparison inputs (P)

Settings for the checks of the model against market prices (MLA) and the ABARES farm survey. **No model parameter changes** with these rows: they set how the outside data are read and compared. Rows marked "data quality setting" only catch bad loads or label survey reliability. The MLA data are used under MLA's personal-use terms, stay local, and no MLA figure is committed [S27].

| ID | Code field | Description | Value | Source or rationale | Status |
|---|---|---|---|---|---|
| P01 | `INDICATORS` (`ingest_mla`) | MLA cattle indicators collected, and the three used for the price checks: ID 2 National Restocker Yearling Steer (steer), 12 National Restocker Yearling Heifer (heifer), 13 National Processor Cow (cull cow). IDs 3, 14 and 0 are collected for context only | 2, 12, 13 used; 0, 3, 14 collected | IDs and names confirmed from the API's indicator list [S27]. Choosing these as proxies for the model's classes is a modelling choice: they are national saleyard indicators, mostly eastern saleyards, and differ from Barkly live export prices. "Light steer ex-Darwin" is not in the API | Assumption |
| P02 | `FIRST_YEAR` (`ingest_mla`) | First year pulled, and the full-year rule: a year is full when it ends on or before the latest published date | 2010 | Start of the daily series in the brief for this check; the latest year is partial and is not used for ratios or the stress test | Assumption |
| P03 | `COMPARISON_START` | First year of the ratio comparison (F02, F03) and of the survey comparison | 2016 | Gives ten survey years (2016 to 2025) and a recent price era. A modeller's choice | Assumption |
| P04 | `LOW_VOLUME_HEAD` | A day with fewer head than this is a low-volume day. The head-count-weighted annual mean is the headline and the stress test input; the plain daily mean is shown beside it | 100 head | Some days carry very few head and odd prices, which distorts a plain mean. The weighted mean lets each day count by the head traded. Data quality setting | Assumption |
| P05 | `VARIABLES` (`ingest_abares`) | ABARES variables kept: beef cattle receipts, sold, transferred off farm, herd at 30 June, total cash costs, total cash receipts, farm cash income, rate of return excluding capital appreciation, area operated, and sample contributing | exact names in the file | ABARES Farm Data Portal regional historical estimates [S28]. Names confirmed against the file on 22 December 2026 | Sourced |
| P06 | `STRESS_REFERENCE` | Price stress reference: the latest full year. Each year's factor is its real (CPI-deflated) weighted steer price divided by the reference year's. The model's steer price F01 is taken as the reference year's level | latest full year | Method choice. F01 comes from Darwin live export prices in 2026 [S8], not from the national indicator, so treating it as the reference level is an assumption. Year-to-year change is what the test uses | Assumption |
| P07 | `STRESS_SCALED` | Prices scaled in the stress test: steer price F01 and purchased bull price F04 together, with F02 and F03 following as ratios | F01 and F04 | Same rule as R05, which moves cattle prices together. Heifer and cull cow prices follow F01 through their ratios | Assumption |
| P08 | `SERIES_KEY` (`ingest_abs`) | ABS series for the price deflator: dataflow ABS,CPI,2.0.0, key 1.10001.10.50.Q (index numbers, all groups, original, Australia, quarterly) | 1.10001.10.50.Q | ABS Data API [S29]. The dataflow carries the annotation NonProductionDataflow. The ingest stops if the key or structure changes | Sourced |
| P09 | `CPI annual mean` | Annual CPI is the mean of the four quarterly index values. A year with fewer than four quarters is not a full CPI year | calendar-year mean | Calculated from [S29]. Only ratios between years are used, so the index base does not matter | Derived |
| P10 | `worst_rse()` | A derived survey figure (turnoff, receipts per head, costs per head) takes the worst (largest) RSE of its components | worst component | The survey publishes no covariance between components, so the RSE of a ratio cannot be calculated. The worst component is conservative | Assumption |
| P11 | `RSE_RELIABLE`, `RSE_CAUTION` | RSE bands for flagging a survey figure, on the absolute RSE: 25 or less "reliable", above 25 to 50 "use with caution", above 50 "unreliable" | 25 and 50 | Data quality setting. The ABARES file gives a negative RSE for a negative estimate, so the flag uses the absolute value | Assumption |
| P12 | `DQ_PRICE_RANGE`, `DQ_MAX_GAP_DAYS` | Data quality ranges in `sql/checks.sql` and `sql/checks_mla.sql`: indicator values 20 to 3,000 c/kg; no gap above 14 days between published dates (the Christmas to New Year close is up to 12 days); survey counts not negative, areas above zero, rates of return within plus or minus 100 | see left | Data quality settings for catching a bad load, not model parameters | Assumption |
| P13 | `BARKLY_REGION` | ABARES region compared with the model | NT Barkly Tablelands | Region name in the ABARES file [S28]. It is a regional mean over 7 to 10 farms in recent years, not the representative station | Sourced |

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
- [S13] DCCEEW (2026). *Methodological Guidance, Chapter 4: Manure management.* Release V1.2. https://www.dcceew.gov.au/sites/default/files/documents/methodological-guidance-chapter-4-manure-management.pdf
- [S14] DCCEEW (2026). *Methodological Guidance, Chapter 1: General guidance.* Release V1.2. https://www.dcceew.gov.au/sites/default/files/documents/methodological-guidance-chapter-1-general-guidance.pdf
- [S15] Bureau of Meteorology. *Barkly, NT: Regional weather and climate guide.* https://www.bom.gov.au/climate/climate-guides/guides/029-Barkly-NT-Climate-Guide.pdf
- [S16] NT Department of Agriculture and Fisheries (2026). *Pastoral Market Update, June 2026.* https://daf.nt.gov.au/__data/assets/pdf_file/0006/1628196/pmu-jun-2026.pdf
- [S17] Bowen et al. (2019). *Northern Gulf: management strategies for drought resilience* (DCAP DAF6 regional report, June 2019). Queensland Department of Agriculture and Fisheries. https://era.dpi.qld.gov.au/id/eprint/7037/
- [S18] Animal Production Science 64(1), AN23111. *Net greenhouse-gas emissions and reduction opportunities in the Western Australian beef industry.* https://publish.csiro.au/an/AN23111
- [S19] Wiedemann, S. G., Henry, B. K., McGahan, E. J., Grant, T., Murphy, C. M., & Niethe, G. (2015). Resource use and greenhouse gas intensity of Australian beef production: 1981–2010. *Agricultural Systems*, 133, 109–118. https://doi.org/10.1016/j.agsy.2014.11.002
- [S20] Ash, A., Hunt, L., McDonald, C., Scanlan, J., Bell, L., Cowley, R., Watson, I., McIvor, J., & MacLeod, N. (2015). Boosting the productivity and profitability of northern Australian beef enterprises: Exploring innovation options using simulation modelling and systems analysis. *Agricultural Systems*, 139, 50–65. https://doi.org/10.1016/j.agsy.2015.06.001 (open copy: https://era.dpi.qld.gov.au/id/eprint/4781/)
- [S21] Australian Bureau of Statistics. *Consumer Price Index, Australia*, October 2026 release, and the note on re-referencing the index; RBA statistical table G1 for the historical series. https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia
- [S22] Chudleigh, F., Oxley, T., & Bowen, M. (2019). *Improving the performance of beef production systems in northern Australia.* Queensland Department of Agriculture and Fisheries. https://era.dpi.qld.gov.au/id/eprint/6153/1/Improving-the-performance-of-beef-production-systems-in-northern-Australia.pdf (PDF page numbers)
- [S23] Bowen, M. K., Chudleigh, F., Rolfe, J. W., & English, B. H. (2020). Northern Australian beef production systems: phosphorus supplementation. *Animal Production Science*, AN19088. https://era.dpi.qld.gov.au/id/eprint/7092/1/AN19088.pdf
- [S24] Meat & Livestock Australia (2023). *Phosphorus management of beef cattle in northern Australia*, 2nd edition. https://era.dpi.qld.gov.au/id/eprint/9503/1/mla---phosphorus-management-of-beef-cattle-in-northern-australia---2nd-edition_v19.pdf
- [S25] NT Department of Primary Industry and Fisheries. *Technical Bulletin 353: Annual research achievements 2013–14*, section 2.1. https://dpir.nt.gov.au/__data/assets/pdf_file/0006/233565/tb353.pdf
- [S26] *Carbon Credits (Carbon Farming Initiative—Beef Cattle Herd Management) Methodology Determination 2015.* https://www.legislation.gov.au/F2015L01434/asmade/2015-09-15/text/original/epub/OEBPS/document_1/document_1.html, and Clean Energy Regulator, *Beef cattle herd management method (closed).* https://cer.gov.au/schemes/australian-carbon-credit-unit-scheme/accu-scheme-methods/beef-cattle-herd-management-method-closed
- [S12] Nason, J. (2025, June 26). Aus red meat sector drops Carbon Neutral 2030 target. *Beef Central*. https://www.beefcentral.com/news/aus-red-meat-sector-drops-carbon-neutral-2030-target/
- [S27] Meat & Livestock Australia. *MLA Statistics API*, https://www.mla.com.au/prices-markets/statistics/api, and *Market Reports, Data and Information Terms of Use* (16 June 2023). Personal use only: no MLA data, raw or summarised, is committed here, and figures will be added only with MLA's written consent. Reproduced courtesy of Meat & Livestock Australia Limited - www.mla.com.au
- [S28] ABARES. *Farm Data Portal: regional historical estimates* (fdp-regional-historical.csv), Department of Agriculture, Fisheries and Forestry. CC BY 4.0. https://www.agriculture.gov.au/sites/default/files/documents/fdp-regional-historical.csv
- [S29] Australian Bureau of Statistics. *Consumer Price Index, Australia*, ABS Data API dataflow ABS,CPI,2.0.0, series 1.10001.10.50.Q. CC BY 4.0. https://data.api.abs.gov.au
