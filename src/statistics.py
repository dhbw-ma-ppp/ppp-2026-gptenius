"""
Statistische Auswertungen für Tankstellenpreise.
"""

import pandas as pd


def hourly_average(df: pd.DataFrame,fuel_type: str = "diesel",) -> pd.Series:
    """
    Durchschnittspreis pro Stunde.
    """

    data = df.copy()

    data["timestamp"] = pd.to_datetime(data["timestamp"])
    data["hour"] = data["timestamp"].dt.hour

    return (
        data.groupby("hour")[fuel_type]
        .mean()
        .sort_index()
    )


def weekday_average(df: pd.DataFrame,fuel_type: str = "diesel",) -> pd.Series:
    """
    Durchschnittspreis pro Wochentag.
    """

    data = df.copy()

    data["timestamp"] = pd.to_datetime(data["timestamp"])
    data["weekday"] = data["timestamp"].dt.day_of_week

    return (
        data.groupby("weekday")[fuel_type]
        .mean()
        .sort_index()
    )


def brand_average(df:pd.DataFrame, fuel_type: str = "diesel",) -> pd.Series:
    """
    Durchschnittspreis pro Marke.
    """

    return (
        df.groupby("brand")[fuel_type]
        .mean()
        .sort_values()
    )


def station_average(df: pd.DataFrame,fuel_type: str = "diesel",) -> pd.Series:
    """
    Durchschnittspreis pro Tankstelle.
    """

    return (
        df.groupby("station")[fuel_type]
        .mean()
        .sort_values()
    )


def yearly_average(df: pd.DataFrame,fuel_type: str = "diesel",) -> pd.Series:
    """
    Durchschnittspreis pro Jahr.
    """

    data = df.copy()

    data["timestamp"] = pd.to_datetime(data["timestamp"])
    data["year"] = data["timestamp"].dt.year

    return (
        data.groupby("year")[fuel_type]
        .mean()
        .sort_index()
    )


def cheapest_hour(df: pd.DataFrame,fuel_type: str = "diesel",) -> tuple[int, float]:
    """
    Günstigste Stunde des Tages.
    """

    hourly = hourly_average(df, fuel_type)

    return (
        int(hourly.idxmin()),
        float(hourly.min()),
    )


def cheapest_weekday(df: pd.DataFrame,fuel_type: str = "diesel",) -> tuple[str, float]:
    """
    Günstigster Wochentag.
    """

    weekday_names = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]

    weekday_data = weekday_average(df, fuel_type)

    cheapest = int(weekday_data.idxmin())

    return (
        weekday_names[cheapest],
        float(weekday_data.min()),
    )


def price_difference(df: pd.DataFrame,fuel_type: str = "diesel",) -> float:
    """
    Unterschied zwischen günstigstem und teuerstem Preis.
    """

    return float(
        df[fuel_type].max() -
        df[fuel_type].min()
    )


def average_prices(df: pd.DataFrame,) -> dict[str, float]:
    """
    Durchschnittspreis aller Kraftstoffarten.
    """

    result = {}

    for fuel in ["diesel", "e5", "e10"]:
        if fuel in df.columns:
            result[fuel] = round(
                float(df[fuel].mean()),
                3,
            )
    return result