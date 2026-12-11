"""Statistics API on the aggregates built by ingest.py.

Every endpoint can be limited to one station, a postcode prefix (plz) or a circle
(lat, lng, radius in km); without any of these it uses all imported stations.
"""

import os
import sqlite3
from math import cos, hypot, radians
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

import model

DB = os.environ.get("FUEL_DB", "fuel.db")
Fuel = Literal["diesel", "e5", "e10"]
Since = Annotated[str, Query(pattern=r"^(\d{4}-\d{2})?$", description="first month, YYYY-MM")]

router = APIRouter(prefix="/stats", tags=["statistics"])


def connect() -> sqlite3.Connection:
    path = Path(DB)
    if not path.exists():
        raise HTTPException(503, f"Database {DB} not found - run ingest.py first")
    con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def query(sql: str, params: tuple | list = ()) -> list[dict]:
    con = connect()
    try:
        return [dict(r) for r in con.execute(sql, params)]
    except sqlite3.OperationalError as e:
        raise HTTPException(503, f"Database not ready ({e}) - run ingest.py first")
    finally:
        con.close()


def dist_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    return hypot((lat2 - lat1) * 111.2, (lng2 - lng1) * 111.2 * cos(radians(lat1)))


def nearby(lat: float, lng: float, radius: float) -> list[str]:
    rows = query("SELECT id, lat, lng FROM stations")
    return [r["id"] for r in rows if dist_km(lat, lng, r["lat"], r["lng"]) <= radius]


class Area:
    """Optional filters shared by all endpoints."""

    def __init__(
        self,
        station: str | None = None,
        plz: Annotated[str, Query(pattern=r"^\d{0,5}$")] = "",
        lat: float | None = None,
        lng: float | None = None,
        radius: Annotated[float | None, Query(gt=0, le=25)] = None,
    ):
        self.station, self.plz, self.lat, self.lng, self.radius = station, plz, lat, lng, radius

    def clause(self, alias: str) -> tuple[str, list]:
        """SQL fragment (starts with AND) and parameters; needs `stations s` in the query."""
        sql, params = [], []
        if self.station:
            sql.append(f"{alias}.station=?")
            params.append(self.station)
        if self.plz:
            sql.append("coalesce(s.post_code,'') LIKE ? || '%'")
            params.append(self.plz)
        if self.lat is not None and self.lng is not None and self.radius is not None:
            ids = nearby(self.lat, self.lng, self.radius)
            if ids:
                sql.append(f"{alias}.station IN ({','.join('?' * len(ids))})")
                params += ids
            else:
                sql.append("0")
        return "".join(f" AND {c}" for c in sql), params


@router.get("/", include_in_schema=False)
def page():
    return FileResponse("sites/charts.html")


@router.get("/info")
def info():
    """Which period and how many stations the database covers."""
    days = query("SELECT min(day) AS first_day, max(day) AS last_day, count(*) AS days FROM done")
    count = query("SELECT count(*) AS stations FROM stations")
    return days[0] | count[0]


@router.get("/stations")
def stations(
    plz: Annotated[str, Query(pattern=r"^\d{0,5}$")] = "",
    q: str = "",
    limit: Annotated[int, Query(ge=1, le=1000)] = 300,
):
    return query(
        """SELECT id, name, brand, post_code, city FROM stations
           WHERE coalesce(post_code,'') LIKE ? || '%'
             AND (name LIKE '%' || ? || '%' OR city LIKE '%' || ? || '%')
           ORDER BY post_code, name LIMIT ?""",
        (plz, q, q, limit),
    )


@router.get("/best-time")
def best_time(
    area: Annotated[Area, Depends()],
    fuel: Fuel = "e10",
    by: Literal["hour", "weekday"] = "hour",
    since: Since = "",
):
    """Mean price per hour of the day (0-23) or weekday (0 = Monday)."""
    where, extra = area.clause("p")
    return query(
        f"""SELECT p.{by} AS {by}, round(sum(p.total)/sum(p.n), 4) AS price
            FROM profile p JOIN stations s ON s.id = p.station
            WHERE p.fuel=? AND p.month>=? {where}
            GROUP BY p.{by} ORDER BY p.{by}""",
        [fuel, since, *extra],
    )


@router.get("/brands")
def brands(area: Annotated[Area, Depends()], fuel: Fuel = "e10", since: Since = ""):
    """Mean price per brand, cheapest first."""
    where, extra = area.clause("p")
    return query(
        f"""SELECT coalesce(nullif(upper(trim(s.brand)),''),'(none)') AS brand,
                   count(DISTINCT p.station) AS stations,
                   round(sum(p.total)/sum(p.n), 4) AS price
            FROM profile p JOIN stations s ON s.id = p.station
            WHERE p.fuel=? AND p.month>=? {where}
            GROUP BY 1 ORDER BY price""",
        [fuel, since, *extra],
    )


@router.get("/history")
def history(area: Annotated[Area, Depends()], fuel: Fuel = "e10", since: Since = ""):
    """Monthly mean price and lowest hourly price over the years."""
    where, extra = area.clause("d")
    return query(
        f"""SELECT substr(d.day,1,7) AS month, round(avg(d.mean),4) AS mean,
                   round(min(d.low),4) AS low, count(DISTINCT d.station) AS stations
            FROM daily d JOIN stations s ON s.id = d.station
            WHERE d.fuel=? AND d.day>=? {where}
            GROUP BY 1 ORDER BY 1""",
        [fuel, since, *extra],
    )


@router.get("/spread")
def spread(area: Annotated[Area, Depends()], fuel: Fuel = "e10", since: Since = ""):
    """Per day: cheapest and most expensive station mean price and the difference."""
    where, extra = area.clause("d")
    return query(
        f"""SELECT d.day AS day, round(min(d.mean),4) AS cheapest, round(max(d.mean),4) AS dearest,
                   round(max(d.mean)-min(d.mean),4) AS spread, count(*) AS stations
            FROM daily d JOIN stations s ON s.id = d.station
            WHERE d.fuel=? AND d.day>=? {where}
            GROUP BY d.day HAVING count(*) >= 2 ORDER BY d.day""",
        [fuel, since, *extra],
    )


@router.get("/forecast")
def forecast(
    station: str,
    fuel: Fuel = "e10",
    hours: Annotated[int, Query(ge=1, le=24)] = 6,
):
    """Price of one station in the next hours, with a backtest of both models."""
    con = connect()
    try:
        return model.forecast(con, station, fuel, hours)
    except LookupError as e:
        raise HTTPException(404, str(e))
    except sqlite3.OperationalError as e:
        raise HTTPException(503, f"Database not ready ({e}) - run ingest.py first")
    finally:
        con.close()
