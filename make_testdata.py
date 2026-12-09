"""Create INVENTED test data in the Tankerkoenig CSV layout (folder: testdata)."""

import random
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

random.seed(1)
ROOT, TZ = Path("testdata"), ZoneInfo("Europe/Berlin")
START, DAYS = date(2026, 9, 1), 60
stations = [
    (f"test-{i:02d}", brand, 52.50 + i * 0.004, 13.40 + i * 0.006)
    for i, brand in enumerate(["Alpha", "Beta", "Gamma", ""] * 3)
]


def write(kind, day, header, rows):
    folder = ROOT / kind / f"{day:%Y}" / f"{day:%m}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{day}-{kind}.csv").write_text("\n".join([header, *rows]) + "\n")


for n in range(DAYS):
    day = START + timedelta(days=n)
    changes = []
    for i, (uid, *_) in enumerate(stations):
        base = 1.70 + (i % 4) * 0.02 + random.uniform(-0.01, 0.01)
        # one rise at noon, otherwise falling prices
        for hour, extra in [(0, 0.04), (7, 0.02), (12, 0.12), (15, 0.09), (19, 0.06), (22, 0.05)]:
            minute = 0 if hour in (0, 12) else random.randrange(60)
            t = datetime(day.year, day.month, day.day, hour, minute, tzinfo=TZ)
            e10 = round(base + extra, 3)
            changes.append((t, f"{uid},{e10 - 0.04:.3f},{e10 + 0.06:.3f},{e10:.3f},1,1,1"))
    changes.sort()
    write(
        "prices",
        day,
        "date,station_uuid,diesel,e5,e10,dieselchange,e5change,e10change",
        [f"{t.isoformat(sep=' ')[:-3]},{row}" for t, row in changes],
    )
    write(
        "stations",
        day,
        "uuid,name,brand,street,house_number,post_code,city,latitude,longitude",
        [
            f"{u},Test station {u},{b},Teststr.,1,10115,Berlin,{la:.4f},{lo:.4f}"
            for u, b, la, lo in stations
        ],
    )

print(f"Created {DAYS} days from {START} to {day} in {ROOT}/")
