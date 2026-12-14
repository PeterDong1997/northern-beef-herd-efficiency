# Operations calendar: implementing the scenarios through the station year

Version 1.0, 14 December 2026.

The herd model is an annual steady-state model. It says *what* changes (pregnancy rates, losses, culling share) but not *when* or *how* a station would make those changes. This note places each model lever in the operating year of a representative Barkly Tableland breeding station, so that recommendations are tied to real handling windows, labour and infrastructure.

It is a desk synthesis of public extension and research sources, not field experience. Several sources are older surveys (2004, 2010), and timing varies by property and by season. Treat it as a starting point to check with station staff.

## Key constraint: two handling windows a year

Producers in the NT conduct two mustering rounds a year [R1]. In an eastern Barkly study herd, breeders were weighed at the first (April) and second (August) rounds [R2]. Outside these rounds, most breeders are not handled. Every data point (weights, body condition, pregnancy status, lactation status) and every herd decision (weaning, culling, drafting, segregation) has to fit into these windows.

The wet season on the Barkly typically runs from October to April, and the dry season from May to September [R3]. Unsealed roads and stock routes can be impassable during the wet [R4], and in a late wet, mustering can start weeks after the usual Easter start [R5].

Scale matters too. In the 2010 NT pastoral survey, the 13 Barkly properties surveyed averaged 6,653 km², 36,000 head and 27 staff [R6].

## Annual calendar (representative)

| Period | Season | Main operations | Data captured | Constraints |
|---|---|---|---|---|
| Oct to Mar | Wet | Calving peak. Bulls usually run with cows all year (continuous mating). Wet season phosphorus supplement in P-deficient country | Supplement intake (lick checks), rainfall | Roads and paddocks may be inaccessible. Supplement must be stockpiled before the wet. Little or no handling of breeders |
| Apr to Jun | Late wet to early dry | **First round muster** (from about Easter, once paddocks dry out): brand, wean calves, draft cows, adjust paddock stock numbers to the feed grown over the wet [R7]. Turnoff starts | Weights, body condition, lactation status, calf counts, branding numbers | Start date depends on the wet. New seasonal staff are being inducted [R8]. Live export prices tend to ease as supply rises [R9] |
| Jul to Aug | Mid dry | Dry season urea-based supplement [R1]. Sales and live export | Supplement use, sale weights and prices | Feed quality falls. Lactating cows lose condition |
| Aug to Oct | Late dry | **Second round muster**: wean remaining calves, pregnancy diagnosis, cull, select heifers. In Cash Cow herds, pregnancy status was recorded at or near the last weaning muster, between June and October [R10] | Pregnancy status (and foetal age where used), body condition, weights | Lowest cow condition of the year. Cull cows must be trucked out before the wet closes roads |

## Model levers mapped to the calendar

| Model lever (ID) | When it is applied | What the station needs | Practical constraints | Implication for the model |
|---|---|---|---|---|
| Culling empty cows (M02) | Pregnancy diagnosis at the second round | Pregnancy testing labour (often a contracted vet), yards, lactation status recorded per cow, trucks before the wet | In one NT research herd, breeders were culled if barren, defined as empty **and** not lactating [R1]. An empty cow that is still lactating may be kept for another year | The model culls empties regardless of lactation status. S1 and S3 (cull all empties) may overstate what stations would actually cull. A future refinement could split empties into lactating and dry |
| Better breeding performance (S2) | Spread across the year | Separate paddocks and water for first and second-calf heifers; wet season phosphorus; early weaning at the first round; vaccination | Segregation needs extra paddocks first [R11]. Phosphorus must be delivered in the wet, when access is hardest. Results show up only at the next pregnancy diagnosis, so gains take several years | S2 is a multi-year programme, not a switch. The model compares end states and does not show the transition cost or time |
| Cull age (M03 = 10) | Second round | Age recorded per cow (brand year) | None beyond records | Consistent with the culling age used in the NT research herd above [R1] |
| Bull ratio (M04 = 3%) | All year (continuous mating) | Bull paddocks, bull testing | Controlled mating is very difficult to implement on most northern properties [R1] | The NT research herd above was mated at 4% [R1]. At 4%, the S0 to S3 emissions intensity reduction moves from 13.0% to 13.2% and the gross margin gain barely changes |
| Fixed carrying capacity (M06) | Reset at the first round | Forage budget after the wet | In a failed wet, stations destock heavily, as in the 2019 Barkly drought [R12] | The model holds 50,000 AE constant. Real stocking moves with the season |
| Single annual sale price (F01) | Turnoff from the first round onwards | Market access, road trains | Prices are seasonal; early dry supply pushes prices down [R9] | One price per year hides the value of sale timing |

## What this means for the decision memo

1. **Data quality comes first.** Records are captured only twice a year, often by new seasonal staff. A standard capture sheet at each muster (NLIS ID, weight, body condition, pregnancy result, lactation status) matters more than any model refinement.
2. **The breeding performance gain is a programme, not a decision.** It depends on paddocks, water and supplement logistics that must be planned before the wet season.
3. **The culling lever is narrower than the model suggests**, because stations often keep empty lactating cows.

## Sources

- [R1] Northern Territory Department of Primary Industry, Fisheries and Mines. *Technical Annual Report* (TB325). https://daf.nt.gov.au/publications/publications-search/publications-database/corporate/ar/technical-annual-reports/tb325.pdf
- [R2] Meat & Livestock Australia. *NAP3.108 final report*. https://www.mla.com.au/contentassets/0546c0647e3a49d89e88d4c9b7e19ce4/nap3.108_final_report.pdf
- [R3] Meat & Livestock Australia. *B.NBP.0564 final report*. https://era.dpi.qld.gov.au/id/eprint/6106/1/B.NBP.0564_Final_Report.pdf
- [R4] NT Government media release on Barkly road closures. https://mediareleases.nt.gov.au/article?id=22834
- [R5] Nason, J. (2026, April 8). As northern mustering season arrives, many stations are still stuck at the gate. *Beef Central*. https://www.beefcentral.com/?p=247300
- [R6] NT Department of Primary Industry and Fisheries (2014, March). *Barkly Beef* newsletter, 2010 NT pastoral survey summary. https://daf.nt.gov.au/__data/assets/pdf_file/0007/227743/2014-03-bb.pdf
- [R7] NT Department of Primary Industry. *Best-bet practices for managing grazing lands in the Barkly* (TB350). https://daf.nt.gov.au/publications/publications-search/publications-database/tech_bull/tb350.pdf
- [R8] NT Department of Primary Industry and Resources (2018, March). *Barkly Beef* newsletter. https://daf.nt.gov.au/__data/assets/pdf_file/0007/490885/2018-03-BB.pdf
- [R9] Nason, J. (2026, April 30). NT cattle start to move as wet season loosens grip. *Beef Central*. https://dev.beefcentral.com/?p=247783
- [R10] Reproductive performance of northern Australia beef herds. 5. Factors influencing risk of non-pregnancy. *Animal Production Science*. https://www.publish.csiro.au/an/Fulltext/AN17503
- [R11] Considerations when managing northern breeder herds in the dry season (2024, July 5). *Beef Central*. https://www.beefcentral.com/production/considerations-when-managing-northern-breeder-herds-in-the-dry-season/
- [R12] Condon, J. (2019, June 4). Barkly drought destock operations might top 750,000 head. *Beef Central*. https://www.beefcentral.com/?p=159655
