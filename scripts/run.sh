#!/usr/bin/env bash
# Load new months into silver, then build and test the gold tables.
set -euo pipefail
cd "$(dirname "$0")/.."
export FLIGHTOPS_DATA="$(realpath -m "${FLIGHTOPS_DATA:-data}")"
flightops load "$@"
cd warehouse && dbt build --profiles-dir .
