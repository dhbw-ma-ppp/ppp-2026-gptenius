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

import sys

# import pandas as pd
from fastapi import FastAPI, Request, HTTPException  # , HTTPException
from fastapi.staticfiles import StaticFiles
import httpx

# import jinja2
from fastapi.templating import Jinja2Templates
from pathlib import Path
import json


# from typing import Literal

API = "http://127.0.0.1:8000"

app = FastAPI(title="Fuel Prices")

templates = Jinja2Templates(directory="sites")

EXTERNAL_API = "https://creativecommons.tankerkoenig.de/json/list.php?lat=52.521&lng=13.438&rad=5.0&sort=dist&type=all&apikey=00000000-0000-0000-0000-000000000002"


app.mount("/static", StaticFiles(directory="sites"), name="static")


@app.get("/cached")
async def loadCached(request: Request):
    """with open("data.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    # Decode the JSON string into a Python dictionary
    data = json.loads(data)

    app.mount("/", StaticFiles(directory="sites", html=True), name="static")"""

    with open("data.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            # "stations": data["stations"],
            "JSON": data
        },
    )


@app.get("/radius/{radius}")
async def show_product(request: Request, radius: str):

    # Fetch data from external API
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(
                f"https://creativecommons.tankerkoenig.de/json/list.php?lat=52.521&lng=13.438&rad={radius}&sort=dist&type=all&apikey=00000000-0000-0000-0000-000000000002"
            )

            response.raise_for_status()

        except httpx.HTTPStatusError:
            raise HTTPException(status_code=404, detail="Product not found")

        except httpx.RequestError:
            raise HTTPException(status_code=502, detail="External API unavailable")

    json_str = response.json()

    # Render HTML template with API data
    if response.json().get("ok") is True:
        with open("data.json", "w", encoding="utf-8") as file:
            json.dump(json.dumps(json_str), file, indent=4, ensure_ascii=False)

    return templates.TemplateResponse(
        request=request, name="index.html", context={"JSON": response.json()}
    )
