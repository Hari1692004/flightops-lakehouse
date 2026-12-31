"""Raw -> silver rules. Pure DataFrame functions, so they are easy to test."""

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

# source column -> (silver name, type)
COLUMNS = {
    "FlightDate": ("flight_date", "date"),
    "Reporting_Airline": ("airline_code", "string"),
    "Tail_Number": ("tail_number", "string"),
    "Flight_Number_Reporting_Airline": ("flight_number", "string"),
    "OriginAirportID": ("origin_airport_id", "int"),
    "OriginAirportSeqID": ("origin_airport_seq_id", "int"),
    "Origin": ("origin", "string"),
    "OriginCityName": ("origin_city", "string"),
    "OriginState": ("origin_state", "string"),
    "DestAirportID": ("dest_airport_id", "int"),
    "DestAirportSeqID": ("dest_airport_seq_id", "int"),
    "Dest": ("dest", "string"),
    "DestCityName": ("dest_city", "string"),
    "DestState": ("dest_state", "string"),
    "CRSDepTime": ("scheduled_dep_time", "string"),
    "DepDelay": ("dep_delay_min", "double"),
    "ArrDelay": ("arr_delay_min", "double"),
    "ArrDel15": ("arr_del15", "double"),
    "Cancelled": ("cancelled", "double"),
    "CancellationCode": ("cancellation_code", "string"),
    "Diverted": ("diverted", "double"),
    "Distance": ("distance_miles", "double"),
    "CarrierDelay": ("carrier_delay_min", "double"),
    "WeatherDelay": ("weather_delay_min", "double"),
    "NASDelay": ("nas_delay_min", "double"),
    "SecurityDelay": ("security_delay_min", "double"),
    "LateAircraftDelay": ("late_aircraft_delay_min", "double"),
}
KEY = ["flight_date", "airline_code", "flight_number", "origin", "dest", "scheduled_dep_time"]


def standardize(raw: DataFrame) -> DataFrame:
    """Pick, rename and cast columns. A renamed source column fails loudly."""
    missing = sorted(set(COLUMNS) - set(raw.columns))
    if missing:
        raise ValueError(f"Source schema changed, missing columns: {missing}")
    df = raw.select(
        *[
            F.expr(f"try_cast(nullif(trim(`{src}`), '') as {typ})").alias(name)
            for src, (name, typ) in COLUMNS.items()
        ],
        F.col("year").cast("int").alias("year"),
        F.col("month").cast("int").alias("month"),
    )
    return (
        df.withColumn("cancelled", F.col("cancelled") == 1)
        .withColumn("diverted", F.col("diverted") == 1)
        .withColumn("flight_key", F.sha2(F.concat_ws("|", *KEY), 256))
    )


def classify(df: DataFrame) -> DataFrame:
    """Label every row 'valid', 'duplicate' or with the reason it was rejected."""
    missing_key = F.lit(False)
    for c in KEY + ["origin_airport_seq_id", "dest_airport_seq_id"]:
        missing_key = missing_key | F.col(c).isNull()
    in_partition = (F.year("flight_date") == F.col("year")) & (F.month("flight_date") == F.col("month"))
    completed = ~F.col("cancelled") & ~F.col("diverted")
    reason = (
        F.when(missing_key, "missing_key_field")
        .when(~in_partition, "date_outside_file_month")
        .when(F.col("cancelled").isNull() | F.col("diverted").isNull(), "missing_status")
        .when(completed & F.col("arr_del15").isNull(), "missing_arrival_result")
        .when(F.col("distance_miles") <= 0, "invalid_distance")
        .otherwise("valid")
    )
    df = df.withColumn("status", reason)
    # Ordering by a hash of the whole row makes the surviving copy repeatable.
    content = F.xxhash64(*[c for c in df.columns if c != "status"])
    w = Window.partitionBy("year", "month", "status", "flight_key").orderBy(content)
    return (
        df.withColumn("_n", F.row_number().over(w))
        .withColumn(
            "status",
            F.when((F.col("status") == "valid") & (F.col("_n") > 1), "duplicate").otherwise(F.col("status")),
        )
        .drop("_n")
    )


def with_on_time(df: DataFrame) -> DataFrame:
    """Official definition: arrived under 15 minutes late.
    Cancelled and diverted flights count as not on time."""
    return df.withColumn(
        "is_on_time",
        F.when(F.col("cancelled") | F.col("diverted"), False).otherwise(F.col("arr_del15") == 0),
    )
