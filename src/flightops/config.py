"""Paths and settings. Override with environment variables."""

import os
from pathlib import Path

DATA_DIR = Path(os.getenv("FLIGHTOPS_DATA", "data")).resolve()
TABLE_FORMAT = os.getenv("TABLE_FORMAT", "iceberg")  # iceberg | parquet
DRIVER_MEMORY = os.getenv("SPARK_DRIVER_MEMORY", "5g")

RAW = DATA_DIR / "raw"
LAKE = DATA_DIR / "lake"
RUN_LOG = DATA_DIR / "runs.jsonl"

if TABLE_FORMAT not in ("iceberg", "parquet"):
    raise ValueError(f"TABLE_FORMAT must be iceberg or parquet, got {TABLE_FORMAT!r}")
