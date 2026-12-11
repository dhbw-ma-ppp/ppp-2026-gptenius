"""Create invented Tankerkoenig-style day files for testing. The prices are NOT real.

Usage:   python make_testdata.py                      (45 days up to yesterday, 30 stations)
         python make_testdata.py --days 60 --stations 40 --out tankerkoenig-data

Prints the matching ingest.py command when it is done.
"""

import argparse
import random
from datetime import date, datetime, timedelta
from pathlib import Path

CITY = (52.52, 13.40)  # centre of the invented stations (Berlin)
BRANDS = {"ARAL": 0.04, "SHELL": 0.04, "TOTAL": 0.02, "JET": -0.02, "STAR": -0.01, "AGIP": 0.0}
POST_CODES = ["10115", "10243", "10405", "10557", "10707", "10965", "10179", "10318", "10781"]

# Typical extra cost (EUR/l) per hour of the day: dear in the morning, cheap in the evening.
HOUR_OFFSET = [
    0.02,
    0.01,
    0.01,
    0.01,
    0.02,
    0.05,
    0.09,
    0.10,
    0.08,
    0.05,
    0.04,
    0.04,
    0.05,
    0.04,
    0.03,
    0.03,
    0.02,
    0.00,
    -0.03,
    -0.05,
    -0.04,
    -0.02,
    0.00,
    0.01,
]
WEEKDAY_OFFSET = [0.01, 0.00, 0.00, 0.01, 0.02, 0.03, 0.03]  # Monday first; weekends dearer


def make_stations(n: int, rng: random.Random) -> list[dict]:
    stations = []
    for i in range(n):
        brand = rng.choice(list(BRANDS))
        stations.append(
            {
                "uuid": f"00000000-0000-4000-8000-{i:012d}",
                "name": f"{brand.title()} Teststation {i + 1}",
                "brand": brand,
                "post_code": rng.choice(POST_CODES),
                "city": "Berlin",
                "latitude": round(CITY[0] + rng.uniform(-0.09, 0.09), 5),
                "longitude": round(CITY[1] + rng.uniform(-0.14, 0.14), 5),
                "level": BRANDS[brand] + rng.uniform(-0.03, 0.03),  # fixed price level
            }
        )
    return stations


def price_at(st: dict, day: date, hour: int, drift: float, rng: random.Random) -> float:
    """e10 price of a station at a given hour."""
    base = 1.75 + st["level"] + drift
    return base + HOUR_OFFSET[hour] + WEEKDAY_OFFSET[day.weekday()] + rng.uniform(-0.008, 0.008)


def write_day(root: Path, day: date, stations: list[dict], drift: float, rng: random.Random):
    changes = []  # (time, station uuid, diesel, e5, e10)
    for st in stations:
        # 6-10 price changes per day: every station reacts at slightly different times
        hours = sorted(rng.sample(range(24), rng.randint(6, 10)))
        if 0 not in hours:
            hours.insert(0, 0)  # a price at the start of the day, so nothing is missing
        for h in hours:
            t = datetime(day.year, day.month, day.day, h, rng.randint(0, 59), rng.randint(0, 59))
            e10 = round(price_at(st, day, h, drift, rng), 3)
            changes.append((t, st["uuid"], round(e10 - 0.10, 3), round(e10 + 0.06, 3), e10))
    changes.sort()

    folder = root / "prices" / f"{day:%Y}" / f"{day:%m}"
    folder.mkdir(parents=True, exist_ok=True)
    # winter offset +01 is fine for a test; the importer converts everything to UTC
    lines = ["date,station_uuid,diesel,e5,e10"]
    for t, uuid, diesel, e5, e10 in changes:
        lines.append(f"{t:%Y-%m-%d %H:%M:%S}+01,{uuid},{diesel:.3f},{e5:.3f},{e10:.3f}")
    (folder / f"{day}-prices.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    folder = root / "stations" / f"{day:%Y}" / f"{day:%m}"
    folder.mkdir(parents=True, exist_ok=True)
    lines = ["uuid,name,brand,post_code,city,latitude,longitude"]
    for st in stations:
        row = [
            st[k] for k in ("uuid", "name", "brand", "post_code", "city", "latitude", "longitude")
        ]
        lines.append(",".join(map(str, row)))
    (folder / f"{day}-stations.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("tankerkoenig-data"))
    ap.add_argument("--days", type=int, default=45, help="number of days (at least 25 recommended)")
    ap.add_argument("--stations", type=int, default=30)
    ap.add_argument("--end", type=date.fromisoformat, default=date.today() - timedelta(days=1))
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    if args.days < 1 or args.stations < 2:
        raise SystemExit("--days must be at least 1 and --stations at least 2")

    rng = random.Random(args.seed)
    stations = make_stations(args.stations, rng)
    start = args.end - timedelta(days=args.days - 1)
    drift = 0.0
    for n in range(args.days):
        drift = max(-0.15, min(0.15, drift + rng.uniform(-0.01, 0.01)))  # slow market movement
        write_day(args.out, start + timedelta(n), stations, drift, rng)

    print(f"{args.days} days, {args.stations} stations written to {args.out}/")
    print("Next step:")
    print(f"  python ingest.py --data {args.out} --plz 10 --from {start} --to {args.end}")


if __name__ == "__main__":
    main()
