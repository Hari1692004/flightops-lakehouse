"""Time a full reload against loading only the newest month.

    flightops benchmark --repeats 5

Both start from the same loaded table and end with the same table. One warm-up
of each is discarded, the order alternates, and every timing is saved.
"""

import argparse
import json
import os
import platform
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

from flightops import config
from flightops.pipelines.silver import raw_months, run
from flightops.storage.session import spark_session


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--repeats", type=int, default=5)
    a = p.parse_args(argv)
    months = raw_months()
    if len(months) < 2:
        raise SystemExit("Download at least two months first.")
    spark = spark_session()
    jobs = {
        "full": lambda: run(spark, "full"),
        "incremental": lambda: run(spark, "incremental", [months[-1]]),
    }
    for job in jobs.values():
        job()
    times, rows = {"full": [], "incremental": []}, {}
    for i in range(a.repeats):
        for name in list(jobs) if i % 2 == 0 else reversed(list(jobs)):
            r = jobs[name]()
            times[name].append(r["seconds"])
            rows[name] = r["raw_rows"]
            print(f"run {i + 1} {name}: {r['seconds']}s", flush=True)
    full, inc = median(times["full"]), median(times["incremental"])
    out = {
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "machine": {"cpu": platform.processor() or platform.machine(), "threads": os.cpu_count()},
        "table_format": config.TABLE_FORMAT,
        "months_in_table": len(months),
        "rows": rows,
        "seconds": times,
        "median_full_s": full,
        "median_incremental_s": inc,
        "time_saved_pct": round(100 * (1 - inc / full), 1),
    }
    path = Path("results/benchmark.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2), f"\nSaved to {path}")


if __name__ == "__main__":
    main()
