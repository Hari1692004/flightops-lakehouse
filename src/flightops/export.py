"""Write the gold tables the Power BI report needs as small Parquet files.

flightops export
"""

import argparse
import logging
from pathlib import Path

import duckdb

from flightops import config

log = logging.getLogger(__name__)

# Shared column names let Power BI link the tables by itself.
TABLES = {
    "on_time": """
        select month_start, airline_code, origin_airport_id, flights, on_time_flights, cancelled_flights
        from mart_on_time_monthly""",
    "delay_causes": """
        select month_start, airline_code, origin_airport_id, cause, delay_min
        from mart_delay_causes_monthly""",
    "airlines": "select airline_code, airline_name from dim_airline",
    "airports": """
        select airport_id as origin_airport_id, airport_code, city, state,
               city || ' (' || airport_code || ')' as airport
        from dim_airport where is_current""",
    "months": """
        select distinct month_start, year(month_start) as year, month(month_start) as month_number,
               strftime(month_start, '%b') as month_name
        from mart_on_time_monthly""",
}


def export(out: Path) -> dict[str, int]:
    """Write one file per table and return the row counts."""
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    with duckdb.connect(str(config.DATA_DIR / "gold.duckdb"), read_only=True) as con:
        for name, query in TABLES.items():
            rows = con.sql(query).order("all")
            rows.write_parquet(str(out / f"{name}.parquet"))
            counts[name] = len(rows)
            log.info("%s: %s rows", name, f"{counts[name]:,}")
    return counts


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="flightops export")
    parser.add_argument("--out", type=Path, default=Path("dashboard/data"))
    export(parser.parse_args(argv).out)


if __name__ == "__main__":
    main()
