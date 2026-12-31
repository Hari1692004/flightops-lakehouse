# FlightOps Lakehouse

Which US airlines and airports miss their on-time targets, and why? This pipeline loads public flight records from the US Bureau of Transportation Statistics (BTS) into a tested star schema.

**Status: in progress.** Measured so far on six months of real data; see [Results](#results).

```
BTS monthly zip -> raw CSV -> PySpark: clean, check, dedupe -> Iceberg silver tables -> dbt star schema (DuckDB)
                                         \-> quarantine table (every rejected row, with its reason)
```

## How it works

- **Incremental loads:** only months not loaded yet are processed. Each load replaces whole months, so reruns never create duplicates.
- **Row reconciliation:** every raw row must end up valid, duplicate or rejected with a reason. If the counts don't match, the run fails.
- **Airport history (SCD type 2):** BTS gives an airport a new ID when its details change. Each flight joins to the airport version in force that day.
- **Official on-time rule:** a flight is on time if it arrives under 15 minutes late. Cancelled and diverted flights count as not on time.

## Run it

You need Docker Desktop.

```
docker compose build
docker compose run --rm app pytest -q
docker compose run --rm app flightops download --start 2025-01 --end 2025-06
docker compose run --rm app bash scripts/run.sh
```

Then measure it:

```
docker compose run --rm app flightops benchmark --repeats 5
```

To check accuracy, copy the published monthly on-time percentages into `reference/official_on_time.csv`, using the same months and reporting carriers, then run:

```
docker compose run --rm app flightops compare
```

## Results

Measured on January-June 2025, using Iceberg tables.

| Measure | Result |
|---|---|
| Flight records loaded | 3,446,676 (none rejected) |
| Full reload of 6 months, median of 5 | 29.55 s |
| Newest month only, median of 5 | 9.53 s (67.7% less) |
| Largest gap from official monthly on-time % | 0.00 percentage points |

- **Timings:** they cover the Spark load into silver, not the dbt build. Full reloads ranged from 24.5 to 47.8 s and incremental loads from 8.0 to 13.0 s. Every run is in `results/benchmark.json`. Machine: Intel i7-13650HX, with 8 GB of memory for Docker. The saving grows with the number of months loaded.
- **Accuracy:** official figures come from the [BTS monthly on-time table](https://www.transtats.bts.gov/HomeDrillChart_Month.asp?Sel_Year=2025&Arr_Del=1). BTS also publishes the raw files, so a match shows that the pipeline keeps and counts flights correctly. It isn't an independent check of the source data.
- **Airport history:** none of the 346 airports changed version in these six months, so this part is only tested on sample data so far.

## Project layout

```
src/flightops/   ingestion, transform, storage, pipelines, validation, cli
warehouse/       dbt project: staging, marts and data tests
tests/           unit, integration and sample data
scripts/         run.sh: load silver, then build gold
docs/            design decisions
```

## Next

- Airflow schedule and a 36-month backfill
- Dashboard of on-time performance by airline and airport
