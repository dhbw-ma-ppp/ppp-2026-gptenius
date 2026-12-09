from pathlib import Path

import pandas as pd

from src.charts import (
    brand_comparison_chart,
    hourly_price_chart,
    station_comparison_chart_all,
    station_comparison_chart_cheapest_10,
    weekday_price_chart,
    yearly_price_chart,
)


def create_test_data():
    return pd.DataFrame(
        {
            "timestamp": [
                "2025-01-01 08:00:00",
                "2025-01-01 09:00:00",
                "2025-01-02 08:00:00",
                "2025-01-02 09:00:00",
            ],
            "diesel": [1.70, 1.60, 1.80, 1.90],
            "e5": [1.80, 1.70, 1.90, 2.00],
            "e10": [1.75, 1.65, 1.85, 1.95],
            "brand": [
                "Aral",
                "Aral",
                "Shell",
                "Shell",
            ],
            "station": [
                "Station A",
                "Station A",
                "Station B",
                "Station B",
            ],
        }
    )


def test_hourly_price_chart():
    df = create_test_data()

    filename = hourly_price_chart(df)

    file = Path(filename)

    assert file.exists()
    assert file.stat().st_size > 0


def test_station_comparison_chart_all():
    df = create_test_data()

    filename = station_comparison_chart_all(df)

    file = Path(filename)

    assert file.exists()
    assert file.stat().st_size > 0


def test_station_comparison_chart_cheapest_10():
    df = create_test_data()

    filename = station_comparison_chart_cheapest_10(df)

    file = Path(filename)

    assert file.exists()
    assert file.stat().st_size > 0


def test_weekday_price_chart():
    df = create_test_data()

    filename = weekday_price_chart(df)

    file = Path(filename)

    assert file.exists()
    assert file.stat().st_size > 0


def test_brand_comparison_chart():
    df = create_test_data()

    filename = brand_comparison_chart(df)

    file = Path(filename)

    assert file.exists()
    assert file.stat().st_size > 0


def test_yearly_price_chart():
    df = create_test_data()

    filename = yearly_price_chart(df)

    file = Path(filename)

    assert file.exists()
    assert file.stat().st_size > 0
