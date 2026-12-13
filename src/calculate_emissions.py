# Case study - Estimation of data centre emissions in France, 2018-2024
# Scope 2, location-based: electricity use from the French statistics office for energy (SDES)
# x grid emission factor from the French grid operator (RTE)
# Validation: Arcep's published emissions. Arcep only covers colocation data centres,
# run by companies that rent server space to others (about 160 sites), and counts scope 1 + 2
# Run from the repository folder: py src/calculate_emissions.py

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

# paths relative to the repository, so the script runs on any computer
REPO = Path(__file__).resolve().parent.parent
CALCULATION = REPO / "data" / "source" / "calculation"
VALIDATION = REPO / "data" / "source" / "validation"
OUTPUTS = REPO / "outputs"

# electricity use of data centres from SDES
ELECTRICITY_FILE = CALCULATION / "statistiques_sdes_consommation_electricite_data_centers_2024_v2.xlsx"
# grid emission factor from RTE
GRID_FACTOR_FILE = CALCULATION / "rte_emission_factor.csv"
# electricity demand scenarios for 2030 from RTE data
PROJECTION_FILE = REPO / "data" / "source" / "projection" / "rte_datacentre_demand_2030.csv"
# published data centre emissions, to validate (Arcep)
PUBLISHED_EMISSIONS_FILE = VALIDATION / "arcep_data_centres.csv"

# data years available
EXPECTED_YEARS = list(range(2018, 2025))
TOTAL_ROW = "Ensemble des centres de données"

# Sensitivity case: what if the grid factor were higher?
# default value from Arcep 2024 (162,000 t / 2.7 TWh = 60 g CO2e/kWh)
SENSITIVITY_FACTOR = 60

# SDES table starts at row 26 of sheet "Figure 1": 5 size groups + total, in GWh
def load_electricity_data():
    table = pd.read_excel(ELECTRICITY_FILE, sheet_name="Figure 1", header=25, nrows=6, index_col=0)
    table = table.dropna(axis=1, how="all")
    table.columns = table.columns.astype(int)
    return table

# the 5 size groups must add up to the total every year
def check_electricity_data(table):
    size_groups = table.drop(index=TOTAL_ROW)
    difference = (size_groups.sum() - table.loc[TOTAL_ROW]).abs()
    assert (difference < 0.01).all(), f"size groups do not add up to the total:\n{difference}"

# keep only the total for all data centres, as year / GWh
def get_total_electricity(table):
    electricity = table.loc[TOTAL_ROW].reset_index()
    electricity.columns = ["year", "electricity_gwh"]
    return electricity

def calculate_emissions(electricity):
    """Scope 2, location-based (GHG Protocol Scope 2 Guidance):
    electricity use x grid-average emission factor, year by year."""
    rte = pd.read_csv(GRID_FACTOR_FILE)[["year", "factor_g_per_kwh"]]
    results = electricity.merge(rte, on="year", how="inner")

    # GWh x g/kWh = tonnes (1 GWh = 1,000,000 kWh and 1,000,000 g = 1 t)
    results["emissions_tco2e"] = results["electricity_gwh"] * results["factor_g_per_kwh"]

    # sensitivity: same electricity, higher emission factor
    results["emissions_sensitivity_tco2e"] = results["electricity_gwh"] * SENSITIVITY_FACTOR
    return results


def check_results(results):
    assert results["year"].tolist() == EXPECTED_YEARS, "a year is missing or duplicated"
    assert results.notna().all().all(), "there are empty values"
    assert (results["electricity_gwh"] > 0).all(), "electricity use must be positive"
    # French grid intensity has stayed well below 100 g CO2e/kWh in recent decades from RTE
    assert results["factor_g_per_kwh"].between(0, 100).all(), "emission factor out of range"

# plausibility check: electricity grew about 5% a year (max 7%), so the threshold is 3 x 7% = 21%
# changes above it are not errors, but need an explanation
def flag_unusual_changes(results, threshold=0.21):
    for column in ["electricity_gwh", "factor_g_per_kwh", "emissions_tco2e"]:
        change = results[column].pct_change()
        for year, value in zip(results["year"], change):
            if abs(value) > threshold:
                print(f"FLAG: {column} changed {value:+.0%} in {year}, needs an explanation")

# Arcep covers fewer sites and counts scope 1 + 2
def validate_against_published_emissions(results):
    arcep = pd.read_csv(PUBLISHED_EMISSIONS_FILE)[["year", "electricity_twh", "emissions_tco2e"]]
    arcep = arcep.rename(columns={"electricity_twh": "arcep_electricity_twh",
                                  "emissions_tco2e": "arcep_emissions_tco2e"})
    comparison = results[["year", "electricity_gwh", "emissions_tco2e"]].merge(arcep, on="year", how="inner")
    comparison["arcep_implied_factor_g_per_kwh"] = (
        comparison["arcep_emissions_tco2e"] / (comparison["arcep_electricity_twh"] * 1000)
    )
    return comparison

# electricity: RTE scenarios for 2030 (assumption scenarios 10 or 15 TWh)
def project_2030(results):
    demand = pd.read_csv(PROJECTION_FILE)[["scenario", "electricity_twh"]]

    # grid factor is not projected: three what-if levels taken from RTE's own 2018-2024 series
    factor_cases = {
        "grid as clean as 2024": results.loc[results["year"] == 2024, "factor_g_per_kwh"].item(),
        "average grid 2018-2024": results["factor_g_per_kwh"].mean(),
        "stress year like 2022": results["factor_g_per_kwh"].max(),
    }
    rows = []
    for _, row in demand.iterrows():
        for factor_case, factor in factor_cases.items():
            rows.append({
                "demand_scenario": row["scenario"],
                "electricity_twh": row["electricity_twh"],
                "factor_case": factor_case,
                "factor_g_per_kwh": factor,
                # TWh x 1000 = GWh, then GWh x g/kWh = tonnes
                "emissions_tco2e": row["electricity_twh"] * 1000 * factor,
            })
    return pd.DataFrame(rows)


def save_outputs(results, comparison, projection):
    OUTPUTS.mkdir(exist_ok=True)
    results.round(1).to_csv(OUTPUTS / "emissions_results.csv", index=False)
    comparison.round(1).to_csv(OUTPUTS / "arcep_comparison.csv", index=False)
    projection.round(1).to_csv(OUTPUTS / "projection_2030.csv", index=False)

    # chart: central estimate, sensitivity case and Arcep's published figure, in thousand tonnes
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(results["year"], results["emissions_tco2e"] / 1000, marker="o", linewidth=2.5,
            label="Central estimate (SDES x RTE)")
    ax.plot(results["year"], results["emissions_sensitivity_tco2e"] / 1000, linestyle=":",
            label=f"Sensitivity case ({SENSITIVITY_FACTOR} g CO2e/kWh)")
    ax.scatter(comparison["year"], comparison["arcep_emissions_tco2e"] / 1000, marker="s", color="black", zorder=3,
               label="Arcep published (fewer sites, scope 1 + 2)")
    ax.set_title("Emissions from electricity use of data centres in France")
    ax.set_xlabel("Year")
    ax.set_ylabel("Thousand tonnes CO2e")
    ax.set_ylim(bottom=0)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(OUTPUTS / "emissions_chart.png", dpi=150)

    # second chart: 2030 projection, one bar per demand scenario and grid factor case
    fig, ax = plt.subplots(figsize=(8, 5))
    cases = list(projection["factor_case"].unique())
    width = 0.35
    for i, scenario in enumerate(["low", "high"]):
        rows = projection[projection["demand_scenario"] == scenario]
        x = [cases.index(c) + (i - 0.5) * width for c in rows["factor_case"]]
        twh = rows["electricity_twh"].iloc[0]
        ax.bar(x, rows["emissions_tco2e"] / 1000, width, label=f"{scenario} demand ({twh:g} TWh)")
    latest = results.iloc[-1]
    ax.axhline(latest["emissions_tco2e"] / 1000, color="black", linestyle="--",
               label=f"{int(latest['year'])} central estimate")
    ax.set_xticks(range(len(cases)), cases)
    ax.set_title("Data centre emissions in France in 2030 (RTE demand scenarios)")
    ax.set_ylabel("Thousand tonnes CO2e")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUTPUTS / "projection_2030_chart.png", dpi=150)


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

    projection = project_2030(results)
    print("\nProjection 2030:")
    print(projection.round(1).to_string(index=False))

    save_outputs(results, comparison, projection)
    print(f"\nResults saved in {OUTPUTS}")