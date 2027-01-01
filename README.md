# FlightOps Lakehouse

Which US airlines and airports miss their on-time targets, and why? This pipeline loads public flight records from the US Bureau of Transportation Statistics (BTS) into a tested star schema.

Measured on 36 months of real data; see [Results](#results).

```
BTS monthly zip -> raw CSV -> PySpark: clean, check, dedupe -> Iceberg silver tables -> dbt star schema (DuckDB) -> Power BI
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

## Schedule it with Airflow

```
docker compose up -d --build airflow
docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
```

Open http://localhost:8080, sign in as `admin` with that password, and unpause `flightops_monthly`. It runs `download -> load_silver -> build_gold` on the 1st of each month. Unpausing also starts the most recent scheduled run straight away.

BTS publishes about two months late, so each run loads the month three months earlier. To load or reload history, backfill by run date. This loads January to March 2025:

```
docker compose exec airflow airflow backfill create --dag-id flightops_monthly --from-date 2025-04-01 --to-date 2025-06-02 --max-active-runs 1 --reprocess-behavior completed
```

This setup is for local use: one machine, SQLite metadata and one run at a time.

## Dashboard

![Power BI report of US flight punctuality in 2025](dashboard/overview.png)

In 2025, 76.3% of flights were on time, down from 77.9% in 2024. Late-arriving aircraft caused 39.2% of delay minutes, and extreme weather 6.4%.

To refresh the data, run the command below, then open `dashboard/FlightOps.pbip` in Power BI Desktop. See [dashboard/README.md](dashboard/README.md) for setup and how to read the figures.

```
docker compose run --rm app flightops export
```

## Results

Measured on January 2023-December 2025, using Iceberg tables.

| Measure | Result |
|---|---|
| Flight records loaded | 20,928,576 of 20,928,579 raw rows (3 rejected) |
| Full reload of 36 months, median of 3 | 328.43 s |
| Newest month only, median of 3 | 16.87 s (94.9% less) |
| Largest gap from official monthly on-time % | 0.00 percentage points over 36 months |

- **Timings:** they cover the Spark load into silver, not the dbt build. Full reloads ranged from 317.8 to 340.7 s and incremental loads from 16.4 to 18.3 s. Every run is in `results/benchmark.json`. Machine: Intel i7-13650HX, with 8 GB of memory for Docker. The saving depends on how many months are loaded: with 6 months it was 67.7%.
- **Accuracy:** official figures come from the [BTS monthly on-time table](https://www.transtats.bts.gov/HomeDrillChart_Month.asp?Sel_Year=2025&Arr_Del=1). BTS also publishes the raw files, so a match shows that the pipeline keeps and counts flights correctly. It isn't an independent check of the source data.
- **Airport history:** 164 of 362 airports have more than one version. Their code, city and state stayed the same, and most of the new IDs first appear on 1 July 2025.

## Project layout

```
src/flightops/   ingestion, transform, storage, pipelines, validation, export, cli
warehouse/       dbt project: seeds, staging, marts and data tests
tests/           unit, integration and sample data
scripts/         run.sh: load silver, then build gold
orchestration/   Airflow DAG and its tests
dashboard/       Power BI project and screenshot
docs/            design decisions
```
