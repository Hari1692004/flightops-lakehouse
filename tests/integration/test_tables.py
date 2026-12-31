import pytest

from flightops import config
from flightops.storage import tables


@pytest.fixture
def table(spark, tmp_path, monkeypatch):
    if config.TABLE_FORMAT == "iceberg":
        spark.sql("DROP TABLE IF EXISTS lake.silver.demo")
    else:
        monkeypatch.setattr(config, "LAKE", tmp_path)
    return "demo"


def frame(spark, *rows):
    return spark.createDataFrame(rows, "id int, year int, month int")


def ids(spark, table):
    return sorted(r["id"] for r in tables.read(spark, table).collect())


def test_replacing_a_month_leaves_the_others_alone(spark, table):
    assert not tables.exists(spark, table)
    tables.replace_all(frame(spark, (1, 2025, 1), (2, 2025, 2)), table)
    tables.replace_months(frame(spark, (3, 2025, 2)), table, [(2025, 2)])
    assert ids(spark, table) == [1, 3]


def test_replacing_with_no_rows_clears_the_month(spark, table):
    tables.replace_all(frame(spark, (1, 2025, 1), (2, 2025, 2)), table)
    tables.replace_months(frame(spark), table, [(2025, 2)])
    assert ids(spark, table) == [1]


def test_full_replacement_drops_old_months(spark, table):
    tables.replace_all(frame(spark, (1, 2025, 1)), table)
    tables.replace_all(frame(spark, (2, 2025, 2)), table)
    assert ids(spark, table) == [2]
