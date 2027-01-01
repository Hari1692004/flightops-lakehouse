"""Needs Airflow, so it runs in the Airflow image and its own CI job."""

from datetime import datetime
from pathlib import Path

import pytest
from airflow.dag_processing.dagbag import DagBag

DAGS = Path(__file__).parents[1] / "dags"


@pytest.fixture(scope="module")
def dag():
    bag = DagBag(dag_folder=str(DAGS))
    assert bag.import_errors == {}
    return bag.dags["flightops_monthly"]


def test_tasks_run_in_order(dag):
    assert dag.get_task("download").downstream_task_ids == {"load_silver"}
    assert dag.get_task("load_silver").downstream_task_ids == {"build_gold"}


def test_runs_never_overlap(dag):
    assert dag.max_active_runs == 1
    assert all(task.max_active_tis_per_dag == 1 for task in dag.tasks)
    assert dag.catchup is False


@pytest.mark.parametrize(
    "run_date, month",
    [((2025, 4, 1), "2025-01"), ((2025, 3, 1), "2024-12"), ((2025, 1, 1), "2024-10")],
)
def test_run_loads_the_month_three_back(dag, run_date, month):
    assert dag.user_defined_macros["data_month"](datetime(*run_date)) == month


def test_download_and_load_use_the_same_month(dag):
    for task in ("download", "load_silver"):
        assert "data_month(logical_date)" in dag.get_task(task).bash_command
