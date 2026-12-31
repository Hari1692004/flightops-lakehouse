# Design notes

**Why replace whole months instead of a row-level MERGE?** BTS publishes and corrects data one month at a time, so the month is the natural unit. Replacing it is repeatable, and it also removes rows that a corrected file dropped, which a plain upsert would leave behind.

**Why Iceberg?** Each load is one atomic commit, so readers never see a half-loaded month, and older snapshots stay available. With plain Parquet, a job that dies while overwriting can leave a partition incomplete. Flights and quarantine are two tables, so they are two commits: if a run dies between them, rerun that month with `--months`.

**Why quarantine instead of dropping bad rows?** Dropped rows hide problems. Here, raw rows = valid + duplicate + rejected, checked on every run.

**What makes a flight unique?** Date, airline, flight number, origin, destination and scheduled departure time. Flight number alone repeats daily and can cover several legs.

**Why DuckDB for the gold layer?** The marts fit on one machine, and it runs free. The dbt models would need small SQL changes to move to Athena or Redshift.

**Why keep the classified rows on disk?** They are read several times: to count, then to write each table. Caching them in memory worked for 6 months but ran out of memory when loading 30 months at once, because it left Spark no room to sort. Keeping them on disk, with more and smaller shuffle partitions, fixed that and keeps each table's full reload a single commit.

**Limits**
- Airport validity dates are the first dates seen in the loaded data, not official change dates.
- The table is partitioned by year and month, which suits monthly loads and date filters. Queries by airline alone scan every month.
- A full reload gets slower as history grows while an incremental load doesn't, so the time saved depends on how many months are loaded. Always quote both.
