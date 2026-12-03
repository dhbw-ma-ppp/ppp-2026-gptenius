# Start by executing: uv run fastapi dev main.py
# Then open a browser tab at http://127.0.0.1/static/index.html




import sys
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from typing import Literal

API = "http://127.0.0.1:8000"

app = FastAPI(title="Fuel Prices")

app.mount(
    "/static",
    StaticFiles(directory="sites"),
    name="static"
)