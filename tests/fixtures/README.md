# Test fixtures

No test calls a network service. These files stand in for the responses the ingest commands read.

| File | What it is | Real or synthetic |
|---|---|---|
| `abares_sample.csv` | 25 rows of the ABARES Farm Data Portal regional historical file (raw layout: Variable, Year, ABARES region, Value, RSE): the NT Barkly Tablelands, one Queensland and one New South Wales region | Real rows. CC BY 4.0, so they may be committed |
| `abs_cpi_sample.csv` | Six quarters of the ABS all groups CPI response (SDMX CSV, series key 1.10001.10.50.Q) | Real rows. CC BY 4.0 |
| `mla_synthetic_indicator.json` | An `/indicator` response listing the six cattle indicators the ingest uses | **Synthetic.** Same field names and structure as the MLA Statistics API |
| `mla_synthetic_report_page1.json`, `mla_synthetic_report_page2.json` | Two pages of a `/report/5` response: five invented daily rows for one indicator in March 2001 | **Synthetic.** Invented values (round numbers, including a zero head-count day), not MLA data |

**No real MLA row is committed anywhere**, including here. MLA's Market Reports, Data and Information Terms of Use limit the data to personal use, so the MLA fixtures are invented. Each synthetic file carries a `SYNTHETIC` key that says so. Tests that need daily prices (`tests/test_market.py`) build invented series in the test code.
