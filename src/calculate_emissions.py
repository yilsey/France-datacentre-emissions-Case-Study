"""Estimate greenhouse gas emissions from electricity use in France's data centres, based on the open data published in RTE."""

from pathlib import Path

import pandas as pd

# Folder of the repository (one level above this src folder),
# so the script works from any location.
REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "data" / "source"

SDES_FILE = SOURCE / "statistiques_sdes_consommation_electricite_data_centers_2024_donnees_v2.xlsx"
RTE_FILE = SOURCE / "rte_emission_factor.csv"

EXPECTED_YEARS = list(range(2018, 2025))  # 2018 to 2024
TOTAL_ROW = "Ensemble des centres de données"


def load_sdes_table():
    """Read the SDES table: electricity use (GWh) by data centre size group and year."""
    # The table starts at row 26 of the sheet "Figure 1" (header row),
    # followed by 5 size groups and the total for all data centres.
    table = pd.read_excel(SDES_FILE, sheet_name="Figure 1", header=25, nrows=6, index_col=0)
    table = table.dropna(axis=1, how="all")  # remove empty columns
    table.columns = table.columns.astype(int)  # years as numbers
    return table


def check_sdes_table(table):
    """Structural check: the 5 size groups must add up to the total in every year."""
    size_groups = table.drop(index=TOTAL_ROW)
    difference = (size_groups.sum() - table.loc[TOTAL_ROW]).abs()
    assert (difference < 0.01).all(), f"Size groups do not add up to the total:\n{difference}"


def load_electricity(table):
    """Keep only the total row, as a simple year / GWh table."""
    electricity = table.loc[TOTAL_ROW].reset_index()
    electricity.columns = ["year", "electricity_gwh"]
    return electricity


def load_emission_factors():
    """Read RTE grid emission factors (g CO2e per kWh) per year."""
    factors = pd.read_csv(RTE_FILE)
    return factors[["year", "factor_g_per_kwh", "method"]]


def calculate_emissions(electricity, factors):
    """Multiply electricity use by the grid emission factor, year by year."""
    # Join the two tables on the year. "inner" keeps only years present in both.
    results = electricity.merge(factors, on="year", how="inner")

    # GWh x g/kWh = tonnes: 1 GWh is 1,000,000 kWh, and 1,000,000 g is 1 tonne.
    results["emissions_tco2e"] = results["electricity_gwh"] * results["factor_g_per_kwh"]
    return results


def check_results(results):
    """Structural checks: stop the script if the data has the wrong shape."""
    assert results["year"].tolist() == EXPECTED_YEARS, "A year is missing or duplicated"
    assert results.notna().all().all(), "There are empty values"
    assert (results["electricity_gwh"] > 0).all(), "Electricity use must be positive"
    # French grid intensity has stayed well below 100 g CO2e/kWh in recent decades (RTE).
    assert results["factor_g_per_kwh"].between(0, 100).all(), "Emission factor out of range"


def flag_unusual_changes(results, threshold=0.20):
    """Plausibility check: flag year-on-year changes above 20%. These are not errors,
    but each one needs an explanation in the findings."""
    for column in ["electricity_gwh", "factor_g_per_kwh", "emissions_tco2e"]:
        change = results[column].pct_change()
        for year, value in zip(results["year"], change):
            if abs(value) > threshold:
                print(f"FLAG: {column} changed {value:+.0%} in {year}, needs an explanation")


if __name__ == "__main__":
    table = load_sdes_table()
    check_sdes_table(table)

    electricity = load_electricity(table)
    factors = load_emission_factors()
    results = calculate_emissions(electricity, factors)
    check_results(results)

    columns = ["year", "electricity_gwh", "factor_g_per_kwh", "emissions_tco2e"]
    print(results[columns].round(1).to_string(index=False))
    print("\nAll structural checks passed.\n")
    flag_unusual_changes(results)
