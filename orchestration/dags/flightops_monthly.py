"""Load one month of flights, then rebuild and test the gold tables.

BTS publishes a month roughly two months late, so the run on the 1st loads the
month three months earlier: the run dated 2025-04-01 loads January 2025.
Every task is safe to rerun, so retries and backfills never add duplicates.
"""

from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from airflow.timetables.trigger import CronTriggerTimetable

PUBLISHING_LAG_MONTHS = 3


def data_month(run_date: datetime) -> str:
    """The month to load, as YYYY-MM, for a run on the given date."""
    months = run_date.year * 12 + run_date.month - 1 - PUBLISHING_LAG_MONTHS
    return f"{months // 12}-{months % 12 + 1:02d}"


MONTH = "{{ data_month(logical_date) }}"

with DAG(
    dag_id="flightops_monthly",
    description="Download a month of BTS flights, load silver, build and test gold",
    doc_md=__doc__,
    schedule=CronTriggerTimetable("0 6 1 * *", timezone="UTC"),
    start_date=datetime(2023, 4, 1),  # loads January 2023
    catchup=False,  # load history on purpose, with `airflow backfill create`
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
        # Backfills ignore max_active_runs, and the DuckDB gold file allows one writer.
        "max_active_tis_per_dag": 1,
    },
    user_defined_macros={"data_month": data_month},
    tags=["flightops"],
) as dag:
    download = BashOperator(
        task_id="download",
        bash_command=f"flightops download --start {MONTH} --end {MONTH}",
        # Waits about three days in total, in case BTS publishes late.
        retries=10,
        retry_exponential_backoff=True,
        max_retry_delay=timedelta(days=1),
        execution_timeout=timedelta(minutes=30),
    )
    load_silver = BashOperator(
        task_id="load_silver",
        bash_command=f"flightops load --months {MONTH}",
        execution_timeout=timedelta(hours=1),
    )
    build_gold = BashOperator(
        task_id="build_gold",
        bash_command="dbt build --profiles-dir .",
        cwd="/app/warehouse",
        execution_timeout=timedelta(hours=1),
    )
    download >> load_silver >> build_gold
