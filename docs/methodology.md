# Methodology

The estimate covers the emissions from the electricity used by data centres in mainland France, from 2018 to 2024, with a projection to 2030. It follows the GHG Protocol Scope 2 Guidance, location-based method: electricity use multiplied by the average emission factor of the national grid.

## Boundary

- **Geography:** France (mainland France; overseas territories are not included).
- **Sites:** all data centres using more than 1 GWh of electricity per year, as identified by SDES.
- **Period:** 2018-2024, with a projection to 2030.
- **Emissions:** Scope 2, location-based. In the Global Protocol for Community-Scale GHG Emission Inventories (GPC) used by city inventories, this corresponds to grid electricity used in commercial buildings (sector I.2.2).

## Calculation

Emissions (t CO2e) = electricity use (GWh) x grid emission factor (g CO2e/kWh)

Since 1 GWh is 1,000,000 kWh and 1,000,000 g is 1 tonne, GWh multiplied by g/kWh gives tonnes directly.

## Inputs

| Input | Values | Source |
|---|---|---|
| Electricity use | 3,311 GWh (2018) to 4,339 GWh (2024) | SDES |
| Grid emission factor | 21.7 to 54 g CO2e/kWh | RTE, Bilan électrique |
| Published emissions (validation) | 124,000 to 178,000 t CO2e (2021-2024) | Arcep |
| 2030 demand scenarios | 10 and 15 TWh | RTE, Bilan prévisionnel 2025 |

Sources, dates and licences are listed in the data catalog.

## Data preparation

The work involves both manual and automated steps. In the manual step, the SDES Excel file was downloaded as published, and the RTE and Arcep values were transcribed from their reports into small CSV files. Some values are stated in the text, while others are read from figures. Each CSV row includes the source, page or figure, and the method used, so every value can be traced back. The script then runs all the next steps automatically: reading the files, calculating the emissions, running the quality control, and producing the tables and charts.

## Quality control

Structural rules stop the script if a year is missing, a value is empty, electricity is not positive, a grid factor is outside 0-100 g CO2e/kWh, or the SDES size groups do not add up to the total. Plausibility flags print a warning when a value changes more than 21% from one year to the next (three times the largest yearly change in electricity use, 7%); they flag 2022-2024, all explained by the grid factor. Validation compares the result with Arcep's published emissions and calculates Arcep's implied factor to explain the gap.

## Assumptions

The most critical assumption is the grid emission factor, as the result is more influenced by this factor than by electricity use. RTE's factor was selected because it is the recognised national source, in line with the GPC hierarchy, which recommends national data first. Arcep's implied factor is about three times higher.

Other assumptions:

- Data centres use the national average grid mix.
- Sites above 1 GWh per year represent the sector. SDES estimates total consumption between 4.3 and 6 TWh.
- The 2018-2020 factors are read from a chart, with an uncertainty of about 1 g CO2e/kWh.
- The 2030 grid factor is not predicted; it is tested using two fixed values.

## 2030 projection

RTE gives two demand scenarios:

- 10 TWh if about 30% of the data centre projects are built.
- 15 TWh if about 60% are built.

Each scenario is calculated with two fixed grid factors: 21.7 g CO2e/kWh (the 2024 value) and 36.4 g CO2e/kWh (the 2018-2024 average).

The chart lines between 2024 and 2030 only join the two points; RTE does not give the years in between.

## Limitations

The estimate is a lower bound: SDES does not capture electricity use from small data centres, so the total is incomplete. The grid factor used is RTE's, which counts only direct emissions from French power production; imported electricity and life-cycle emissions are outside it. The validation against Arcep is therefore indicative rather than a confirmation: Arcep and SDES do not cover the same sites, so the comparison explains the gap instead of closing it. Finally, RTE's 2030 scenarios describe data centres on dedicated sites, a scope close to but not identical to SDES's.
