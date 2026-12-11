"""Short-term price forecast for one station, built from the `hourly` table.

Two simple models, compared with a backtest on the last days:
  persistence  the price stays as it is now
  seasonal     the price follows the typical weekday/hour pattern of this station:
               last price + (typical price at target hour - typical price now)

No machine-learning library needed. If the seasonal model clearly beats persistence in the
backtest, a gradient-boosting model on (hour, weekday, last prices) is the next step.
"""

import pandas as pd

TZ = "Europe/Berlin"
MIN_TRAIN_DAYS = 14  # a weekday/hour pattern needs at least two weeks of history


def load_series(con, station: str, fuel: str) -> pd.Series:
    """Hourly prices on a regular UTC grid; hours without a price are NaN."""
    df = pd.read_sql_query(
        "SELECT ts, price FROM hourly WHERE station=? AND fuel=? ORDER BY ts",
        con,
        params=(station, fuel),
    )
    if df.empty:
        raise LookupError("no hourly data for this station and fuel - import more days first")
    index = pd.to_datetime(df["ts"], utc=True)
    return pd.Series(df["price"].to_numpy(), index=index).asfreq("h")


def slot(t: pd.Timestamp) -> tuple[int, int]:
    local = t.tz_convert(TZ)
    return local.weekday(), local.hour


def seasonal_profile(s: pd.Series) -> dict:
    """Mean price per (weekday, hour) in local time."""
    d = s.dropna()
    local = d.index.tz_convert(TZ)
    return d.groupby([local.weekday, local.hour]).mean().to_dict()


def predict(last: float, t0: pd.Timestamp, profile: dict, step: int) -> tuple[float, float | None]:
    """(persistence, seasonal) prediction `step` hours after t0."""
    target = t0 + pd.Timedelta(hours=step)
    now_typ, then_typ = profile.get(slot(t0)), profile.get(slot(target))
    seasonal = None if now_typ is None or then_typ is None else last + then_typ - now_typ
    return last, seasonal


def backtest(s: pd.Series, horizon: int, test_days: int = 7) -> dict | None:
    """Mean absolute error of both models on the last days, profile learned before that."""
    known = s.dropna()
    cut = known.index[-1] - pd.Timedelta(days=test_days)
    train = s[:cut].dropna()
    if train.empty or (train.index[-1] - train.index[0]).days < MIN_TRAIN_DAYS:
        return None
    profile = seasonal_profile(train)
    err_p, err_s = [], []
    for origin in known[cut:].index:
        last = float(known[origin])
        for step in range(1, horizon + 1):
            actual = s.get(origin + pd.Timedelta(hours=step))
            if actual is None or pd.isna(actual):
                continue
            p, q = predict(last, origin, profile, step)
            err_p.append(abs(actual - p))
            if q is not None:
                err_s.append(abs(actual - q))
    if not err_p or not err_s:
        return None
    return {
        "horizon_hours": horizon,
        "test_days": test_days,
        "mae_persistence": round(sum(err_p) / len(err_p), 4),
        "mae_seasonal": round(sum(err_s) / len(err_s), 4),
        "samples": len(err_s),
    }


def forecast(con, station: str, fuel: str, horizon: int = 6) -> dict:
    s = load_series(con, station, fuel)
    known = s.dropna()
    t0, last = known.index[-1], float(known.iloc[-1])
    profile = seasonal_profile(s)
    rows = []
    for step in range(1, horizon + 1):
        p, q = predict(last, t0, profile, step)
        target = (t0 + pd.Timedelta(hours=step)).tz_convert(TZ)
        rows.append(
            {
                "hour": target.strftime("%Y-%m-%d %H:00"),
                "persistence": round(p, 3),
                "seasonal": None if q is None else round(q, 3),
            }
        )
    return {
        "station": station,
        "fuel": fuel,
        "based_on": t0.tz_convert(TZ).strftime("%Y-%m-%d %H:00"),
        "last_price": round(last, 3),
        "forecast": rows,
        "backtest": backtest(s, horizon),
    }
