"""Raw CSV -> silver.

flightops load                    # only months not loaded yet
flightops load --months 2025-03   # reload one month
flightops load --mode full        # rebuild everything
"""

import argparse
import json
import logging
import re
import time
from datetime import UTC, datetime

from pyspark import StorageLevel
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from flightops import config
from flightops.storage import tables
from flightops.storage.session import spark_session
from flightops.transform.flights import classify, standardize, with_on_time

log = logging.getLogger(__name__)

Month = tuple[int, int]


class ReconciliationError(RuntimeError):
    pass


def raw_months() -> list[Month]:
    found = []
    for f in config.RAW.glob("year=*/month=*/flights.csv"):
        y, m = re.search(r"year=(\d+).month=(\d+)", str(f)).groups()
        found.append((int(y), int(m)))
    return sorted(found)


def loaded_months(spark: SparkSession) -> set[Month]:
    if not tables.exists(spark, "flights"):
        return set()
    rows = tables.read(spark, "flights").select("year", "month").distinct().collect()
    return {(r.year, r.month) for r in rows}


def run(spark: SparkSession, mode: str = "incremental", months: list[Month] | None = None) -> dict:
    if mode == "full" and months:
        raise ValueError("A full rebuild always covers every month; drop --months")
    available = raw_months()
    if months:
        unknown = sorted(set(months) - set(available))
        if unknown:
            raise ValueError(f"No raw file for: {unknown}")
    elif mode == "full":
        months = available
    else:
        done = loaded_months(spark)
        months = [m for m in available if m not in done]
    if not available:
        raise ValueError(f"No raw files in {config.RAW}. Run `flightops download` first.")
    if not months:
        return {"mode": mode, "months": 0, "raw_rows": 0, "message": "nothing new to load"}

    log.info("Loading %d month(s), mode=%s, format=%s", len(months), mode, config.TABLE_FORMAT)
    start = time.perf_counter()
    paths = [str(config.RAW / f"year={y}" / f"month={m}" / "flights.csv") for y, m in months]
    raw = (
        spark.read.option("header", True).option("escape", '"').option("basePath", str(config.RAW)).csv(paths)
    )
    raw_rows = raw.count()
    # Kept on disk, not in memory: years of rows would leave no room for sorting.
    rows = classify(standardize(raw)).persist(StorageLevel.DISK_ONLY)
    try:
        counts = {r["status"]: r["count"] for r in rows.groupBy("status").count().collect()}
        # Every raw row must be accounted for before anything is written.
        if sum(counts.values()) != raw_rows:
            raise ReconciliationError(f"{raw_rows} raw rows but {counts} after classification")
        silver = with_on_time(rows.filter("status = 'valid'").drop("status"))
        rejected = rows.filter("status <> 'valid'")
        if mode == "full":
            tables.replace_all(silver, "flights")
            tables.replace_all(rejected, "quarantine")
        else:
            tables.replace_months(silver, "flights", months)
            tables.replace_months(rejected, "quarantine", months)
    finally:
        rows.unpersist()

    wanted = [y * 100 + m for y, m in months]
    written = (
        tables.read(spark, "flights").filter((F.col("year") * 100 + F.col("month")).isin(wanted)).count()
    )
    if written != counts.get("valid", 0):
        raise ReconciliationError(f"Expected {counts.get('valid', 0)} silver rows, found {written}")
    return {
        "finished_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "table_format": config.TABLE_FORMAT,
        "mode": mode,
        "months": len(months),
        "raw_rows": raw_rows,
        "silver_rows": written,
        "rejected": {k: v for k, v in counts.items() if k != "valid"},
        "seconds": round(time.perf_counter() - start, 2),
    }


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["incremental", "full"], default="incremental")
    p.add_argument("--months", nargs="*", help="YYYY-MM, for incremental reloads")
    a = p.parse_args(argv)
    months = [tuple(map(int, s.split("-"))) for s in a.months] if a.months else None
    result = run(spark_session(), a.mode, months)
    config.RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(config.RUN_LOG, "a") as f:
        f.write(json.dumps(result) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
