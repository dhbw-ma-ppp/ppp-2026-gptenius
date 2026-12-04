import pandas as pd

from src.data_loader import (
    load_csv,
    validate_price_data,
    validate_station_data,
)


def test_load_csv(tmp_path):
    file = tmp_path / "test.csv"

    pd.DataFrame(
        {
            "value": [1, 2, 3],
        }
    ).to_csv(
        file,
        index=False,
    )

    result = load_csv(file)

    assert len(result) == 3


def test_validate_price_data():
    df = pd.DataFrame(
        {
            "timestamp": ["2025-01-01"],
            "diesel": [1.70],
        }
    )

    assert validate_price_data(df)


def test_validate_station_data():
    df = pd.DataFrame(
        {
            "station": ["Station A"],
            "brand": ["Aral"],
        }
    )

    assert validate_station_data(df)


def test_validate_price_data_missing_column():
    df = pd.DataFrame(
        {
            "diesel": [1.70],
        }
    )

    assert not validate_price_data(df)


def test_validate_station_data_missing_column():
    df = pd.DataFrame(
        {
            "station": ["A"],
        }
    )

    assert not validate_station_data(df)
