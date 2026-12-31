import pytest

from flightops.transform.flights import COLUMNS, classify, standardize, with_on_time

ROW = dict.fromkeys(COLUMNS, "") | {
    "FlightDate": "2025-01-05",
    "Reporting_Airline": "AA",
    "Flight_Number_Reporting_Airline": "1",
    "OriginAirportID": "12478",
    "OriginAirportSeqID": "1247805",
    "Origin": "JFK",
    "DestAirportID": "12892",
    "DestAirportSeqID": "1289205",
    "Dest": "LAX",
    "CRSDepTime": "0915",
    "ArrDel15": "0.00",
    "Cancelled": "0.00",
    "Diverted": "0.00",
    "Distance": "2475.00",
}


def label(spark, *changes):
    rows = [ROW | c | {"year": 2025, "month": 1} for c in changes]
    return classify(standardize(spark.createDataFrame(rows)))


@pytest.mark.parametrize(
    ("change", "status"),
    [
        ({}, "valid"),
        ({"Origin": " "}, "missing_key_field"),
        ({"FlightDate": "not a date"}, "missing_key_field"),
        ({"FlightDate": "2025-02-01"}, "date_outside_file_month"),
        ({"Cancelled": ""}, "missing_status"),
        ({"ArrDel15": ""}, "missing_arrival_result"),
        ({"ArrDel15": "", "Cancelled": "1.00"}, "valid"),
        ({"Distance": "0"}, "invalid_distance"),
    ],
)
def test_status(spark, change, status):
    assert label(spark, change).first()["status"] == status


def test_one_copy_of_a_duplicate_survives(spark):
    found = sorted(r["status"] for r in label(spark, {}, {}).collect())
    assert found == ["duplicate", "valid"]


@pytest.mark.parametrize(
    ("change", "on_time"),
    [
        ({}, True),
        ({"ArrDel15": "1.00"}, False),
        ({"ArrDel15": "", "Cancelled": "1.00"}, False),
        ({"ArrDel15": "", "Diverted": "1.00"}, False),
    ],
)
def test_on_time_rule(spark, change, on_time):
    assert with_on_time(label(spark, change)).first()["is_on_time"] is on_time


def test_missing_source_column_fails(spark):
    row = {k: v for k, v in ROW.items() if k != "ArrDel15"} | {"year": 2025, "month": 1}
    with pytest.raises(ValueError, match="ArrDel15"):
        standardize(spark.createDataFrame([row]))
