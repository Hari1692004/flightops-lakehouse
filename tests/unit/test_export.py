import duckdb
import pytest

from flightops import config
from flightops.export import export


@pytest.fixture
def exported(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    with duckdb.connect(str(tmp_path / "gold.duckdb")) as con:
        con.execute("""
            create table mart_on_time_monthly as
            select date '2025-01-01' as month_start, 'AA' as airline_code, 1 as origin_airport_id,
                   10 as flights, 8 as on_time_flights, 1 as cancelled_flights
            union all select date '2025-01-01', 'DL', 1, 5, 5, 0;
            create table mart_delay_causes_monthly as
            select date '2025-01-01' as month_start, 'AA' as airline_code, 1 as origin_airport_id,
                   'Airline' as cause, 30.0 as delay_min;
            create table dim_airline as select 'AA' as airline_code, 'American Airlines' as airline_name;
            create table dim_airport as
            select 1 as airport_id, 'JFK' as airport_code, 'New York, NY' as city, 'NY' as state,
                   false as is_current
            union all select 1, 'JFK', 'New York, NY', 'NY', true;
        """)
    out = tmp_path / "out"
    return out, export(out)


def test_writes_every_table(exported):
    out, counts = exported
    assert counts == {"on_time": 2, "delay_causes": 1, "airlines": 1, "airports": 1, "months": 1}
    assert {p.stem for p in out.glob("*.parquet")} == set(counts)


def test_airports_has_one_current_row_each(exported):
    out, _ = exported
    rows = duckdb.sql(f"select origin_airport_id, airport from '{out / 'airports.parquet'}'").fetchall()
    assert rows == [(1, "New York, NY (JFK)")]
