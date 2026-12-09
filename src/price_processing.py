"""
Verarbeitung von Tankstellen-Preisänderungen.
"""

import pandas as pd


def prepare_price_changes(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Bereitet Rohdaten vor.

    - timestamp in Datetime umwandeln
    - nach Zeit sortieren
    """

    data = df.copy()

    data["timestamp"] = pd.to_datetime(data["timestamp"])

    return data.sort_values("timestamp")


def add_hour_column(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Fügt eine Stunden-Spalte hinzu.
    """

    data = df.copy()

    data["timestamp"] = pd.to_datetime(data["timestamp"])
    data["hour"] = data["timestamp"].dt.floor("h")

    return data


def create_hourly_prices(
    df: pd.DataFrame,
    fuel_type: str = "diesel",
) -> pd.DataFrame:
    """
    Wandelt Preisänderungen in Stundenpreise um.

    Die letzte bekannte Preisänderung einer Stunde
    wird als Stundenpreis verwendet.
    """

    data = prepare_price_changes(df)

    data["hour"] = data["timestamp"].dt.floor("h")

    hourly = data.groupby("hour")[fuel_type].last().reset_index()

    return hourly


def fill_missing_hours(
    df: pd.DataFrame,
    fuel_type: str = "diesel",
) -> pd.DataFrame:
    """
    Füllt fehlende Stunden mit dem zuletzt
    bekannten Preis auf.
    """

    hourly = create_hourly_prices(df, fuel_type)

    hourly = hourly.set_index("hour")

    full_range = pd.date_range(
        start=hourly.index.min(),
        end=hourly.index.max(),
        freq="h",
    )

    hourly = hourly.reindex(full_range)

    hourly[fuel_type] = hourly[fuel_type].ffill()

    hourly.index.name = "hour"

    return hourly.reset_index()


def filter_by_station(
    df: pd.DataFrame,
    station: str,
) -> pd.DataFrame:
    """
    Filtert Datensätze einer Tankstelle.
    """

    return df[df["station"] == station]


def filter_by_brand(
    df: pd.DataFrame,
    brand: str,
) -> pd.DataFrame:
    """
    Filtert Datensätze einer Marke.
    """

    return df[df["brand"] == brand]


def filter_by_year(
    df: pd.DataFrame,
    year: int,
) -> pd.DataFrame:
    """
    Filtert Datensätze eines Jahres.
    """

    data = df.copy()

    data["timestamp"] = pd.to_datetime(data["timestamp"])

    return data[data["timestamp"].dt.year == year]
