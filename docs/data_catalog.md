# List of data sources

The estimate is based on information from three sources: one for electricity use, one for the grid emission factor and the 2030 projection, and one for validation. All three are French official or regulatory publications.

## Selection criteria

The sources were selected based on the following criteria:

\- The publisher provides a detailed explanation of how the data is produced.\
\- The coverage is at least national, in line with the scope of the analysis (mainland France).\
\- The data is available at national level and by year.\
\- The data covers at least the last five years.\
\- The data is available in PDF reports, web pages or downloadable Excel files.

The five-year criterion applies to the calculation sources (2018-2024). The validation source covers the years available (2021-2024), and the projection uses RTE's 2030 scenarios.

## Sources

| Topic | Publisher | Source | Released | Retrieved | Retrieval method | Licence | Verification |
|---|---|---|---|---|---|---|---|
| Electricity use, 2018-2024 | SDES (Service des données et études statistiques, French ministry for ecological transition) | [Data centre electricity consumption, 2024 edition](https://www.statistiques.developpement-durable.gouv.fr/la-consommation-delectricite-des-data-centers-en-2024) | July 2026 | December 2026 | Excel download, read by the script | Licence Ouverte (Etalab 2.0) | The five site-size groups add up to the national total every year; the 2024 total (4.3 TWh) and growth since 2018 (+31%) match the SDES summary |
| Grid emission factor, 2018-2024 | RTE (Réseau de transport d'électricité, French grid operator) | Bilan électrique [2023](https://analysesetdonnees.rte-france.com/bilan-electrique-2023/emissions) and [2024](https://assets.rte-france.com/analyse-et-donnees/2025-03/BE2024%20-%20Chapitre%20%C3%89missions.pdf), emissions chapter | 2024 and 2025 | December 2026 | Values stated in the text (2021-2024) and read from Figure 5.2 (2018-2020) | Not stated for report figures | One consistent series; each value keeps its source and page; factors between 0 and 100 g CO2e/kWh; the 2022 peak matches the nuclear outages reported by RTE |
| Published emissions, 2021-2024 (validation) | Arcep (Autorité de régulation des communications électroniques, des postes et de la distribution de la presse, French telecoms regulator) | ["Pour un numérique soutenable", 2026 edition](https://www.arcep.fr/uploads/tx_gspublication/pour-un-numerique-soutenable_edition2026_infographies.pdf) | May 2026 | December 2026 | Values read from the infographic summary | Licence Ouverte | Implied factor (emissions / electricity) calculated to explain the gap with this estimate |
| Data centre demand, 2030 (projection) | RTE | [Bilan prévisionnel 2025, consumption chapter](https://assets.rte-france.com/prod/public/2025-12/2025-12-23-bilan-previsionnel-2025-consommation.pdf), page 28 | December 2025 | December 2026 | Values read from Figure 2.10 | Not stated for report figures | RTE's 2024 value for dedicated sites (4 to 5 TWh) is close to the SDES total (4.3 TWh) |

## Notes

- **Scope coverage.** The sources cover part of the national picture, not all of it: SDES counts sites above 1 GWh per year, and Arcep counts colocation data centres only (about 160 sites). They are still credible official sources and a good starting point.
- **Source reviewed but not used.** Electricity Maps was left out because its values were read by hand from the public map (the API is paid) and are not directly comparable with RTE's.
