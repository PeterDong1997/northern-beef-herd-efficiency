# Model development notes (2026-12-14)

Code: `model.py` (steady-state herd model plus DCCEEW enteric methane), `sens.py`, `export.py`.
Representative enterprise: Barkly Tableland breeding station, fixed carrying capacity of 50,000 AE.

## 1. Validation against independent sources

| Check | Model | Independent source | Verdict |
|---|---|---|---|
| Methane equation, mature cow W=440, LWG=0.1 | 7.348 kg DM/day | Hand calculation (register E08) | Pass |
| Baseline weaning rate (Northern Downs median inputs) | 70% | MLA B.GBP.0055: Cash Cow weaning rates 72 to 77% in Southern Forest, Central Forest, Northern Downs | Close (model 2 to 7 points low) |
| Northern Forest weaning rate | 47% (prototype value; the current model gives 48.2% after NF was set to cull no empty cows) | Same review: 53% in the harsher region | Close (about 5 points low) |
| Liveweight produced per AE, improved scenario | 128 kg | Walsh (NT DPIF), Barkly property 2013: 128 kg per AE | Very close |

Weaning rates run slightly low. Likely cause: Cash Cow "pregnant cow mortality" is applied to all breeders and calf loss is stacked on top. Acceptable for comparing scenarios; documented as a limitation.

## 2. Key results (S0 baseline vs S3 achievable performance plus culling all empty cows)

| Metric | S0 | S3 | Change |
|---|---|---|---|
| Breeders joined | 27,035 | 24,780 | -8% |
| Weaners | 18,918 | 20,763 | +10% |
| Liveweight produced | 5,513 t | 6,376 t | +16% |
| Total emissions | 84,761 t CO2e | 85,287 t CO2e | +0.6% |
| Emissions intensity | 15.4 kg CO2e/kg LW | 13.4 | -13% |
| Gross margin per AE | $297 | $362 | +$65 |

## 3. The main insight

Under a fixed carrying capacity, herd efficiency **does not reduce absolute emissions** (+0.6%), because the pasture is still fully stocked; it shifts the herd from unproductive breeders to growing cattle. It **does reduce emissions intensity** (-13%), which is the red meat industry's current target since dropping CN30 ([S12] in the [assumptions register](assumptions_register.md)).

Consequences for carbon revenue:
- On an absolute-emissions basis, the carbon value is zero.
- On an illustrative intensity basis (abatement = intensity reduction x new output), about 12,700 t CO2e, worth about $0.48M at A$37.75/t. That is small next to the $3.2M gross margin gain.
- Conclusion: the business case is productivity, not carbon credits. Carbon is a co-benefit and a reporting story (Scope 1 intensity and other intensity-based reporting claims).

## 4. Sensitivity (one at a time, S3 vs S0)

The **direction and size of the improvement are robust**: delta gross margin stays between $2.6M and $3.9M, and the intensity reduction stays between 12.8% and 13.4% across all tests. Steer price drives most of the variation in the gross margin gain.

The **absolute gross margin level is NOT robust**: GM per AE ranges from $218 to $376. Present changes between scenarios, not absolute profit.

## 5. Problems found

Status reflects the current code and README.

| # | Problem | Impact | Action taken or proposed | Status |
|---|---|---|---|---|
| P1 | Direct cost ($65/head) comes from an MLA case study of unknown year with steer prices of $2.00/kg, while prices are 2026 ($4.00/kg) | Absolute GM overstated | Report deltas only; direct cost is sensitivity tested. A recent cost benchmark (ABARES or NB2 program) is still needed | Documented as a limitation |
| P2 | Northern Forest median inputs are not self-replacing when half of empty cows are culled | Model would sell negative heifers | NF runs with no empty-cow culling, and `run()` raises `ValueError` when surplus heifers < 0 | Fixed |
| P3 | Youngstock mortality (3%) has no source | Low (sensitivity shows small effect) | Recorded as an assumption (register M01) and sensitivity tested. Could be sourced from MLA B.NBP.0664 total female death rates | Open (source to be found, e.g. MLA B.NBP.0664) |
| P4 | Culling all empties alone (S1) lowers GM by 1% | Real result at a 0.60 cull price ratio, but counter-intuitive | Explained in the README and decision memo: the gain comes from better breeding performance | Explained (a model result, covered in README and memo) |
| P5 | AE uses (W/450)^0.75 with no lactation loading | Lactating cows under-weighted in carrying capacity | MLA AE tables (Northern Beef Report appendix 8.1) could replace the formula | Documented as a limitation |
| P6 | Steer price is Darwin ex-ship; no freight from the Barkly deducted | Revenue slightly overstated | A freight assumption ($/head) could be added | Documented as a limitation |
| P7 | Intensity-based carbon value is illustrative, not the rules of any open ACCU method | Must not be presented as eligible revenue | Labelled as illustrative in the README and decision memo; no ACCU method is open to new herd management projects (projects already registered under the closed method can still earn credits) | Labelled as illustrative |
