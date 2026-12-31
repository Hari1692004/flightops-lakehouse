import pytest

from flightops import config
from flightops.pipelines import silver
from flightops.storage import tables
from tests.fixtures.bts_sample import write_month


@pytest.fixture
def lake(spark, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RAW", tmp_path / "raw")
    if config.TABLE_FORMAT == "iceberg":
        for t in ("flights", "quarantine"):
            spark.sql(f"DROP TABLE IF EXISTS lake.silver.{t}")
    else:
        monkeypatch.setattr(config, "LAKE", tmp_path / "lake")
    return config.RAW


def snapshot(spark):
    df = tables.read(spark, "flights")
    return sorted(map(str, df.select(*sorted(df.columns)).collect()))


def test_every_row_is_accounted_for(spark, lake):
    expected = write_month(lake, 2025, 1)
    r = silver.run(spark)
    assert r["silver_rows"] == expected.pop("valid")
    assert r["rejected"] == expected


def test_only_new_months_are_loaded(spark, lake):
    write_month(lake, 2025, 1)
    silver.run(spark)
    write_month(lake, 2025, 2)
    assert silver.run(spark)["months"] == 1
    assert silver.run(spark)["months"] == 0
    assert silver.loaded_months(spark) == {(2025, 1), (2025, 2)}


def test_rerun_does_not_change_the_table(spark, lake):
    for m in (1, 2):
        write_month(lake, 2025, m)
    silver.run(spark)
    before = snapshot(spark)
    silver.run(spark, months=[(2025, 2)])
    assert snapshot(spark) == before


def test_incremental_matches_full_reload(spark, lake):
    write_month(lake, 2025, 1)
    silver.run(spark)
    write_month(lake, 2025, 2)
    silver.run(spark)
    incremental = snapshot(spark)
    silver.run(spark, "full")
    assert snapshot(spark) == incremental


def test_corrected_file_clears_old_quarantine(spark, lake):
    for m in (1, 2):
        write_month(lake, 2025, m)
    silver.run(spark)
    write_month(lake, 2025, 1, defects=False)
    silver.run(spark, months=[(2025, 1)])
    left = tables.read(spark, "quarantine").select("month").distinct().collect()
    assert [r.month for r in left] == [2]


def test_cancelled_flights_are_not_on_time(spark, lake):
    write_month(lake, 2025, 1)
    silver.run(spark)
    df = tables.read(spark, "flights")
    assert df.filter("cancelled").count() > 0
    assert df.filter("cancelled and is_on_time").count() == 0
    assert df.filter("is_on_time is null").count() == 0


def test_changed_source_schema_fails(spark, lake):
    write_month(lake, 2025, 1)
    f = lake / "year=2025" / "month=1" / "flights.csv"
    f.write_text(f.read_text().replace("ArrDel15", "ArrivalDelay15", 1))
    with pytest.raises(ValueError, match="ArrDel15"):
        silver.run(spark)
