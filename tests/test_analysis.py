import pandas as pd
import pytest

from src.analysis import monthly_changes, summarize, VERIFIED


def test_adjacent_change_differs_from_relative_growth_and_preserves_gaps():
    values = pd.Series([20.0, 30.0, 40.0], index=["2026-05", "2026-06", "2026-08"])
    absolute = monthly_changes(values)
    relative = monthly_changes(values, relative=True)
    assert absolute.iloc[1] == 10
    assert relative.iloc[1] == 50
    assert pd.isna(absolute.iloc[2])


def test_real_analysis_agrees_with_verified_sql_findings():
    result = summarize(VERIFIED)
    assert len(result["months"]) == 6
    assert result["airline_otp"]["IndiGo"]["mean_pct"] == pytest.approx(88.75)
    assert result["airline_otp"]["IndiGo"]["first_place_months"] == 6
    assert result["market"]["2026-10"]["cancellation_change_pp"] == pytest.approx(-0.31)
    assert result["largest_otp_change"]["change_pp"] == pytest.approx(-18.30)
    assert result["latest_airport_otp_pct"]["MAA"] == pytest.approx(96.2)
