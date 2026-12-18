# Decision memo

**To:** General Manager, Natural Capital  
**From:** Peter (Jhe-Wu) Dong, Analyst  
**Date:** 14 December 2026  
**Subject:** Is improving breeder performance still worth it now the herd management ACCU method is closed to new projects?

## Recommendation

Approve a two-step assessment before committing to a breeder performance program. First, calibrate the model with station herd records. Second, cost the interventions needed to reach achievable performance. If the calibrated net return is positive, pursue the program on productivity grounds. Treat carbon as potential upside, not the business case, and monitor the new livestock method.

## Background

The beef cattle herd management ACCU (Australian Carbon Credit Unit) method expired on 30 September 2025, so it is closed to new projects. Projects already registered under it can still earn credits during their crediting period. The Australian Government has prioritised a new livestock method, being developed by Meat & Livestock Australia (MLA), which is to build on the closed method's approach of crediting reductions in emissions intensity. This analysis models a representative breeding station on the Barkly Tableland at a fixed carrying capacity of 50,000 adult equivalents (AE).

## What the model shows

The comparison is between the baseline (S0: median breeding performance, half of empty cows culled) and the improved case (S3: achievable performance, all empty cows culled). "Achievable" means the better quarter of producers in the Cash Cow study.

| Modelled annual measure | S0 | S3 | Change |
|---|---|---|---|
| Liveweight produced per AE (kg) | 110 | 128 | +16% |
| Emissions intensity, all on-farm sources (kg CO2e per kg liveweight) | 16.2 | 14.1 | -13% |
| Total emissions, all on-farm sources (t CO2e) | 89,204 | 89,738 | +0.6% |
| Gross margin per AE, change from S0 | n/a | +$65 | +$65 |

Total emissions stay almost flat because the station remains fully stocked. Intensity falls because higher weaning rates and fewer breeder deaths produce more liveweight.

| Change | Breeding performance, S0 to S2 | Culling, S2 to S3 | Total |
|---|---|---|---|
| Gross margin per AE | +$66 | -$1 | +$65 |
| Liveweight produced per AE (kg) | +15 | +2 | +17 |
| Emissions intensity, all on-farm sources (kg CO2e per kg liveweight) | -1.9 | -0.2 | -2.1 |

Almost all the gain comes from breeding performance (reproduction and breeder survival): about 90% of the liveweight and emissions intensity gains, and all of the gross margin gain (culling all empties slightly reduces it). Culling policy matters less as fertility improves: culling all empty cows adds 5 kg of liveweight per AE at median performance but 2 kg at achievable performance, because there are about half as many empty cows.

## Business case

The modelled gross margin gain is about $65 per AE, or about $3.2 million a year on 50,000 AE. Across one-at-a-time sensitivity tests of prices, direct cost, young stock mortality, cull age and steer sale weight, the gain ranges from $2.6 million to $3.9 million a year.

**Time matters.** Phased in from year 2 to full effect in year 10 and discounted at 5% over 30 years, the S3 change is worth about $36 million, or $87 per breeder joined per year. That is the most the whole program could cost each year and still pay. Halving calf loss alone has been costed at about $9 to $10 per breeder per year (Northern Gulf report, 2019 prices), so $87 has to cover a much larger set of measures.

**These figures are before the cost of achieving the improvement** (pregnancy testing, supplementation, culling and genetics). The gain is the ceiling a program must pay back against, not a net return. The Excel workbook (`model/herd_efficiency_model.xlsx`, Costs sheet) takes your own costs and returns net benefit and the break-even cost; its Stress test sheet repeats the comparison at a lower cattle price and in a poor season.

## Which changes to start with

The year-by-year engine prices ten specific changes against the baseline over 30 years (October 2026 prices):

![Ten Barkly interventions by annualised NPV and tonnes of CO2e avoided](diagrams/05-intervention-quadrant.png)

- **Do not feed phosphorus without testing.** No response was found on Barkly downs country, so it would cost about $1.4 million a year. Where tests show deficiency it returns about $0.9 million a year.
- **Fertility-selected bulls** return about $0.27 million a year with no large deficit, paying back in year 11.
- **Halving female deaths or calf loss** pays only if a method costs less than about $35 or $14 per female a year; no proven method exists yet.
- **Culling all empty cows on its own, holding steers to 3 years and feeding first-calf heifers** lose money at base prices.

![A suggested order: test for phosphorus, then station records, then bulls, then deaths and calf loss](diagrams/06-decision-order.png)

Per tonne of CO2e avoided, most changes that cut emissions intensity pay for themselves. Culling all empties costs about $23 a tonne. Holding steers longer raises intensity.

## Carbon

On an absolute basis, the modelled carbon abatement is zero because total emissions do not fall. On an illustrative intensity basis, it is about 13,400 t CO2e a year, worth about $0.51 million at $37.75 per ACCU. This is not eligible revenue for a new project under any open method (projects already registered under the closed herd management method can still earn credits during their crediting period). The intensity-basis figure follows the logic of the closed method, but the new method is expected to emphasise direct, verifiable methane abatement, so herd efficiency may be credited differently or not at all.

## Key risks and limitations

- **No seasonal variation:** a year-by-year engine follows the herd through each change, but every year has the same rainfall and prices, and drought is not modelled.
- **Intervention responses from other regions:** only the phosphorus no-response case comes from a Barkly trial.
- **Representative, not calibrated:** results do not describe any real business's performance.
- **Proxy regional values:** the Cash Cow Northern Downs values are a proxy benchmark for the Barkly, not confirmed regional values.
- **Emissions boundary:** on-farm livestock and diesel emissions only (enteric methane is 95% of them). No supplement, purchased inputs, land use or soil carbon.
- **Dated cost benchmark:** direct costs come from a case study of unknown year, when cattle prices were much lower. Freight is not deducted.
- **Empty cows:** they are not split by lactation status, so culling all empties may overstate what a station would cull.
- **Carbon illustrative:** the new method's rules are not yet known.

## Recommended next steps

1. **Calibrate with station records.** Station staff first compile and check several years of pregnancy test, mortality and weaning records by age class; then rerun the model.
2. **Cost the interventions.** Obtain supplier quotes and station estimates, including labour, for the cases above, starting with bull replacement and soil and blood phosphorus tests.
3. **Track the livestock method.** Assign one person to monitor government and MLA updates, then rerun the carbon estimate when the rules are published.
4. **Add seasonal and drought years** to the year-by-year engine before committing to a multi-year program.

See [docs/operations_calendar.md](operations_calendar.md) for when each lever is applied in the station year, and [docs/data_capture_plan.md](data_capture_plan.md) for what to record.

---

*All figures are modelled data for a representative enterprise. The full method and assumptions are in the [README](../README.md) and the [assumptions register](assumptions_register.md).*
