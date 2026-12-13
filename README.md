**Status:** case study for the Open Earth Foundation, Climate Mitigation Data Engineer role. Not reviewed by a second person, so the results are a first estimate and not ready to publish.

# France data centres: emissions from electricity use, 2018-2024

This repository presents a case study that estimates the greenhouse gas emissions from the electricity used by data centres in mainland France, from 2018 to 2024, with a projection to 2030 based on RTE's forecast (Bilan prévisionnel 2025). The estimate is built at activity level: electricity use multiplied by the grid emission factor of each year, following the GHG Protocol Scope 2 location-based method.

## Sources and assumptions

- **SDES** (Service des données et études statistiques, French ministry for ecological transition): electricity use of data centres, 2018-2024, all sites above 1 GWh per year (data centre electricity consumption dataset, 2024 edition).
- **RTE** (Réseau de transport d'électricité, French grid operator): grid emission factor, 2018-2024 (Bilan électrique 2023 and 2024, emissions chapter), and 2030 demand scenarios (Bilan prévisionnel 2025).
- **Arcep** (Autorité de régulation des communications électroniques, des postes et de la distribution de la presse, French telecoms regulator): published emissions of colocation data centres, used for validation ("Pour un numérique soutenable", 2026 edition).

The 2030 projection uses the two demand scenarios presented by RTE in its Bilan prévisionnel 2025: 10 TWh if 30% of the data centre projects that asked for a grid connection are built, and 15 TWh if 60% are built.

A year-to-year change above 21% is flagged for explanation. The threshold is three times the largest yearly change in electricity use over 2018-2024 (7%).

## Main results

Electricity use grew steadily, but emissions followed the grid emission factor, which rose and fell with the availability of French nuclear power.

| Year | Electricity (GWh) | Grid factor (g CO2e/kWh) | Emissions (thousand t CO2e) |
|---|---|---|---|
| 2018 | 3,311 | 38 | 126 |
| 2019 | 3,481 | 37 | 129 |
| 2020 | 3,531 | 35 | 124 |
| 2021 | 3,751 | 37 | 139 |
| 2022 | 3,910 | 54 | 211 |
| 2023 | 4,052 | 32 | 130 |
| 2024 | 4,339 | 21.7 | 94 |

By 2030, with RTE's demand scenarios of 10 to 15 TWh, emissions could reach 217 to 546 thousand tonnes CO2e, depending on demand and on the grid factor.

## Method

Emissions (t CO2e) = electricity use (GWh) x grid emission factor (g CO2e/kWh)

GWh multiplied by g/kWh gives tonnes directly. The result is validated against the emissions published by Arcep for colocation data centres (about 160 sites).

## How to run

Requirements: Python 3.12 (tested with 3.12.5). The library versions are listed in `requirements.txt`.

From the repository folder:

```
py -m pip install -r requirements.txt
py src/calculate_emissions.py
```

The script reads the source files, runs the data validation, prints the results and writes the tables and charts to the `outputs` folder. If a structural check fails, the script stops with a message. Changes above 21% are not errors: they are printed as flags that need an explanation.

- If the script stops, read the error: close files open in Excel (`PermissionError`), check file names and folders (`FileNotFoundError`), or fix the source file named in the failed check (`AssertionError`).

## What the script does

1. Reads the SDES electricity table and checks that the five site-size groups add up to the total.
2. Multiplies electricity use by the RTE grid factor, year by year.
3. Runs structural checks (no missing years, no empty values, values in range) and flags changes above 21% from one year to the next.
4. Compares the result with Arcep's published emissions.
5. Projects 2030 emissions from RTE's two demand scenarios (10 and 15 TWh) with two fixed grid factors (21.7 g CO2e/kWh from 2024 and 36.4 g CO2e/kWh, the 2018-2024 average).
6. Saves the tables and charts.

## Outputs

| File | Content |
|---|---|
| emissions_results.csv | Electricity, grid factor and emissions, 2018-2024 |
| arcep_comparison.csv | This estimate next to Arcep's figures, 2021-2024 |
| projection_2030.csv | 2030 emissions for each demand scenario and grid factor |
| chart_1_electricity.png | Electricity use and grid factor by year |
| chart_2_emissions.png | Emissions by year |
| chart_3_arcep_check.png | Comparison with Arcep, 2024 |
| chart_4_projection_2030.png | Emissions projection to 2030 |

## Repository structure

```
data/source/calculation/   electricity use (SDES) and grid factor (RTE)
data/source/validation/    published emissions (Arcep)
data/source/projection/    2030 demand scenarios (RTE)
src/                       calculation script
outputs/                   results tables and charts
docs/                      data catalog, methodology, findings, AI workflow, reflection
```

Quality, retrieval dates and licences of each source are in the data catalog.

## Documentation

- Data catalog → `docs/data_catalog.md`
- Methodology → `docs/methodology.md`
- Findings → `docs/findings.md`
- AI workflow → `docs/ai_workflow.md`
- Reflection → `docs/reflection.md`

## Licence

The code is under the MIT licence. The source data keeps the licence of each publisher, listed in the data catalog.
