"""Diagramme für die Tankstellenpreis-Analyse."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.statistics import (
    brand_average,
    hourly_average,
    station_average,
    weekday_average,
    yearly_average,
)

OUTPUT_DIR = Path("static/charts")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def hourly_price_chart(
    df: pd.DataFrame,
    fuel_type: str = "diesel",
) -> str:
    """Durchschnittspreis pro Stunde"""

    hourly = hourly_average(df, fuel_type)

    plt.figure(figsize=(10, 5))
    plt.plot(
        hourly.index,
        hourly.values,
        marker="o",
        linewidth=2,
    )

    plt.title(f"Average {fuel_type.upper()} Price per Hour")
    plt.xlabel("Hour")
    plt.ylabel("Price (€)")
    plt.xticks(range(24))
    plt.grid(True)

    filename = OUTPUT_DIR / "hourly_prices.png"

    plt.savefig(filename, bbox_inches="tight")
    plt.close()

    return str(filename)


def station_comparison_chart_all(
    df: pd.DataFrame,
    fuel_type: str = "diesel",
) -> str:
    """Durchscnittspreis pro Tankstelle"""

    stations = station_average(df, fuel_type)

    plt.figure(figsize=(12, 8))

    plt.barh(
        stations.index,
        stations.values,
    )

    plt.title(f"Average {fuel_type.upper()} Price by Station")
    plt.xlabel("Price (€)")
    plt.ylabel("Station")

    filename = OUTPUT_DIR / "stations_all.png"

    plt.savefig(filename, bbox_inches="tight")
    plt.close()

    return str(filename)


def station_comparison_chart_cheapest_10(
    df: pd.DataFrame,
    fuel_type: str = "diesel",
) -> str:
    """Zeigt die 10 günstigsten Tankstellen."""

    stations = station_average(df, fuel_type).head(10)

    plt.figure(figsize=(12, 6))

    plt.barh(
        stations.index,
        stations.values,
    )

    plt.title(f"10 Cheapest Stations ({fuel_type.upper()})")

    plt.xlabel("Price (€)")
    plt.ylabel("Station")

    filename = OUTPUT_DIR / "stations_cheapest_10.png"

    plt.savefig(filename, bbox_inches="tight")
    plt.close()

    return str(filename)


def weekday_price_chart(
    df: pd.DataFrame,
    fuel_type: str = "diesel",
) -> str:
    """Durchschnittspreis pro Wochentag"""

    weekday_names = {
        0: "Mon",
        1: "Tue",
        2: "Wed",
        3: "Thu",
        4: "Fri",
        5: "Sat",
        6: "Sun",
    }

    weekday = weekday_average(df, fuel_type)

    labels = [weekday_names[index] for index in weekday.index]

    plt.figure(figsize=(10, 5))
    plt.bar(
        labels,
        weekday.values,
    )

    plt.title(f"Average {fuel_type.upper()} Price by Weekday")
    plt.xlabel("Weekday")
    plt.ylabel("Price (€)")

    filename = OUTPUT_DIR / "weekday_prices.png"

    plt.savefig(filename, bbox_inches="tight")
    plt.close()

    return str(filename)


def brand_comparison_chart(
    df: pd.DataFrame,
    fuel_type: str = "diesel",
) -> str:
    """Durchschnittspreis pro Marke"""

    brands = brand_average(df, fuel_type)

    plt.figure(figsize=(12, 6))
    plt.barh(
        brands.index,
        brands.values,
    )

    plt.title(f"Average {fuel_type.upper()} Price by Brand")
    plt.xlabel("Price (€)")
    plt.ylabel("Brand")

    filename = OUTPUT_DIR / "brands.png"

    plt.savefig(filename, bbox_inches="tight")
    plt.close()

    return str(filename)


def yearly_price_chart(
    df: pd.DataFrame,
    fuel_type: str = "diesel",
) -> str:
    """Preisentwicklung über die Jahre"""

    yearly = yearly_average(df, fuel_type)

    plt.figure(figsize=(10, 5))

    plt.plot(
        yearly.index,
        yearly.values,
        marker="o",
        linewidth=2,
    )

    plt.title(f"{fuel_type.upper()} Price Development")
    plt.xlabel("Year")
    plt.ylabel("Price (€)")
    plt.grid(True)

    filename = OUTPUT_DIR / "yearly_prices.png"

    plt.savefig(filename, bbox_inches="tight")
    plt.close()

    return str(filename)
