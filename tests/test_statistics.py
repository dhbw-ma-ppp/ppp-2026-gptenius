import pandas as pd
import pytest

from src.statistics import (
    average_prices,
    brand_average,
    cheapest_hour,
    cheapest_weekday,
    hourly_average,
    price_difference,
    station_average,
    weekday_average,
    yearly_average,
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


def test_hourly_average():
    df = create_test_data()

    result = hourly_average(df)

    assert result[8] == 1.75
    assert result[9] == 1.75


def test_weekday_average():
    df = create_test_data()

    result = weekday_average(df)

    assert len(result) == 2


def test_brand_average():
    df = create_test_data()

    result = brand_average(df)

    assert len(result) == 2
    assert "Aral" in result.index
    assert "Shell" in result.index


def test_station_average():
    df = create_test_data()

    result = station_average(df)

    assert len(result) == 2
    assert "Station A" in result.index
    assert "Station B" in result.index


def test_yearly_average():
    df = create_test_data()

    result = yearly_average(df)

    assert len(result) == 1
    assert 2025 in result.index


def test_cheapest_hour():
    df = create_test_data()

    hour, price = cheapest_hour(df)

    assert hour == 8
    assert price == 1.75


def test_cheapest_weekday():
    df = create_test_data()

    day, price = cheapest_weekday(df)

    assert isinstance(day, str)
    assert isinstance(price, float)


def test_price_difference():
    df = create_test_data()

    result = price_difference(df)

    assert result == pytest.approx(0.3)


def test_average_prices():
    df = create_test_data()

    result = average_prices(df)

    assert "diesel" in result
    assert "e5" in result
    assert "e10" in result

    assert round(result["diesel"], 3) == 1.75
