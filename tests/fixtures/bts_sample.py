"""Tiny made-up files in the BTS layout, for tests only. Never use for results."""

import csv
import random
from pathlib import Path

from flightops.transform.flights import COLUMNS

AIRPORTS = {
    "JFK": (12478, "New York, NY", "NY"),
    "LAX": (12892, "Los Angeles, CA", "CA"),
    "ORD": (13930, "Chicago, IL", "IL"),
}


def flight(y, m, n, rng):
    o, d = rng.sample(list(AIRPORTS), 2)
    cancelled = rng.random() < 0.03
    delay = None if cancelled else rng.randint(-20, 60)

    def seq(code):  # JFK gets a new version from March, to exercise history
        return AIRPORTS[code][0] * 100 + (6 if code == "JFK" and m >= 3 else 5)

    row = {c: "" for c in COLUMNS}
    row.update(
        FlightDate=f"{y}-{m:02d}-{n % 28 + 1:02d}",
        Reporting_Airline=rng.choice(["AA", "DL", "UA"]),
        Tail_Number=f"N{n}",
        Flight_Number_Reporting_Airline=str(n),
        OriginAirportID=AIRPORTS[o][0],
        OriginAirportSeqID=seq(o),
        Origin=o,
        OriginCityName=AIRPORTS[o][1],
        OriginState=AIRPORTS[o][2],
        DestAirportID=AIRPORTS[d][0],
        DestAirportSeqID=seq(d),
        Dest=d,
        DestCityName=AIRPORTS[d][1],
        DestState=AIRPORTS[d][2],
        CRSDepTime="0915",
        Distance="740.00",
        Cancelled="1.00" if cancelled else "0.00",
        Diverted="0.00",
        CancellationCode="B" if cancelled else "",
    )
    if not cancelled:
        row.update(DepDelay=f"{delay}.00", ArrDelay=f"{delay}.00", ArrDel15="1.00" if delay >= 15 else "0.00")
    return row


def write_month(raw_dir: Path, y: int, m: int, n: int = 300, defects: bool = True) -> dict:
    rng = random.Random(y * 100 + m)
    rows = [flight(y, m, i, rng) for i in range(1, n + 1)]
    expected = {"valid": n}
    if defects:
        rows += [dict(rows[0]), dict(rows[1])]  # duplicates
        bad = flight(y, m, n + 1, rng)
        bad["Origin"] = ""
        wrong = flight(y, m, n + 2, rng)
        wrong["FlightDate"] = "1999-01-01"
        rows += [bad, wrong]
        expected.update(duplicate=2, missing_key_field=1, date_outside_file_month=1)
    folder = Path(raw_dir) / f"year={y}" / f"month={m}"
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "flights.csv", "w", newline="") as f:
        # Real files end every line with a comma, which adds an unnamed column.
        w = csv.writer(f)
        w.writerow([*COLUMNS, ""])
        w.writerows([[*r.values(), ""] for r in rows])
    return expected


if __name__ == "__main__":
    from flightops import config

    for month in (1, 2, 3, 4):
        write_month(config.RAW, 2025, month)
    print(f"Wrote 4 sample months to {config.RAW}")
