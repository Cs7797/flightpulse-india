import pandas as pd

from src.clean import clean_records


def test_standardizes_published_labels_and_keeps_percent_scale():
    data = clean_records([{"airline": " Spice Jet ", "airport": " Bangalore ",
                           "value": "89.5 %", "page": "6", "metric": "OTP", "unit": "Percent"}])
    assert data.loc[0, ["airline", "airport", "value", "page", "metric", "unit"]].tolist() == [
        "SpiceJet", "BLR", 89.5, 6, "otp", "percent"
    ]


def test_preserves_unknown_labels_and_missing_values_for_validation():
    data = clean_records([{"airline": "Air India", "airport": "foo", "value": "-"}])
    assert data.loc[0, "airline"] == "Air India"
    assert data.loc[0, "airport"] == "FOO"
    assert pd.isna(data.loc[0, "value"])
