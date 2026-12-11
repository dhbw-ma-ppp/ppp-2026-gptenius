"""Stream Tankerkoenig day files into small aggregates; raw rows are never stored.

Usage: python ingest.py --data tankerkoenig-data --plz 10 --from 2026-09-01 --to 2026-11-30
Data: Tankerkoenig / MTS-K, CC BY-NC-SA 4.0 (derived data you publish: same licence).

Tables written (all small, one database per region):
  stations  master data of the stations in the postcode area
  state     last known price per station and fuel (carried over from day to day)
  profile   price sums per station, fuel, month, weekday, hour   -> cheapest hour / weekday
  daily     mean and lowest price per station, fuel and day      -> history, spread
  hourly    hourly prices of the last --keep-days days           -> forecast model
  done      days that were already imported
"""

import argparse
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

TZ = "Europe/Berlin"
FUELS = ["diesel", "e5", "e10"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS stations(id TEXT PRIMARY KEY, name TEXT, brand TEXT,
    post_code TEXT, city TEXT, lat REAL, lng REAL);
CREATE TABLE IF NOT EXISTS state(station TEXT, fuel TEXT, price REAL,
    PRIMARY KEY(station, fuel));
CREATE TABLE IF NOT EXISTS profile(station TEXT, fuel TEXT, month TEXT, weekday INT,
    hour INT, total REAL, n INT, PRIMARY KEY(station, fuel, month, weekday, hour));
CREATE TABLE IF NOT EXISTS daily(station TEXT, fuel TEXT, day TEXT, mean REAL,
    low REAL, PRIMARY KEY(station, fuel, day));
CREATE TABLE IF NOT EXISTS hourly(station TEXT, fuel TEXT, ts TEXT, price REAL,
    PRIMARY KEY(station, fuel, ts));
CREATE INDEX IF NOT EXISTS hourly_ts ON hourly(ts);
CREATE TABLE IF NOT EXISTS done(day TEXT PRIMARY KEY);
CREATE INDEX IF NOT EXISTS idx_profile_lookup ON profile(fuel, station, weekday, hour);
CREATE INDEX IF NOT EXISTS idx_daily_lookup ON daily(fuel, day, station);
CREATE INDEX IF NOT EXISTS idx_station_city_brand ON stations(city, brand);
"""


def day_file(root: Path, kind: str, d: date) -> Path:
    return root / kind / f"{d:%Y}" / f"{d:%m}" / f"{d}-{kind}.csv"


def load_stations(con, root: Path, d: date, plz: str) -> set[str]:
    df = pd.read_csv(day_file(root, "stations", d), dtype={"post_code": str})
    df = df[df["post_code"].fillna("").str.startswith(plz)]
    cols = ["uuid", "name", "brand", "post_code", "city", "latitude", "longitude"]
    rows = df[cols].astype(object).where(df[cols].notna(), None)
    con.executemany(
        "INSERT OR REPLACE INTO stations VALUES (?,?,?,?,?,?,?)",
        rows.itertuples(index=False, name=None),
    )
    return set(df["uuid"])


def hourly_prices(changes: pd.DataFrame, previous: dict, d: date, fuel: str):
    """Return (time-weighted hourly prices [hour x station], closing prices)."""
    start = pd.Timestamp(d, tz=TZ)
    end = pd.Timestamp(d + timedelta(days=1), tz=TZ)
    minutes = pd.date_range(start, end, freq="min", inclusive="left").tz_convert("UTC")

    c = changes[["minute", "station_uuid", fuel]].copy()
    c = c.drop_duplicates(["minute", "station_uuid"], keep="last")
    c = c[c["minute"].between(minutes[0], minutes[-1])]
    if c.empty:
        grid = pd.DataFrame(
            index=minutes, columns=pd.Index(list(previous), dtype=object), dtype=float
        )
    else:
        grid = c.pivot(index="minute", columns="station_uuid", values=fuel)
        ids = grid.columns.union(pd.Index(list(previous), dtype=object))
        grid = grid.reindex(index=minutes, columns=ids).astype(float)

    # Yesterday's closing price applies until the first change of today.
    first = grid.iloc[0].fillna(pd.Series(previous, dtype=float))
    grid.iloc[0] = first
    grid = grid.ffill()
    closing = grid.iloc[-1].dropna().to_dict()

    grid = grid.where(grid > 0)  # -1 / 0 mean "no valid price"
    return grid.groupby(grid.index.floor("h")).mean(), closing


def ingest_day(con, root: Path, d: date, wanted: set[str], keep_days: int):
    df = pd.read_csv(day_file(root, "prices", d))
    df = df[df["station_uuid"].isin(wanted)].copy()
    df["minute"] = pd.to_datetime(df["date"], utc=True, format="mixed").dt.floor("min")
    df = df.sort_values("minute", kind="stable")

    for fuel in FUELS:
        previous = dict(con.execute("SELECT station, price FROM state WHERE fuel=?", (fuel,)))
        previous = {k: v for k, v in previous.items() if k in wanted}
        hourly, closing = hourly_prices(df, previous, d, fuel)

        con.executemany(
            "INSERT OR REPLACE INTO state VALUES (?,?,?)",
            [(s, fuel, float(p)) for s, p in closing.items()],
        )

        long = hourly.rename_axis(index="ts", columns="station").stack().dropna()
        long = long.rename("price").reset_index()
        if long.empty:
            continue
        local = long["ts"].dt.tz_convert(TZ)
        rows = [
            (s, fuel, f"{d:%Y-%m}", d.weekday(), int(h), float(p), 1)
            for s, h, p in zip(long["station"], local.dt.hour, long["price"])
        ]
        con.executemany(
            """INSERT INTO profile VALUES (?,?,?,?,?,?,?)
               ON CONFLICT(station, fuel, month, weekday, hour)
               DO UPDATE SET total=total+excluded.total, n=n+excluded.n""",
            rows,
        )
        agg = long.groupby("station")["price"].agg(["mean", "min"])
        con.executemany(
            "INSERT OR REPLACE INTO daily VALUES (?,?,?,?,?)",
            [(s, fuel, str(d), float(r["mean"]), float(r["min"])) for s, r in agg.iterrows()],
        )
        # hourly prices in UTC, only for the last days (used by the forecast model)
        stamps = long["ts"].dt.strftime("%Y-%m-%dT%H:00Z")
        con.executemany(
            "INSERT OR REPLACE INTO hourly VALUES (?,?,?,?)",
            [(s, fuel, t, float(p)) for s, t, p in zip(long["station"], stamps, long["price"])],
        )

    cutoff = (d - timedelta(days=keep_days)).isoformat()
    con.execute("DELETE FROM hourly WHERE ts < ?", (cutoff,))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--plz", required=True, help="postcode prefix, e.g. 10")
    ap.add_argument("--from", dest="start", type=date.fromisoformat, required=True)
    ap.add_argument("--to", dest="end", type=date.fromisoformat, required=True)
    ap.add_argument("--db", default="fuel.db", help="use one database per region")
    ap.add_argument(
        "--keep-days", type=int, default=60, help="days of hourly prices kept for the forecast"
    )
    args = ap.parse_args()
    # <<<<<<< HEAD
    if args.end < args.start:
        ap.error("--to must be on or after --from")

    con = sqlite3.connect(args.db)
    con.executescript(SCHEMA)
    con.execute("PRAGMA journal_mode=WAL")
    # =======
    if args.start > args.end:
        raise SystemExit("--from must not be after --to")

    con = sqlite3.connect(args.db)
    con.executescript(SCHEMA)

    days = [args.start + timedelta(n) for n in range((args.end - args.start).days + 1)]
    done = {r[0] for r in con.execute("SELECT day FROM done")}
    todo = [d for d in days if str(d) not in done]
    if not todo:
        print("nothing to do, all days are already imported")
        return

    # check all files first, so a missing download does not stop the import halfway
    needed = [day_file(args.data, "stations", args.end)]
    needed += [day_file(args.data, "prices", d) for d in todo]
    missing = [p for p in needed if not p.exists()]
    if missing:
        shown = "\n  ".join(str(p) for p in missing[:10])
        more = f"\n  ... and {len(missing) - 10} more" if len(missing) > 10 else ""
        raise SystemExit(
            f"{len(missing)} day file(s) missing, download them first:\n  {shown}{more}"
        )

    # >>>>>>> 3a45d2939cb37250e4c2e785ff18d447d4ddced5
    with con:
        wanted = load_stations(con, args.data, args.end, args.plz)
    if not wanted:
        raise SystemExit(f"No stations with postcode prefix {args.plz!r} found")

    for d in todo:
        last = con.execute("SELECT max(day) FROM done").fetchone()[0]
        if last and str(d - timedelta(days=1)) != last:
            raise SystemExit(f"Import days in order without gaps (last: {last})")
        with con:  # one transaction per day: all or nothing
            ingest_day(con, args.data, d, wanted, args.keep_days)
            con.execute("INSERT INTO done VALUES (?)", (str(d),))
        print("imported", d)


if __name__ == "__main__":
    main()
