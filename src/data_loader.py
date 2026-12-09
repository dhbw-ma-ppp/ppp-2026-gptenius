"""
Laden von Tankstellen- und Preisdaten.
"""

from pathlib import Path

import pandas as pd


def load_csv(
    filepath: str | Path,
) -> pd.DataFrame:
    """
    Lädt eine CSV-Datei.
    """

    return pd.read_csv(filepath)


def load_price_data(
    filepath: str | Path,
) -> pd.DataFrame:
    """
    Lädt Preisänderungen.
    """

    data = pd.read_csv(filepath)

    if "timestamp" in data.columns:
        data["timestamp"] = pd.to_datetime(data["timestamp"])

    return data


def load_station_data(
    filepath: str | Path,
) -> pd.DataFrame:
    """
    Lädt Tankstelleninformationen.
    """

    return pd.read_csv(filepath)


def validate_price_data(
    df: pd.DataFrame,
) -> bool:
    """
    Prüft notwendige Spalten.
    """

    required_columns = {
        "timestamp",
        "diesel",
    }

    return required_columns.issubset(df.columns)


def validate_station_data(
    df: pd.DataFrame,
) -> bool:
    """
    Prüft notwendige Spalten.
    """

    required_columns = {
        "station",
        "brand",
    }

    return required_columns.issubset(df.columns)


def load_and_validate_prices(
    filepath: str | Path,
) -> pd.DataFrame:
    """
    Lädt und validiert Preisdaten.
    """

    data = load_price_data(filepath)

    if not validate_price_data(data):
        raise ValueError("Missing required columns in price data.")

    return data


def load_and_validate_stations(
    filepath: str | Path,
) -> pd.DataFrame:
    """
    Lädt und validiert Stationsdaten.
    """

    data = load_station_data(filepath)

    if not validate_station_data(data):
        raise ValueError("Missing required columns in station data.")

    return data
