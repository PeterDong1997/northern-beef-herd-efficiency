# Data capture plan: from muster records to model parameters

Version 1.0, 14 December 2026.

The herd model currently runs on published Cash Cow benchmarks. To apply it to a real station, its parameters must be re-estimated from that station's own records. This plan sets out what to record at each muster, how to check it, and how each field feeds a model parameter. It builds on `docs/operations_calendar.md`: breeders are handled only about twice a year, so each muster is a one-off chance to capture data.

This is a design proposal based on public sources. It has not been tested with station staff, and the field list should be adjusted to what can realistically be recorded crush-side.

## Why this matters

A review of data practices in a large Australian beef operation found that current practices relied on manual aggregation, and recommended what data to collect, when, and with what hardware and software [D1]. Cash Cow, the source of the model's benchmarks, used a project data collection manual, annual workshops and regular calibration of recorders [D2]. Data quality has to be designed in, not fixed afterwards.

## Two tiers of capture

| Tier | What is recorded | Feasibility | What it supports |
|---|---|---|---|
| A: mob level | Counts per mob at each muster (head mustered, branded, weaned, pregnant, empty, culled, sold, missing) | Possible with paper tally sheets and current practice | Herd-level pregnancy and weaning rates; count reconciliation; a first recalibration of the model |
| B: individual animal | One row per animal per muster, linked to its NLIS device | Needs every breeder tagged and an RFID reader at the crush | Rates by age class, the lactating versus dry split for empty cows, calf loss after pregnancy test, and repeat-empty cows |

Tier B matters because NT rules require an NLIS device only before cattle move off a property [D3]. Breeders that never leave the station may not be individually identified. Moving from Tier A to Tier B is an investment decision, not just a recording change.

## Capture events

| Event | Typical timing | Records |
|---|---|---|
| Branding or weaning muster (first round) | April to June | Cow class, weight, body condition, lactation status; calves branded and weaned |
| Pregnancy diagnosis muster | At or near the last weaning muster, June to October [D4]; in Cash Cow, about 3.8 months after the branding or weaning muster [D4] | Pregnancy result, foetal age, lactation status, body condition, culling decision |
| Sale or turnoff | From the first round onwards | Class, head, sale weight, price, destination |
| Deaths and missing | Reconciled at each muster | Count by class; cause where known |

## Data dictionary (Tier B; Tier A uses counts of the same categories)

| Field | Type | Allowed values | Captured at | Feeds |
|---|---|---|---|---|
| `nlis_id` | text | NLIS device number | Every muster | Links records across musters |
| `pic` | text | Property Identification Code | Every muster | Property-level reporting |
| `mob_id`, `paddock_id` | text | Station codes | Every muster | Grouping, stocking rate |
| `muster_date` | date | | Every muster | Timing checks |
| `muster_type` | category | branding_weaning, pregnancy_diagnosis, sale | Every muster | Event logic |
| `animal_class` | category | weaner, heifer, first_lactation_cow, mature_cow, bull | Every muster | Class-specific rates |
| `birth_year` | integer | From brand year | First handling | Age class (H07, H08), cull age (M03) |
| `weight_kg` | number | Class-specific range | Where scales exist | Sale weights (M07), AE (M09) |
| `bcs` | number | 1 to 5 in steps of 0.5 | Every cow muster | Risk factor for non-pregnancy |
| `lactation_status` | category | wet, dry | Every cow muster | Empty cow split (M02) |
| `pd_result` | category | pregnant, empty, not_tested | Pregnancy diagnosis | Pregnancy rates (H01 to H03) |
| `foetal_age_months` | number | 0.5 to 9; blank unless pregnant | Pregnancy diagnosis | Expected calving month; calf loss window |
| `calf_branded` | category | yes, no; blank unless the cow is seen at a branding or weaning muster | Branding or weaning muster | Calf loss (H04 to H06) |
| `pd_operator_id` | text | Accredited operator ID | Pregnancy diagnosis | Audit trail |
| `disposal` | category | none, sold, culled, died, missing | Any event | Mortality (H07, H08), culling (M02) |
| `disposal_reason` | category | empty, age, temperament, injury, other | Culling | Culling policy analysis |
| `sale_weight_kg`, `price_c_per_kg` | number | | Sale | Prices (F01 to F03) |

Notes on two fields:

- **Pregnancy result and foetal age.** Accredited veterinarians in the PREGCHECK scheme record results crush-side on a digital dashboard linked to the animal's NLIS tag [D5]. Where this is used, `pd_result` and `foetal_age_months` can be imported rather than re-keyed. In Cash Cow, foetal ageing by rectal palpation was considered accurate within 0.5 month before 5 months and within 1 month after 5 months [D6].
- **Body condition score.** Scores drift between recorders. Cash Cow used a set of reference images and checked each recorder's average against a "gold standard" score [D6].

## Validation rules

1. `bcs` must be between 1 and 5 in steps of 0.5.
2. `foetal_age_months` is blank unless `pd_result` is pregnant.
3. `lactation_status` must not be blank for any cow at the pregnancy diagnosis muster.
4. Each `nlis_id` appears at most once per muster.
5. `weight_kg` must sit within a plausible range for its `animal_class`; values outside are flagged, not deleted.
6. A cow's age at muster (from `birth_year`) must be consistent with her `animal_class`.
7. **Count reconciliation per mob:** opening head + branded + purchased − sold − culled − died = closing head. The unexplained gap is recorded as `missing` and flagged if it exceeds a station-set threshold.

## From records to model parameters

| Model parameter | Estimate from records | Tier needed |
|---|---|---|
| Pregnancy rates by class (H01 to H03) | Pregnant ÷ tested, by `animal_class`, at pregnancy diagnosis | A (by mob, if mobs are class-based) or B |
| Calf loss, pregnancy test to weaning (H04 to H06) | Cows pregnant at test that are dry with `calf_branded` = no at the next branding muster ÷ cows pregnant at test **and seen again at that muster**. Cows sold, culled, dead or missing before then are excluded and reported as a separate count, because counting them as "no loss" would bias the rate downwards | B |
| Cow mortality by age (H07, H08) | (Died + missing) ÷ opening head, by age class | B (A gives herd average only) |
| Culling of empty cows (M02) | Empties culled ÷ empties, **split by lactation status** | B |
| Cull age (M03), sale weights (M07), prices (F01 to F03) | From disposal and sale records | A |

Once parameters are estimated, the model is rerun with the station's own values in place of the Cash Cow benchmarks, and the scenario comparison is repeated.

## Suggested rollout

1. **Season 1, Tier A everywhere.** Standard tally sheet per mob per muster; import pregnancy results from the vet's digital records where available; run the count reconciliation.
2. **Season 2, Tier B for heifers and first-lactation cows.** In the Cash Cow values used by the model, first-lactation cows show the largest gap between median and achievable performance in both pregnancy rate (H02: 0.75 vs 0.86) and calf loss (H04: 0.149 vs 0.073). Tagging heifers as well means each cow is tracked before her first lactation.
3. **Season 3, Tier B for the whole breeding herd**, with records loaded into a database and the model and Power BI report refreshed after each muster.

## Sources

- [D1] Meat & Livestock Australia. *P.PSH.0677 final report*. https://mla.com.au/contentassets/489f4bd4406848e6bddbc4bbef68df08/p.psh.0677_final_report.pdf
- [D2] Reproductive performance of northern Australian beef herds. 3. Descriptive analysis of major factors affecting reproductive performance. *Animal Production Science*. https://connectsci.au/an/article/63/4/320/20621/Reproductive-performance-of-northern-Australian
- [D3] Northern Territory Government. *NLIS in the NT*. https://nt.gov.au/industry/agriculture/livestock/brand-and-identify-livestock/nlis-in-the-nt
- [D4] McCosker, K. D., et al. Reproductive performance of northern Australia beef herds. 5. Factors influencing risk of non-pregnancy. *Animal Production Science*. https://connectsci.au/an/article/63/4/350/20461/Reproductive-performance-of-northern-Australia
- [D5] Australian Veterinary Association. *PREGCHECK*. https://www.ava.com.au/about-us/ava-groups/cattle/resources/schemes/pregcheck/
- [D6] Meat & Livestock Australia. *Cash Cow final report appendices*. https://www.mla.com.au/globalassets/mla-corporate/news-and-events/documents/cash-cow-final-report-appendices.pdf
