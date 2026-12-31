"""Check our monthly on-time % against officially published figures.

Fill reference/official_on_time.csv from the BTS website first, then run
    flightops compare
"""

import csv
import sys
from pathlib import Path

import duckdb

from flightops import config

REFERENCE = Path("reference/official_on_time.csv")


def main(argv: list[str] | None = None) -> None:
    with open(REFERENCE, newline="") as f:
        official = {r["month"]: float(r["on_time_pct"]) for r in csv.DictReader(f)}
    if not official:
        sys.exit(f"{REFERENCE} is empty. Add the published figures first.")
    con = duckdb.connect(str(config.DATA_DIR / "gold.duckdb"), read_only=True)
    ours = dict(
        con.execute(
            "select strftime(month_start, '%Y-%m'), 100.0 * sum(on_time_flights) / sum(flights)"
            " from mart_on_time_monthly group by 1"
        ).fetchall()
    )
    gaps = []
    for month, expected in sorted(official.items()):
        if month not in ours:
            print(f"{month}: not loaded")
            continue
        gaps.append(abs(ours[month] - expected))
        print(f"{month}: ours {ours[month]:.2f}%, official {expected:.2f}%, gap {gaps[-1]:.2f}")
    if gaps:
        print(f"Largest gap over {len(gaps)} months: {max(gaps):.2f} percentage points")


if __name__ == "__main__":
    main()
