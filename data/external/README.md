# External data

Public data used to check the model. These files are **real published statistics**, not modelled data. The modelled outputs are in `data/processed/` and `data/marts/`.

## Committed here

### `abares_regional_nt_qld.csv`

- **Source:** ABARES Farm Data Portal, regional historical estimates (`fdp-regional-historical.csv`), Department of Agriculture, Fisheries and Forestry. https://www.agriculture.gov.au/sites/default/files/documents/fdp-regional-historical.csv
- **Licence:** Creative Commons Attribution 4.0 International (CC BY 4.0), as stated at https://www.agriculture.gov.au/copyright. No attribution string is prescribed for this file.
- **Attribution:** Source: ABARES Farm Data Portal, regional historical estimates, Department of Agriculture, Fisheries and Forestry, licensed CC BY 4.0. Subset and calculations by this project. Not endorsed by ABARES.
- **Retrieved:** 22 December 2026 (column `retrieved`).
- **What was kept:** the 12 NT and Queensland regions and ten variables (`Beef cattle receipts ($)`, `Beef cattle sold (no.)`, `Beef cattle transferred off farm (no.)`, `Beef herd at 30 June (no.)`, `Total cash costs ($)`, `Total cash receipts ($)`, `Farm cash income ($)`, `Rate of return ex. capital appreciation (%)`, `Area operated at 30 June (ha)`, `Sample Contributing`), 1990 to 2025. Columns: `region`, `variable`, `year`, `value`, `rse` (relative standard error, %), `retrieved`. Blank values stay blank.
- **Limits:** regional means over a small sample of farms (8 to 10 in the Barkly in recent years). The survey is a sample, and RSE tells you how far to trust each figure.
- **Rebuild:** `python -m herd.ingest_abares`.

### `abs_cpi_all_groups_quarterly.csv`

- **Source:** Australian Bureau of Statistics, Consumer Price Index, Australia, dataflow `ABS,CPI,2.0.0`, series key `1.10001.10.50.Q` (index numbers, all groups CPI, original series, Australia, quarterly). https://data.api.abs.gov.au
- **Licence:** CC BY 4.0 (https://www.abs.gov.au/website-privacy-copyright-and-disclaimer).
- **Attribution:** Source: Australian Bureau of Statistics, Consumer Price Index, Australia, CC BY 4.0. Annual means and ratios calculated by this project.
- **Dataflow flag:** the ABS API marks this dataflow with the annotation `NonProductionDataflow`. The series is used only as a deflator for the price stress test (ratios between years), so a revision to the index level would not change the method. `python -m herd.ingest_abs` stops with a clear message if the series key or the layout of the response changes.
- **Retrieved:** 22 December 2026. 2009-Q1 to 2026-Q3 (71 quarters). `base_period` is the ABS `BASE_PERIOD` code as returned.
- **Rebuild:** `python -m herd.ingest_abs`.

## Not committed: MLA price indicators

MLA's Market Reports, Data and Information Terms of Use limit the data to personal use and require MLA's written consent to publish or pass on the data or information in it. **No MLA data, raw or summarised, and no figure derived from it, is committed in this repository.** `python -m herd.ingest_mla` saves the raw responses to `data/raw/mla/` (gitignored), and the local MLA tables and outputs go to `data/local/` (gitignored). See "Data access" in the main README for how to rebuild them with your own access.
