"""Read and write silver tables, as Iceberg or plain Parquet."""

import shutil
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.utils import AnalysisException

from flightops import config


def _path(table: str) -> str:
    return str(config.LAKE / "parquet" / "silver" / table)


def exists(spark: SparkSession, table: str) -> bool:
    if config.TABLE_FORMAT == "iceberg":
        return spark.catalog.tableExists(f"lake.silver.{table}")
    try:
        spark.read.parquet(_path(table))
        return True
    except AnalysisException:
        return False


def read(spark: SparkSession, table: str) -> DataFrame:
    if config.TABLE_FORMAT == "iceberg":
        return spark.table(f"lake.silver.{table}")
    return spark.read.parquet(_path(table))


def replace_all(df: DataFrame, table: str) -> None:
    """Full reload: throw the table away and rebuild it."""
    df = df.repartition("year", "month")
    if config.TABLE_FORMAT == "iceberg":
        df.sparkSession.sql("CREATE NAMESPACE IF NOT EXISTS lake.silver")
        df.writeTo(f"lake.silver.{table}").using("iceberg").partitionedBy("year", "month").createOrReplace()
    else:
        df.write.mode("overwrite").option("partitionOverwriteMode", "static").partitionBy(
            "year", "month"
        ).parquet(_path(table))


def replace_months(df: DataFrame, table: str, months: list[tuple[int, int]]) -> None:
    """Incremental load: swap only the given months, so reruns never add duplicates."""
    if not exists(df.sparkSession, table):
        replace_all(df, table)
        return
    df = df.repartition("year", "month")
    if config.TABLE_FORMAT == "iceberg":
        cond = F.lit(False)
        for y, m in months:
            cond = cond | ((F.col("year") == y) & (F.col("month") == m))
        # Also clears a month whose rerun has no rows, e.g. an emptied quarantine.
        df.writeTo(f"lake.silver.{table}").overwrite(cond)
    else:
        df.write.mode("overwrite").partitionBy("year", "month").parquet(_path(table))
        written = {(r.year, r.month) for r in df.select("year", "month").distinct().collect()}
        for y, m in set(months) - written:
            shutil.rmtree(Path(_path(table)) / f"year={y}" / f"month={m}", ignore_errors=True)
