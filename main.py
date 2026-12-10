# Start by executing: uv run fastapi dev main.py
# Then open a browser tab at http://127.0.0.1:8000/radius/x
# Replace x with a random decimal Number


"""
### 4. Cheapest time to fill up (fuel prices)

- **Data:** Tankerkönig, every price change at every German petrol station since June 2014
  (from the Markttransparenzstelle), `creativecommons.tankerkoenig.de`, CC BY-NC-SA 4.0. A free
  API key gives current prices as well.
- **App:** cheapest hour and weekday to fill up, for a station or an area; how far prices differ
  between nearby stations; brands compared; prices over the years.
- **Model (optional):** predict a station's price in the next hours from the time of day,
  weekday and its recent prices.
- **Work packages:** stations data; price data; turning price changes into prices per hour;
  statistics; API; charts.
- **Watch out:** the data lists price *changes*, not prices at fixed times, and there are a lot
  of them (several per station and day). ShareAlike: whatever you publish from the data goes
  under the same licence.
"""

import asyncio
import json
import os
import sqlite3
import time
from datetime import datetime
from math import cos, hypot, radians
from zoneinfo import ZoneInfo

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

API_KEY = os.environ.get("TANKERKOENIG_API_KEY", "")
CACHE_DB = os.environ.get("FUEL_CACHE_DB", "cache.db")
HISTORY_DB = os.getenv("FUEL_HISTORY_DB", "fuel.db")
TZ = ZoneInfo("Europe/Berlin")

app = FastAPI(title="Fuel Prices")
app.mount("/static", StaticFiles(directory="sites"), name="static")
templates = Jinja2Templates(directory="sites")

fetch_lock = asyncio.Lock()  # only one request at a time may call the external service
last_request = 0.0

CACHE_SCHEMA = """
-- One row per station and hour: the cache never holds more than that.
CREATE TABLE IF NOT EXISTS station_hour(
    station TEXT, hour TEXT, lat REAL, lng REAL, data TEXT,
    PRIMARY KEY(station, hour));
-- Which areas were already fetched from the service in a given hour.
CREATE TABLE IF NOT EXISTS area(
    lat REAL, lng REAL, radius REAL, hour TEXT,
    PRIMARY KEY(lat, lng, hour));
"""


def init_cache() -> None:
    con = sqlite3.connect(CACHE_DB)
    try:
        con.executescript(CACHE_SCHEMA)
        con.commit()
    finally:
        con.close()


init_cache()


def dist_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Flat-earth distance in km; good enough for radii up to 25 km."""
    return hypot((lat2 - lat1) * 111.2, (lng2 - lng1) * 111.2 * cos(radians(lat1)))


def current_hour() -> str:
    """Cache bucket for 'now', in local time, e.g. '2026-12-09T17'."""
    return datetime.now(TZ).strftime("%Y-%m-%dT%H")


def cache_lookup(lat: float, lng: float, radius: float, hour: str) -> list[dict] | None:
    """Stations for this search from the cache, or None if the area is not cached for this hour.

    An area is covered if an already fetched circle fully contains the requested one.
    """
    con = sqlite3.connect(CACHE_DB)
    try:
        areas = con.execute("SELECT lat, lng, radius FROM area WHERE hour=?", (hour,)).fetchall()
        if not any(dist_km(a, b, lat, lng) + radius <= r for a, b, r in areas):
            return None
        stations = []
        for s_lat, s_lng, data in con.execute(
            "SELECT lat, lng, data FROM station_hour WHERE hour=?", (hour,)
        ):
            dist = dist_km(lat, lng, s_lat, s_lng)
            if dist <= radius:
                stations.append(json.loads(data) | {"dist": round(dist, 1)})
        return sorted(stations, key=lambda s: s["dist"])
    finally:
        con.close()


def cache_store(lat: float, lng: float, radius: float, hour: str, stations: list[dict]) -> None:
    """Write one row per station for this hour and drop everything from other hours."""
    con = sqlite3.connect(CACHE_DB)
    try:
        with con:
            con.execute("DELETE FROM station_hour WHERE hour<>?", (hour,))
            con.execute("DELETE FROM area WHERE hour<>?", (hour,))
            con.executemany(
                "INSERT OR REPLACE INTO station_hour VALUES (?,?,?,?,?)",
                [
                    (
                        s["id"],
                        hour,
                        s["lat"],
                        s["lng"],
                        json.dumps({k: v for k, v in s.items() if k != "dist"}),
                    )
                    for s in stations
                ],
            )
            con.execute(
                """INSERT INTO area VALUES (?,?,?,?)
                   ON CONFLICT(lat, lng, hour) DO UPDATE SET radius=max(radius, excluded.radius)""",
                (lat, lng, radius, hour),
            )
    finally:
        con.close()


async def fetch_service(lat: float, lng: float, radius: float) -> list[dict]:
    """Ask Tankerkönig for all stations around a point."""
    params = {"lat": lat, "lng": lng, "rad": radius, "type": "all", "apikey": API_KEY}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                "https://creativecommons.tankerkoenig.de/json/list.php", params=params
            )
            r.raise_for_status()
            data = r.json()
    except httpx.HTTPError, ValueError:
        raise HTTPException(502, "External API unavailable")
    if not data.get("ok"):
        raise HTTPException(502, data.get("message", "API error"))
    return data.get("stations", [])


@app.get("/radius/{radius}")
async def radius_search(request: Request, radius: float, lat: float = 52.521, lng: float = 13.438):
    global last_request
    if not 0 < radius <= 25:
        raise HTTPException(422, "radius must be between 0 and 25 km")
    if not API_KEY:
        raise HTTPException(503, "Set the environment variable TANKERKOENIG_API_KEY first")

    lat, lng = round(lat, 3), round(lng, 3)
    hour = current_hour()

    # 1. look in the cache
    stations = await run_in_threadpool(cache_lookup, lat, lng, radius, hour)

    if stations is None:
        async with fetch_lock:
            # another request may have filled the cache while we were waiting
            stations = await run_in_threadpool(cache_lookup, lat, lng, radius, hour)
            if stations is None:
                # 2. nothing cached: ask the service directly ...
                if time.time() - last_request < 60:
                    raise HTTPException(429, "Please wait a minute")
                last_request = time.time()
                fetched = await fetch_service(lat, lng, radius)
                # 3. ... and write the result to the cache (one row per station and hour)
                await run_in_threadpool(cache_store, lat, lng, radius, hour, fetched)
                stations = await run_in_threadpool(cache_lookup, lat, lng, radius, hour)

    data = {
        "ok": True,
        "license": "CC BY 4.0 -  https://creativecommons.tankerkoenig.de",
        "data": "MTS-K",
        "status": "ok",
        "stations": stations or [],
    }
    return templates.TemplateResponse(request=request, name="index.html", context={"JSON": data})
