# Case study - Estimation of data centre emissions in France, 2018-2024
# Scope 2, location-based: electricity use from the French statistics office for energy (SDES)
# x grid emission factor from the French grid operator (RTE)
# Validation: Arcep's published emissions. Arcep only covers colocation data centres,run by companies that rent server space to others (about 160 sites), and counts scope 1 + 2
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

    # grid factor is not projected: two what-if levels taken from RTE's own 2018-2024 series
    # 2022 is not used on its own: an exceptional year (nuclear outages), already inside the average
    factor_cases = {
        "factor of 2024": results.loc[results["year"] == 2024, "factor_g_per_kwh"].item(),
        "average factor 2018-2024": results["factor_g_per_kwh"].mean(),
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


# chart style: light grid, no top/right frame, titles say the main message
BLUE, ORANGE, GREEN, GREY, INK, INK2 = "#257de0", "#f47230", "#00a37a", "#8a8a8a", "#191919", "#666666"
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#bbbbbb",
    "axes.grid": True, "grid.color": "#eeeeee", "axes.axisbelow": True,
    "axes.titleweight": "bold", "axes.titlelocation": "left",
    "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK2,
})


def chart_electricity(results):
    # 1. electricity use grows steadily; the grid factor of each year is written on top
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.set_facecolor("#f6f6f6")
    plt.rcParams["hatch.linewidth"] = 0.6
    ax.bar(results["year"], results["electricity_gwh"], width=0.6,
           color="#dcebf0", edgecolor="#0e4d64", linewidth=0.75, hatch="....", hatchcolor="#7fa9b8")
    for year, gwh, factor in zip(results["year"], results["electricity_gwh"], results["factor_g_per_kwh"]):
        ax.text(year, gwh / 2, f"{gwh:,.0f}\nGWh", ha="center", va="center", fontsize=9, color="#0e4d64", fontweight="bold")
        ax.text(year, gwh + 80, f"{factor:g} g", ha="center", fontsize=9.5, color=INK, fontweight="bold")
        ax.text(year, gwh + 330, "Factor", ha="center", fontsize=7.5, color=INK, fontweight="bold")
    growth = results["electricity_gwh"].iloc[-1] / results["electricity_gwh"].iloc[0] - 1
    first, last = results["year"].iloc[0], results["year"].iloc[-1]
    # title says what the chart is, subtitle says the main message
    ax.set_title(f"France data centres: electricity use, {first}-{last}", pad=24)
    ax.text(0, 1.03, f"Electricity use grew {growth:.0%}",
            transform=ax.transAxes, fontsize=10, color=INK2)
    ax.set_ylabel("GWh (gigawatt-hours)")
    ax.set_xlabel("Year")
    ax.set_ylim(0, results["electricity_gwh"].max() * 1.2)
    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", color="white", linewidth=1.2)
    fig.text(0.1, -0.06, "Inside each bar: electricity use (SDES). On top: grid emission factor "
             "of that year, g CO2e/kWh (RTE).", fontsize=8.5, color=INK2)
    fig.savefig(OUTPUTS / "chart_1_electricity.png", dpi=150, bbox_inches="tight")


def chart_emissions(results):
    # 2. case study estimate, year by year
    years, central = results["year"], results["emissions_tco2e"] / 1000
    first, last = years.iloc[0], years.iloc[-1]
    fig, ax = plt.subplots(figsize=(8, 4.9))
    ax.set_facecolor("#f6f6f6")
    # dotted line from each point down to its year
    ax.vlines(years, 0, central, colors=ORANGE, linestyles=":", linewidth=1.2)
    ax.plot(years, central, color=ORANGE, linewidth=2.5, marker="o", markersize=7)
    for year, value in zip(years, central):
        ax.text(year, value + 7, f"{value:.0f}", ha="center", fontsize=9.5, fontweight="bold", color=INK)
    peak = results.loc[results["emissions_tco2e"].idxmax()]
    ax.annotate(f"{int(peak['year'])}: nuclear plants\noffline for repairs", (peak["year"], peak["emissions_tco2e"] / 1000),
                (peak["year"] - 2.2, peak["emissions_tco2e"] / 1000 * 0.85), fontsize=9, color=INK2,
                arrowprops=dict(arrowstyle="-", color=GREY))
    ax.set_xlim(first - 0.5, last + 0.5)
    ax.set_ylim(0, central.max() * 1.2)
    ax.set_xticks(years)
    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", color="white", linewidth=1.2)
    ax.set_xlabel("Year")
    ax.set_ylabel("Thousand tonnes CO2e")
    # title says what the chart is, subtitle says the main message
    ax.set_title(f"France data centres: emissions from electricity use, {first}-{last}", pad=24)
    ax.text(0, 1.03, f"",
            transform=ax.transAxes, fontsize=10, color=INK2)
    fig.text(0.07, -0.04, "Emissions = electricity use (SDES) x grid emission factor (RTE). Scope 2, location-based.",
             fontsize=8.5, color=INK2)
    fig.savefig(OUTPUTS / "chart_2_emissions.png", dpi=150, bbox_inches="tight")


def chart_arcep(comparison, results):
    # 3. validation, latest year: Arcep counts fewer sites but uses a higher factor
    row = comparison.iloc[-1]
    year = int(row["year"])
    our_factor = results.loc[results["year"] == year, "factor_g_per_kwh"].item()
    panels = [
        ("Electricity", "(TWh)", [row["electricity_gwh"] / 1000, row["arcep_electricity_twh"]],
         "All sites >1 GWh vs\ncolocation only (~160 sites)"),
        ("Grid factor", "(g CO2e/kWh)", [our_factor, row["arcep_implied_factor_g_per_kwh"]],
         "RTE vs factor implied by\nArcep (emissions / electricity)"),
        ("Emissions", "(kt CO2e)", [row["emissions_tco2e"] / 1000, row["arcep_emissions_tco2e"] / 1000],
         "Arcep also counts scope 1\n(generators, refrigerants)"),
    ]
    # one colour per measure for this estimate; Arcep always beige
    colors, other = ["#0e4d64", "#c8961e", "#f47230"], "#ddd5c4"
    fig, axes = plt.subplots(1, 3, figsize=(10, 4.4), gridspec_kw={"wspace": 0.3})
    for ax, color, (title, unit, values, note) in zip(axes, colors, panels):
        ax.bar(["Estimation\nSDES x RTE", "Arcep"], values, color=[color, other], width=0.6)
        for i, value in enumerate(values):
            ax.text(i, value + max(values) * 0.03, f"{value:.1f}" if value < 100 else f"{value:.0f}",
                    ha="center", fontsize=10.5, fontweight="bold" if i == 0 else "normal")
        ax.set_title(f"{title} {unit}", fontsize=11, loc="center")
        ax.set_ylim(0, max(values) * 1.2)
        ax.grid(axis="x", visible=False)
        ax.grid(axis="y", linestyle=":", color="#999999")
        ax.spines[["left"]].set_visible(False)
        ax.tick_params(length=0)
        ax.tick_params(axis="y", labelsize=9, labelcolor=INK2)
        ax.tick_params(axis="x", labelsize=10, labelcolor=INK)
        ax.text(0.5, -0.17, note, transform=ax.transAxes, fontsize=8.5, color=INK2, ha="center", va="top")
    fig.suptitle(f"France data centres: case study estimate vs Arcep, {year}",
                 x=0.07, y=1.03, ha="left", fontsize=12.5, fontweight="bold")
    # main message at the bottom, above the sources
    fig.text(0.07, -0.17, "Arcep counts fewer sites but uses a factor three times higher, so its emissions are higher",
             fontsize=10, color=INK)
    fig.text(0.07, -0.25, "Sources: SDES (Service des données et études statistiques, French ministry for ecological transition), "
             "RTE (Réseau de transport d'électricité, French grid operator),\nArcep (Autorité de régulation des "
             "communications électroniques, des postes et de la distribution de la presse, French telecoms regulator)",
             fontsize=8, color=INK2, va="top")
    fig.savefig(OUTPUTS / "chart_3_arcep_check.png", dpi=150, bbox_inches="tight")


def chart_projection(results, projection):
    # 4. 2018-2024 estimate, then RTE demand scenarios x two fixed grid factors
    years = results["year"]
    last = years.iloc[-1]
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ax.set_facecolor("#f6f6f6")
    ax.axvspan(last, 2030, color="#e9e9e9", zorder=0)
    # orange stays for the case study estimate, as in charts 2 and 3
    colors = {"average factor 2018-2024": "#6a4ce2", "factor of 2024": GREEN}
    for case, color in colors.items():
        rows = projection[projection["factor_case"] == case]
        factor = rows["factor_g_per_kwh"].iloc[0]
        # past: known electricity x this fixed factor
        ax.plot(years, results["electricity_gwh"] * factor / 1000, color=color, linewidth=1.8,
                label=f"{case.capitalize()} ({factor:.1f} g/kWh)")
        # future: straight line from the last year to each RTE 2030 value
        start = results["electricity_gwh"].iloc[-1] * factor / 1000
        low = rows.loc[rows["demand_scenario"] == "low"].iloc[0]
        high = rows.loc[rows["demand_scenario"] == "high"].iloc[0]
        ax.fill_between([last, 2030], [start, low["emissions_tco2e"] / 1000], [start, high["emissions_tco2e"] / 1000],
                        color=color, alpha=0.1, linewidth=0)
        ax.plot([last, 2030], [start, low["emissions_tco2e"] / 1000], color=color, linewidth=2, linestyle=":")
        ax.plot([last, 2030], [start, high["emissions_tco2e"] / 1000], color=color, linewidth=1.8)
        # 2030 values in the extra space to the right of the lines
        for row in (high, low):
            ax.text(2030.12, row["emissions_tco2e"] / 1000,
                    f"{row['electricity_twh']:g} TWh: {row['emissions_tco2e'] / 1000:.0f} kt",
                    ha="left", va="center", fontsize=8.8, color=color, fontweight="bold")
    # slightly transparent so the scenario lines underneath stay visible
    ax.plot(years, results["emissions_tco2e"] / 1000, color=ORANGE, alpha=0.65, linewidth=2.6, marker="o", markersize=6,
            zorder=4, label="Case study estimate (real RTE factor each year)")
    ax.axvline(last, color=INK, linestyle=":", linewidth=1.2)
    top = projection["emissions_tco2e"].max() / 1000 * 1.1
    ax.text(last + 0.15, top * 0.97, "Projection\n(RTE demand scenarios)", fontsize=9, fontweight="bold", va="top")
    ax.set_xlim(years.iloc[0], 2031.7)  # extra room on the right for the 2030 values, no ticks after 2030
    ax.set_ylim(0, top)
    ax.set_xticks(range(years.iloc[0], 2031, 2))
    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", color="white", linewidth=1.2)
    ax.set_xlabel("Year")
    ax.set_ylabel("Thousand tonnes CO2e")
    ax.set_title("France data centres: emissions projection to 2030", pad=12)
    # legend under the years, above the note
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False, fontsize=8.8)
    fig.text(0.08, -0.12, "Coloured lines: SDES electricity x a fixed grid factor (RTE). "
             "Straight-line path from 2024 to RTE's 2030 demand scenarios: solid line 15 TWh, dotted line 10 TWh.", fontsize=8.3, color=INK2)
    fig.savefig(OUTPUTS / "chart_4_projection_2030.png", dpi=150, bbox_inches="tight")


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
    chart_electricity(results)
    chart_emissions(results)
    chart_arcep(comparison, results)
    chart_projection(results, projection)
    print(f"\nResults saved in {OUTPUTS}")