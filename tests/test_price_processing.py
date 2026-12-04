import pandas as pd

from src.price_processing import (
    add_hour_column,
    create_hourly_prices,
    fill_missing_hours,
    filter_by_brand,
    filter_by_station,
    filter_by_year,
    prepare_price_changes,
)


def create_test_data():
    return pd.DataFrame(
        {
            "timestamp": [
                "2025-01-01 08:10:00",
                "2025-01-01 09:45:00",
                "2025-01-01 12:20:00",
            ],
            "diesel": [1.70, 1.68, 1.75],
            "brand": [
                "Aral",
                "Shell",
                "Aral",
            ],
            "station": [
                "Station A",
                "Station B",
                "Station A",
            ],
        }
    )


def test_prepare_price_changes():
    df = create_test_data()

    result = prepare_price_changes(df)

    assert len(result) == 3
    assert pd.api.types.is_datetime64_any_dtype(result["timestamp"])


def test_add_hour_column():
    df = create_test_data()

    result = add_hour_column(df)

    assert "hour" in result.columns


def test_create_hourly_prices():
    df = create_test_data()

    result = create_hourly_prices(df)

    assert len(result) == 3
    assert "hour" in result.columns
    assert "diesel" in result.columns


def test_fill_missing_hours():
    df = create_test_data()

    result = fill_missing_hours(df)

    assert len(result) == 5
    assert "diesel" in result.columns


def test_filter_by_station():
    df = create_test_data()

    result = filter_by_station(
        df,
        "Station A",
    )

    assert len(result) == 2
    assert all(result["station"] == "Station A")


def test_filter_by_brand():
    df = create_test_data()

    result = filter_by_brand(
        df,
        "Aral",
    )

    assert len(result) == 2
    assert all(result["brand"] == "Aral")


def test_filter_by_year():
    df = create_test_data()

    result = filter_by_year(
        df,
        2025,
    )

    assert len(result) == 3


def test_filter_by_year_no_match():
    df = create_test_data()

    result = filter_by_year(
        df,
        2030,
    )

    assert len(result) == 0
