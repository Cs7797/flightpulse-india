from src.clean import clean_records
from src.validate import find_revisions, validate_records


def cancellation(**changes):
    row = dict(month="2026-05", source_month="2026-05", grain="market", metric="cancellation",
               value="0.55", unit="percent", page=2, reference="Overall cancellation rate",
               method="pdf_text")
    return {**row, **changes}


def test_reports_invalid_fields_units_period_values_and_airlines():
    cases = [
        ({"reference": ""}, "missing_fields"),
        ({"unit": "lakh_passengers"}, "invalid_unit"),
        ({"source_month": "2026-04"}, "mismatched_period"),
        ({"value": "101"}, "invalid_value"),
        ({"grain": "airline", "airline": "Air India"}, "invalid_airline"),
        ({"page": 6}, "invalid_source_reference"),
    ]
    for changes, expected in cases:
        _, _, rejected, result = validate_records(clean_records([cancellation(**changes)]), ["2026-05"])
        assert rejected["reason"].item() == expected
        assert result["unexplained_rejections"] == 1


def test_rejects_all_duplicates_and_reports_missing_months():
    _, _, rejected, result = validate_records(clean_records([cancellation()] * 2), ["2026-05", "2026-07"])
    assert rejected["reason"].tolist() == ["duplicate_key", "duplicate_key"]
    assert result["duplicate_records"] == 2
    assert result["missing_months"] == ["2026-05", "2026-06", "2026-07"]
    assert result["unexplained_gaps"]


def test_reports_later_revision_without_overwriting_original():
    original = cancellation(grain="airline", airline="Indigo", metric="passengers",
                            unit="lakh_passengers", value="99.91", page=3,
                            reference="Market share table, Pax Carried", method="pdf_table")
    later = dict(original, source_month="2026-06", value="99.90")
    accepted, repeats, _, _ = validate_records(clean_records([original, later]), ["2026-05", "2026-06"])
    differences = find_revisions(accepted, repeats)
    assert differences["value_original"].item() == 99.91
    assert differences["value_later"].item() == 99.90
