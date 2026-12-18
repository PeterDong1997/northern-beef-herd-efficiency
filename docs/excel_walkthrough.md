# Excel workbook walkthrough

`model/herd_efficiency_model.xlsx` is the herd model as live Excel formulas, with a cost and net benefit calculator. Rebuild it with `.venv/bin/python -m herd.workbook`. All figures are modelled data for a representative breeding station, not a real business's performance.

**Colours:** yellow cells with blue text are inputs; everything else is a formula, except the Year by year sheet and the Python reference values on Checks, which are labelled as values. Inputs refuse impossible values (a rate above 100%, for example).

## The three questions

1. **What should we do first?** Scenarios sheet, section C, and the Summary. Better breeding and survival (S0 to S2) gives almost all the gross margin gain; culling all empty cows on top (S2 to S3) adds a little liveweight and slightly lowers margin.
2. **How much can we spend before it stops paying off?** Costs sheet. The break-even annual cost per AE equals the gross margin gain per AE. The same total is also shown per breeder joined.
3. **Does it still hold in a bad year?** Stress test sheet. Net benefit per AE under normal conditions, a low cattle price and a poor season.

## Sheets

| Sheet | What it does | Limits |
|---|---|---|
| Summary | Pick a scenario; see its change from S0 in gross margin per AE, liveweight per AE, emissions intensity and total emissions (all on-farm sources). One chart shows intensity and total emissions together. | Gross margin appears only as a change, never as absolute profit. |
| Inputs | Every parameter with its register ID, unit, source and status. Scenarios are a performance set plus a culling share. | Values come from the [assumptions register](assumptions_register.md); several are assumptions. |
| Model | One column per case, read down: parameters, class tables, cohort by age, herd structure, emissions, gross margin, results. Same order as `src/herd/model.py`. | Steady state. Cull age is limited to 3 to 12 years. |
| Scenarios | S0, S1, S2, S3 and NF side by side, changes from S0, and the two-step split: breeding and survival (S0 to S2) then culling (S2 to S3). Emissions come from the Emissions sheet, so they count all on-farm sources. | The split depends on the order of the steps. NF is a contrast, not a management option. |
| Emissions | Manure methane, nitrous oxide and diesel added to enteric methane, for every scenario and for the four Stress test cases. Choose the GWP set (AR5, AR4 or AR2) on Inputs section H. Shows intensity with and without live export steers, and the carrying capacity that holds total emissions at S0. | Supplement, purchased inputs, land use and soil carbon are not counted. The Checks sheet compares with Python at AR5. |
| Economics | 30-year cash flow of each change from S0, phased in by the years on Inputs section I, with NPV, annualised value and the break-even cost per breeder per year. | Steady-state gains ramped in; for herd numbers in the transition years, see Year by year. Implementation costs are not entered here. |
| Year by year | Values from the year-by-year engine (`src/herd/dynamic.py`): S1 to S3 against the phase-in ramp, the Northern Gulf published case reproduced (Tables 80 and 82), and a 30-year table of AE, breeders joined, weaners and the change in net cash, with a chart of the cumulative change. | Values, not formulas: Inputs on the workbook do not change them. Rebuild the workbook after changing the model. |
| Interventions | Values from the intervention library (`src/herd/interventions.py`): ten Barkly cases against S0 with annualised NPV, peak deficit, payback, break-even cost, emissions avoided and cost per tonne of CO2e; the abatement cost curve with a chart; and the twelve Katherine published cases beside the engine's results. | Values, not formulas. No carbon income is counted; the carbon price is a reference line only. The two "halve" cases have no proven method. |
| Costs | Six cost items (pregnancy testing, heifer management, supplementation, genetics, extra labour, record keeping). Unit costs are blank: enter your own. Gives annual cost per AE, net benefit per AE, break-even cost and total annual net benefit. | Benefits of single measures cannot be added together; each scenario is a package. Costs are not matched to benefits line by line. |
| Stress test | S0 and the chosen scenario under normal, low price and poor season conditions, using the same conditions for both. Emissions count all on-farm sources. | A static test of a steady-state model: it does not show destocking or recovery after a drought. Poor season levels (T02, T03) are assumptions. |
| Checks | Excel results against Python `run()` for every scenario and condition, plus the Emissions and Economics sheets at their default settings, with the difference, tolerance (0.1%) and pass or fail. | Python values are written when the workbook is built; rebuild after changing `model.py`. |
| Practice data | A plain table of synthetic muster records for PivotTable practice. No PivotTable is included. | Synthetic, with some entry errors on purpose. |

## Scope

On-farm livestock and diesel emissions only: not a complete life cycle assessment or a natural capital assessment. Every sheet that reports emissions counts all on-farm sources at the GWP set chosen on Inputs section H. The Model sheet's results block shows the all-source total and intensity first, with enteric methane as a line under them, and the Emissions sheet breaks the total down by source. The Cash Cow Northern Downs values are a proxy benchmark for the Barkly, not confirmed regional values. If the chosen scenario cannot replace its own heifers in a stress condition (S1 in a poor season), the Stress test sheet shows n/a rather than a misleading number.

## Testing

`tests/test_workbook.py` checks the file structure and, when LibreOffice is installed, recalculates the workbook headless and compares every scenario with Python within 0.1%. Without LibreOffice those tests are skipped with a message (`brew install --cask libreoffice`), not passed.
