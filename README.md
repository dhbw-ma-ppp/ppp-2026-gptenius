# <Team name>: <what the app is called>

GPTenius

## What it does

Displays live data of every german pertrol-station.
Display historical prices and trends.
Plot graphs of prices by time, day and year.

## How to start it

$env:TANKERKOENIG_API_KEY="API-KEY"    
uv run fastapi dev dev_server.py

## The data

https://creativecommons.tankerkoenig.de/     -- Petrol station data

### What the data reflects, and what it doesn't

Due to complications with the API-service we had to invent historical data.
Current prices however are real and show differences in prices by brands and locations.

## Team

| Member | GitHub | Main work packages |
|Elias|RetlawElias|Overall logic and functionallity|
|Jürgen|JTruemper| Website design and UI functions  |
|Alex|alexsch2709|Testing and project structure|


The work packages are on the Project board of this repository. How we work: see
[WORKFLOW.md](WORKFLOW.md).
