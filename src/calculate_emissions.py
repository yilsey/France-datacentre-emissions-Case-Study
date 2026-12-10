# Data centre emissions in France, 2018-2024
# Scope 2, location-based: electricity use (SDES) x grid emission factor (RTE)
# Run from the repository folder: py src/calculate_emissions.py

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

# paths relative to the repository, so the script runs on any computer
REPO = Path(__file__).resolve().parent.parent
CALCULATION = REPO / "data" / "source" / "calculation"
VALIDATION = REPO / "data" / "source" / "validation"
OUTPUTS = REPO / "outputs"

SDES_FILE = CALCULATION / "statistiques_sdes_consommation_electricite_data_centers_2024_v2.xlsx"
RTE_FILE = CALCULATION / "rte_emission_factor.csv"
ELECTRICITYMAPS_FILE = VALIDATION / "Electricitymaps_carbon_intensity.csv"
ARCEP_FILE = VALIDATION / "arcep_data_centres.csv"

EXPECTED_YEARS = list(range(2018, 2025))
TOTAL_ROW = "Ensemble des centres de données"

# high case: Arcep's implied scope 2 factor in 2024 (162,000 t / 2.7 TWh = 60 g CO2e/kWh)
HIGH_FACTOR = 60


def load_electricity_data():
    # SDES table starts at row 26 of sheet "Figure 1": 5 size groups + total, in GWh
    table = pd.read_excel(SDES_FILE, sheet_name="Figure 1", header=25, nrows=6, index_col=0)
    table = table.dropna(axis=1, how="all")
    table.columns = table.columns.astype(int)
    return table


def check_electricity_data(table):
    # the 5 size groups must add up to the total every year
    size_groups = table.drop(index=TOTAL_ROW)
    difference = (size_groups.sum() - table.loc[TOTAL_ROW]).abs()
    assert (difference < 0.01).all(), f"size groups do not add up to the total:\n{difference}"


def get_total_electricity(table):
    # keep only the total for all data centres, as year / GWh
    electricity = table.loc[TOTAL_ROW].reset_index()
    electricity.columns = ["year", "electricity_gwh"]
    return electricity


def calculate_emissions(electricity):
    """Scope 2, location-based (GHG Protocol Scope 2 Guidance):
    electricity use x grid-average emission factor, year by year."""
    rte = pd.read_csv(RTE_FILE)[["year", "factor_g_per_kwh"]]
    electricitymaps = pd.read_csv(ELECTRICITYMAPS_FILE)[["year", "factor_g_per_kwh"]]
    electricitymaps = electricitymaps.rename(columns={"factor_g_per_kwh": "factor_electricitymaps"})

    results = electricity.merge(rte, on="year", how="inner")
    results = results.merge(electricitymaps, on="year", how="left")

    # GWh x g/kWh = tonnes (1 GWh = 1,000,000 kWh and 1,000,000 g = 1 t)
    results["emissions_tco2e"] = results["electricity_gwh"] * results["factor_g_per_kwh"]

    # sensitivity: same electricity, other emission factors
    results["emissions_high_tco2e"] = results["electricity_gwh"] * HIGH_FACTOR
    results["emissions_electricitymaps_tco2e"] = results["electricity_gwh"] * results["factor_electricitymaps"]
    return results


def check_results(results):
    # structural checks: stop if the data has the wrong shape
    assert results["year"].tolist() == EXPECTED_YEARS, "a year is missing or duplicated"
    assert results.notna().all().all(), "there are empty values"
    assert (results["electricity_gwh"] > 0).all(), "electricity use must be positive"
    # French grid intensity has stayed well below 100 g CO2e/kWh in recent decades (RTE)
    assert results["factor_g_per_kwh"].between(0, 100).all(), "emission factor out of range"


def flag_unusual_changes(results, threshold=0.20):
    # plausibility check: changes above 20% are not errors, but need an explanation
    for column in ["electricity_gwh", "factor_g_per_kwh", "emissions_tco2e"]:
        change = results[column].pct_change()
        for year, value in zip(results["year"], change):
            if abs(value) > threshold:
                print(f"FLAG: {column} changed {value:+.0%} in {year}, needs an explanation")


def validate_against_published_emissions(results):
    # Arcep covers fewer sites (colocation operators only) and counts scope 1 + 2
    arcep = pd.read_csv(ARCEP_FILE)[["year", "electricity_twh", "emissions_tco2e"]]
    arcep = arcep.rename(columns={"electricity_twh": "arcep_electricity_twh",
                                  "emissions_tco2e": "arcep_emissions_tco2e"})
    comparison = results[["year", "electricity_gwh", "emissions_tco2e"]].merge(arcep, on="year", how="inner")
    comparison["arcep_implied_factor_g_per_kwh"] = (
        comparison["arcep_emissions_tco2e"] / (comparison["arcep_electricity_twh"] * 1000)
    )
    return comparison


def save_outputs(results, comparison):
    OUTPUTS.mkdir(exist_ok=True)
    results.round(1).to_csv(OUTPUTS / "emissions_results.csv", index=False)
    comparison.round(1).to_csv(OUTPUTS / "arcep_comparison.csv", index=False)

    # chart: central estimate, sensitivity cases and Arcep's published figure, in thousand tonnes
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(results["year"], results["emissions_tco2e"] / 1000, marker="o", linewidth=2.5,
            label="Central estimate (SDES x RTE)")
    ax.plot(results["year"], results["emissions_electricitymaps_tco2e"] / 1000, linestyle="--",
            label="Electricity Maps factor")
    ax.plot(results["year"], results["emissions_high_tco2e"] / 1000, linestyle=":",
            label=f"High case ({HIGH_FACTOR} g CO2e/kWh)")
    ax.scatter(comparison["year"], comparison["arcep_emissions_tco2e"] / 1000, marker="s", color="black", zorder=3,
               label="Arcep published (fewer sites, scope 1 + 2)")
    ax.set_title("Emissions from electricity use of data centres in France")
    ax.set_xlabel("Year")
    ax.set_ylabel("Thousand tonnes CO2e")
    ax.set_ylim(bottom=0)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUTS / "emissions_chart.png", dpi=150)


if __name__ == "__main__":
    table = load_electricity_data()
    check_electricity_data(table)

    electricity = get_total_electricity(table)
    results = calculate_emissions(electricity)
    check_results(results)

    columns = ["year", "electricity_gwh", "factor_g_per_kwh", "emissions_tco2e"]
    print(results[columns].round(1).to_string(index=False))
    print("\nAll structural checks passed.\n")
    flag_unusual_changes(results)

    comparison = validate_against_published_emissions(results)
    print("\nComparison with Arcep:")
    print(comparison.round(1).to_string(index=False))

    save_outputs(results, comparison)
    print(f"\nResults saved in {OUTPUTS}")