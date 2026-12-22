# Forest carbon in the Arkansas Delta: FIA inventory and FVS management scenarios

Live page: https://sandy9687.github.io/projects/arkansas-forest-carbon/

Two questions at the heart of an improved forest management (IFM) carbon project, answered for the forests of the Arkansas Delta from public data:

1. **How much carbon do the forests hold today, and how sure are we?** A design-based estimate from USDA Forest Service Forest Inventory and Analysis (FIA) plots, evaluation 52501 (plots measured 2021 to 2025), for the state, the Delta, each forest type and every county.
2. **How much more carbon would a longer harvest cycle hold than a common-practice baseline?** Every privately owned, stocked Delta stand that FIA measured (412 stands) grown for 100 years in the Forest Vegetation Simulator (FVS) Southern variant under three prescriptions.

> **A methods demonstration, not a registered carbon project.** The harvest rules are simple illustrations. A real project uses the landowner's own cruise data, a baseline justified under the registry's rules (for example ACR's IFM methodology) and third-party verification.

## Results (run of 22 December 2026)

| | Value |
|---|---|
| Arkansas forest land | 18.84 million acres (SE 0.11 million) |
| Live-tree carbon, Arkansas | 562.1 million t C (±1.0%), 29.8 t C per forest acre |
| Live-tree carbon, Delta (FIA units 1 and 2) | 74.4 million t C (±3.3%) on 2.26 million forest acres, 33.0 t C per acre |
| Largest Delta forest type | Oak / gum / cypress: 34.7 million t C, 41.0 t C per acre |
| Delta private forest | 1.79 million acres at 30.3 t C per acre (public land: 43.3) |
| FVS runs | 1,236 (412 stands × 3 prescriptions), none failed |
| 100-year average, t CO2e per acre (stand + wood products) | No harvest 332, extended rotation 264, diameter-limit baseline 204 |
| Extended rotation minus baseline | **60.1 t CO2e per acre** (90% interval 56.0 to 64.2, ±6.7%) |

± values are one standard error unless stated. All the numbers are in `outputs/`.

## Data (all public, no login)

| Data | Source |
|---|---|
| Plot, condition, tree and population tables for Arkansas | USFS FIA DataMart, CSV: https://apps.fs.usda.gov/fia/datamart/CSV/ |
| FVS-ready stand and tree tables (`FVS_STANDINIT_COND`, `FVS_TREEINIT_COND`) | Same download |
| County boundaries | U.S. Census Bureau cartographic boundary files, 2023, 1:500,000 |
| Growth model | FVS Southern variant (SN), USFS source release 2027.1.1, through the [`fvs2py`](https://github.com/Vibrant-Planet-Open-Science/fvs2py) and `fvs-runtime` packages |

## Method

- **Database.** FIA tables are loaded into DuckDB with primary keys and indexes on the join columns (`data/fia_ar.duckdb`, rebuilt by the notebook). Eight SQL integrity checks must return zero before any estimate is made: orphan trees and conditions, negative carbon, impossible proportions, duplicate plot assignments, and stratum weights and plot counts that must match the population tables.
- **Plot values in SQL.** Views sum `TPA_UNADJ × (CARBON_AG + CARBON_BG)` for live trees 1 inch and larger, with FIA's microplot and subplot adjustment factors, and forest area from `CONDPROP_UNADJ`.
- **Estimator.** Post-stratified estimation (Bechtold and Patterson 2005): totals, variances and the ratio estimate of carbon per forest acre with its covariance term. Counties are estimated as domains inside FIA's survey-unit design. Check: with every plot set to "all land" the estimator returns exactly the 34,034,243 acres of land FIA used; the 75 county totals add up to the state total.
- **FVS.** Stands are written to a SQLite input database that FVS reads with `DSNIN`. Keyword sets are in `fvs_runner.py`: `THINDBH` for the baseline (remove 90% of trees 12 in. DBH and larger every 20 years from year 0), `THINABA` for the extended rotation (harvest from above to 90 sq ft/ac basal area in years 20 and 60), and none for growth only. The Fire and Fuels Extension reports carbon (`CARBREPT`, `CARBCUT`, Jenkins equations) and the database extension (`CARBREDB`) returns it to Python. Runs use 3 worker processes because the FVS library keeps state in global memory.
- **Scenario statistics.** Each stand's 100-year average of stand carbon plus harvested carbon still stored, converted from US tons C to t CO2e, weighted by the acres the stand represents. A 2,000-sample bootstrap over stands gives the 90% interval. An ACR-style uncertainty deduction would apply only if the interval's half-width exceeded 10% of the mean.

## Limits

- The baseline is a simple rule, not a defended common-practice baseline.
- The Southern variant models stump sprouting but not new seedlings, so regrowth after harvest is understated in every scenario and most in the baseline. This widens the gap between scenarios.
- FVS reports carbon after any harvest in a reporting year, so the baseline's year-0 value (134 t CO2e/ac) is after its first cut; the stands start at 161.
- The uncertainty reflects the spread across FIA stands in the whole Delta, not a single property's cruise.
- EVALIDator, the Forest Service's estimation service, returned errors on the day of the run, so the official cross-check could not be made. The notebook tries it again on every run.

## Run it

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

Download the Arkansas CSV tables listed in the notebook into `data/raw/csv/` and run `forest_carbon.ipynb` top to bottom. The FVS runs take about 14 minutes on 3 cores and are cached in `outputs/fvs_runs.csv`; delete that file to rerun them.

## Files

- `forest_carbon.ipynb`: the analysis, in explained sections
- `fvs_runner.py`: FVS keyword files and the worker that runs one stand
- `outputs/`: estimates, checks, FVS results (CSV and JSON)
- `figures/`: map and charts
- `index.html`, `app.js`, `app.css`, `data/data.js`: the web page
