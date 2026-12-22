# Power BI dashboard

Two versions of the dashboard sit in this folder.

- `northern_beef_herd_efficiency.pbip` and its two folders: a Power BI Project with seven pages, written by `src/herd/powerbi.py`. It reads the reporting views exported to `data/marts/` by the DuckDB warehouse (`python -m herd.warehouse`). This is the current version.
- `northern_beef_herd_efficiency.pbix`: the earlier three-page report, kept until the project has been opened and saved over it.

All figures are modelled for a representative enterprise. Compare differences between scenarios, not absolute profit.

## Open the project

1. Run `.venv/bin/python -m herd.export`, then `.venv/bin/python -m herd.warehouse`, so `data/processed/` and `data/marts/` are current.
2. Open `powerbi/northern_beef_herd_efficiency.pbip` in Power BI Desktop (Windows).
3. Select **Transform data > Edit parameters** and set **DataFolder** to the full path of `data/marts` on your computer, for example `C:\Users\you\Downloads\northern-beef-herd-efficiency-main\data\marts\`. Every query reads its CSV through this one parameter.
4. Select **Refresh**. The tables load from the mart CSVs; the project files hold no data. Each table keeps its earlier name (`fact_scenario`) and reads the view of the same name with a `v_` prefix (`v_fact_scenario.csv`), which has the same columns and rows as the old CSV.
5. To keep a single file, select **File > Save as** and save it as `northern_beef_herd_efficiency.pbix` over the earlier report.

If Desktop does not offer to open the .pbip, turn on these three options under **File > Options and settings > Options > Preview features**, then restart Desktop: *Power BI Project (.pbip) save option*, *Store semantic model using TMDL format* and *Store reports using enhanced metadata format (PBIR)*.

The project was written without Power BI Desktop, so it has been checked as files (the semantic model loads in the Analysis Services library, and `tests/test_powerbi.py` checks every field reference and filter value) but not refreshed. If a query fails on refresh, the error names the table and column.

After a change to the model or the mart columns, run `.venv/bin/python -m herd.powerbi` to rewrite the project. Changes made in Desktop and saved to the .pbip are overwritten by that command, so keep layout changes in the .pbix or copy them into `powerbi.py`.

## Pages

| Page | What it shows |
|---|---|
| Overview | Selected scenario against S0: liveweight per AE, gross margin change, emissions intensity and total emissions (all on-farm sources), the intensity of every scenario, and how breeding performance and culling split the fall in intensity |
| Interventions | Ten intervention cases: annualised NPV against emissions avoided, with payback year, peak cash deficit and break-even cost |
| Abatement cost | Cost per t CO2e avoided against the $37.75 ACCU reference price, and the tonnes each case avoids |
| 30-year projection | Cumulative cash against S0 while each scenario phases in, NPV, share of the full value kept, payback and peak deficit; and the selected intervention year by year |
| Emissions | Emissions by source and scenario, the share of the S3 gain kept if total emissions are held at S0, published intensities against the model on the same basis, and enteric methane by animal class |
| Checks | Katherine published interventions against the model, Northern Gulf cases reproduced, sensitivity of the S3 gain to each assumption, and carbon value at different ACCU prices |
| Market and survey check | The S3 gain at each year's real steer price level, annual heifer and cull cow price ratios against F02 and F03 (both from local MLA data), and the ABARES Barkly survey (nominal and in dollars of the latest full CPI year) beside the model's S0 and S3 with a reliability flag from the survey's relative standard error |

**The MLA visuals are empty on a fresh clone.** MLA's terms allow personal use only, so no MLA data and no MLA-derived figure is committed. `v_price_annual` and `v_price_stress` are written to `data/marts/` only when you have rebuilt them locally (see "Data access" in the main README), and they are gitignored. Until then their queries return empty tables, so the refresh still works, and a text box on the page says why. The Barkly survey table reads committed data and always works.

Two tables have no page yet: `v_register_status` (register rows by section and simplified status) and `v_intervention_quadrant` (annualised NPV, annualised avoided t CO2e, cost per t, payback year and a quadrant label for each intervention).

## Before committing a .pbix or a screenshot

**Warning: a refresh with local MLA marts embeds MLA data in the .pbix.** `powerbi/northern_beef_herd_efficiency.pbix` is tracked. MLA's terms allow personal use only, so MLA data and figures derived from it must never be committed, and that includes the data cached inside a .pbix and anything visible in a screenshot. Any .pbix or screenshot to be committed must come from a fresh clone with no `data/marts/v_price_*.csv`, and the two price visuals on "Market and survey check" must be empty. If you have refreshed with local MLA marts, do not save over the tracked .pbix and do not stage it.

## Figures to check after the refresh

The model's numbers did not change when the data moved to the warehouse (`tests/test_warehouse.py` checks every mart against the CSV it replaces), so the existing figures hold. The last two rows are the new tables.

| Page | Selection | Expected |
|---|---|---|
| Overview | S3 (default) | Liveweight 127.5 kg per AE; gross margin +$65 per AE vs S0; intensity 14.07; intensity −13.0%; total 89,738 t CO2e, +0.6% |
| Overview | Waterfall | Breeding performance −1.89, culling −0.22 |
| Interventions | | 5 cases pay and cut emissions; phosphorus (deficient-country response) $903,759 a year and 8,221 t avoided |
| Abatement cost | | 6 cases below the carbon price; cull all empty cows $22.87 per t |
| 30-year projection | S3 (default) | NPV $35,076,580; annualised $2,281,782; 95.5% of the full value kept; no cash deficit |
| 30-year projection | S1 | Peak cash deficit −$5,287,036; no payback in 30 years |
| Emissions | | Enteric methane 95.0% of S0 emissions; S3 keeps 96.7% of its gain under the cap and gives up 298 AE; Kimberley published 19.2 against 16.2 in the model |
| Checks | | Same sign 12 of 12; same rank 9 of 12; steer price moves the gain by ±$13.06 per AE; carbon value $507,229 at $37.75 |
| Market and survey check | Slicer: Beef cattle receipts per head sold (default) | Barkly table, 2016 to 2025 (10 rows), with nominal and real survey columns. 2025: survey $1,377 per head sold (nominal and real are equal in the base year), RSE 33% "use with caution", 9 farms; model S0 $1,236, S3 $1,234. 2016: survey $1,228 nominal, $1,606 real (2025 dollars), RSE 13% "reliable", 8 farms |
| Market and survey check | Slicer: Turnoff, sold plus transferred off farm | Model S0 0.245, S3 0.281 in every year. Survey 2016 0.472 (reliable); 2025 0.630 (RSE 41%, use with caution) |
| Market and survey check | Price visuals (local MLA data only) | Empty without local MLA data. With it, the line ends at the S3 annualised NPV on the 30-year projection page ($2,281,782) in the latest full price year, and the ratio table has one row for each year from 2010, with the part year marked Full year = False |
| Tables (no page) | `v_register_status` | 154 rows in total over all sections; 11 mixed, 16 not_applicable, 1 test_anchor |
| Tables (no page) | `v_intervention_quadrant` | 10 rows; 5 "pays and cuts emissions"; phosphorus with no response is "no emissions change" |

## Finishing touches in Desktop

- **Interventions:** a zero line on each axis of the scatter makes the four quarters clearer (**Format > Reference line > X-axis constant line** and **Y-axis constant line**, value 0).
- **Abatement cost:** feeding first-calf heifers before calving (about $6,000 per t) is filtered off the cost chart so the other bars stay readable; remove the visual filter to show it.
