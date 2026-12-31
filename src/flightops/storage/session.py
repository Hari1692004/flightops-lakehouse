"""Spark session, configured for Iceberg or plain Parquet."""

from pyspark.sql import SparkSession

from flightops import config

ICEBERG_PACKAGE = "org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.7.1"


def spark_session() -> SparkSession:
    b = (
        SparkSession.builder.appName("flightops")
        .master("local[*]")
        .config("spark.driver.memory", config.DRIVER_MEMORY)
        # Small enough pieces for a 36-month load; Spark merges them for small loads.
        .config("spark.sql.shuffle.partitions", "64")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.sources.partitionOverwriteMode", "dynamic")
        .config("spark.ui.showConsoleProgress", "false")
    )
    if config.TABLE_FORMAT == "iceberg":
        b = (
            b.config("spark.jars.packages", ICEBERG_PACKAGE)
            .config(
                "spark.sql.extensions",
                "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions",
            )
            .config("spark.sql.catalog.lake", "org.apache.iceberg.spark.SparkCatalog")
            .config("spark.sql.catalog.lake.type", "hadoop")
            .config("spark.sql.catalog.lake.warehouse", str(config.LAKE / "iceberg"))
        )
    spark = b.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark
