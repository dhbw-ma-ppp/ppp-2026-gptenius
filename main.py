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

# import sys
import os
import sqlite3
import time
from math import cos, hypot, radians

# import pandas as pd
from fastapi import FastAPI, Request, HTTPException, Query  # , HTTPException
from fastapi.staticfiles import StaticFiles
import httpx

# import jinja2
from fastapi.templating import Jinja2Templates

# from pathlib import Path
# import json
from typing import Literal


API = "http://127.0.0.1:8000"

API_KEY = os.environ.get("TANKERKOENIG_API_KEY", "")


DB = os.environ.get("FUEL_DB", "fuel.db")
Fuel = Literal["diesel", "e5", "e10"]
app = FastAPI(title="Fuel Prices")
app.mount("/static", StaticFiles(directory="sites"), name="static")
templates = Jinja2Templates(directory="sites")
cache: dict[tuple, tuple[float, dict]] = {}
last_request = 0.0


def query(sql: str, params: tuple) -> list[dict]:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, params)]
    finally:
        con.close()


def sample_data(lat: float, lng: float, radius: float) -> dict:
    """Same shape as list.php, built from the database."""
    rows = query(
        """SELECT s.*, max(CASE WHEN fuel='diesel' THEN price END) AS diesel,
                  max(CASE WHEN fuel='e5' THEN price END) AS e5,
                  max(CASE WHEN fuel='e10' THEN price END) AS e10
           FROM stations s JOIN state t ON t.station = s.id GROUP BY s.id""",
        (),
    )
    found = []
    for r in rows:
        dist = hypot((r["lat"] - lat) * 111.2, (r["lng"] - lng) * 111.2 * cos(radians(lat)))
        if dist <= radius:
            found.append(
                r
                | {
                    "dist": round(dist, 1),
                    "place": r["city"],
                    "postCode": r["post_code"],
                    "street": "",
                    "houseNumber": "",
                    "isOpen": True,
                }
            )
    return {"ok": True, "status": "sample data", "stations": sorted(found, key=lambda r: r["dist"])}


@app.get("/radius/{radius}")
async def radius_search(request: Request, radius: float, lat: float = 52.521, lng: float = 13.438):
    global last_request
    if not 0 < radius <= 25:
        raise HTTPException(422, "radius must be between 0 and 25 km")
    if not API_KEY:  # no key yet: show invented data from the test database
        return templates.TemplateResponse(
            request=request, name="index.html", context={"JSON": sample_data(lat, lng, radius)}
        )
    key = (round(lat, 3), round(lng, 3), radius)
    hit = cache.get(key)
    if not hit or time.time() - hit[0] > 300:
        if time.time() - last_request < 60:
            if not hit:
                raise HTTPException(429, "Please wait a minute")
        else:
            last_request = time.time()
            params = {"lat": key[0], "lng": key[1], "rad": radius, "type": "all", "apikey": API_KEY}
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
            hit = cache[key] = (time.time(), data)
    return templates.TemplateResponse(request=request, name="index.html", context={"JSON": hit[1]})


@app.get("/stats/best-time")
def best_time(
    fuel: Fuel = "e10",
    station: str | None = None,
    plz: str = "",
    by: Literal["hour", "weekday"] = "hour",
    since: str = Query("2026-04", pattern=r"^\d{4}-\d{2}$"),
):
    """Cheapest hour or weekday (0 = Monday) for a station or postcode area."""
    return query(
        f"""SELECT p.{by} AS {by}, round(sum(total)/sum(n), 4) AS price
            FROM profile p JOIN stations s ON s.id = p.station
            WHERE fuel=? AND month>=? AND (? IS NULL OR station=?)
              AND coalesce(post_code,'') LIKE ? || '%'
            GROUP BY p.{by} ORDER BY price""",
        (fuel, since, station, station, plz),
    )


@app.get("/stats/brands")
def brands(fuel: Fuel = "e10", since: str = "2026-04"):
    return query(
        """SELECT coalesce(nullif(upper(trim(brand)),''),'(none)') AS brand,
                  count(DISTINCT station) AS stations,
                  round(sum(total)/sum(n), 4) AS price
           FROM profile p JOIN stations s ON s.id = p.station
           WHERE fuel=? AND month>=? GROUP BY 1 ORDER BY price""",
        (fuel, since),
    )


@app.get("/stats/history/{station}")
def history(station: str, fuel: Fuel = "e10"):
    return query(
        """SELECT substr(day,1,7) AS month, round(avg(mean),4) AS mean,
                  min(low) AS low FROM daily
           WHERE station=? AND fuel=? GROUP BY 1 ORDER BY 1""",
        (station, fuel),
    )
