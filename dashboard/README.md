# Power BI report

One page that answers: which US airlines and airports miss their on-time targets, and why?

![Power BI report for 2025](overview.png)

## Open it

You need Power BI Desktop on Windows.

1. Export the data: `docker compose run --rm app flightops export`. This writes five Parquet files to `dashboard/data`.
2. Open `FlightOps.pbip`.
3. If the repo isn't in `D:\Claude\flightops-lakehouse`, go to **Transform data > Edit parameters** and set `DataFolder` to the full path of your `dashboard\data` folder.
4. Select **Refresh**.

The report is saved as a Power BI project, so the model, measures and page layout are text files that can be reviewed in a pull request. Measures are in `FlightOps.SemanticModel/definition/tables`.

## Model

`on_time` and `delay_causes` are separate fact tables that share the `months`, `airlines` and `airports` dimensions. One flight can have several delay causes, so putting causes in `on_time` would count flights more than once.

## Check it

With 2025 and all airlines selected, the report shows the same figures as a separate DuckDB query on the exported files:

| Visual | Figure |
|---|---|
| On time | 76.3% (2024: 77.9%, 2023: 78.2%) |
| Change on last year | -1.6 percentage points |
| Scheduled flights | 7,001,618 |
| Cancelled | 1.5% |
| Months | Highest September 82.8%, lowest July 69.0% |
| Airlines | Highest Hawaiian 81.9%, lowest PSA 69.0% |
| Causes | Late aircraft 39.2%, airline 32.5%, air traffic system 21.9%, extreme weather 6.4%, security 0.1% |
| Airports | Lowest Sanford 68.6%, then Dallas/Fort Worth 69.1% and Washington (DCA) 69.9% |

## Read it correctly

- An airline is the one that operated the flight. SkyWest, PSA, Envoy and Republic fly for larger airlines, and those flights count under the regional airline's name.
- Endeavor Air has no flights under its own code in 2025.
- Airports are where the flight departed. On time still means arriving under 15 minutes late.
- Causes cover only flights that arrived 15 or more minutes late.
- "Busy" means at least 10,000 departures in the current selection.
- Orange bars are below the average of all airlines and airports in the selected year.
- Change on last year is blank for 2023, because 2022 isn't loaded.
- The airline filter doesn't change the airline chart, so you can still compare airlines.
