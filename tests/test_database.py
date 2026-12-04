from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import os
from uuid import uuid4

import pandas as pd
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
import pytest

from src.clean import clean_records
from src.database import load_data
from src.download import read_sources

pytestmark = pytest.mark.integration


@pytest.fixture
def database():
    dsn = os.environ.get("TEST_DATABASE_URL")
    if not dsn:
        pytest.fail("Set TEST_DATABASE_URL to an isolated PostgreSQL database ending in _test")
    schema = "test_" + uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as conn:
        if not conn.execute("SELECT current_database()").fetchone()[0].endswith("_test"):
            pytest.fail("Integration tests require a database whose name ends in _test")
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            yield make_conninfo(dsn, options=f"-c search_path={schema}")
        finally:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.fixture
def batch():
    sources = read_sources()[:1]
    common = dict(month=sources[0]["month"], source_month=sources[0]["month"],
                  value="55.5", unit="percent", metric="otp", method="pdf_chart")
    records = clean_records([
        dict(common, grain="market", metric="cancellation", page=2,
             reference="Overall cancellation rate", method="pdf_text", value="0.55"),
        dict(common, grain="airline", airline="IndiGo", page=6, reference="OTP at Ten Major Airports"),
        dict(common, grain="airport", airport="DEL", page=6, reference="OTP of Ten Major Airports"),
        dict(common, grain="airline_airport", airline="IndiGo", airport="DEL", page=8,
             reference="Airport-wise OTP"),
    ])
    return sources, records


def test_initial_and_repeat_load(database, batch):
    expected = dict(monthly_market_metrics=1, monthly_airline_metrics=1, monthly_airport_metrics=1,
                    monthly_airline_airport_metrics=1, report_sources=1, airlines=1, airports=1)
    assert load_data(database, *batch) == expected
    assert load_data(database, *batch) == expected
    with psycopg.connect(database) as conn:
        row = conn.execute("""
            SELECT m.value, s.filename
            FROM monthly_airline_metrics m JOIN report_sources s USING (month)
            """).fetchone()
        assert row == (Decimal("55.50"), batch[0][0]["filename"])


def test_unchanged_concurrent_loads_remain_unique(database, batch):
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(load_data, database, *batch) for _ in range(2)]
        assert [future.result()["monthly_airline_metrics"] for future in futures] == [1, 1]


def test_duplicate_rolls_back_first_load(database, batch):
    sources, records = batch
    duplicate = pd.concat([records, records.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicate key"):
        load_data(database, sources, duplicate)
    with psycopg.connect(database) as conn:
        assert conn.execute("SELECT to_regclass('report_sources')").fetchone()[0] is None


def test_invalid_late_fact_rolls_back_all_changes(database, batch):
    sources, records = batch
    load_data(database, sources, records)
    sources = [dict(sources[0], filename="replacement.pdf")]
    records.loc[records["grain"].eq("airline"), "value"] = 90
    records.loc[records["grain"].eq("airline_airport"), "value"] = 101
    with pytest.raises(ValueError, match="check constraint"):
        load_data(database, sources, records)
    with psycopg.connect(database) as conn:
        assert conn.execute("SELECT value FROM monthly_airline_metrics").fetchone()[0] == Decimal("55.50")
        assert conn.execute("SELECT filename FROM report_sources").fetchone()[0] == batch[0][0]["filename"]


def test_updated_snapshot_replaces_values_and_removes_stale_rows(database, batch):
    sources, records = batch
    load_data(database, sources, records)
    revised = records.loc[records["grain"].ne("airline_airport")].copy()
    revised.loc[revised["grain"].eq("airline"), "value"] = 74
    counts = load_data(database, sources, revised)
    assert counts["monthly_airline_airport_metrics"] == 0
    with psycopg.connect(database) as conn:
        assert conn.execute("SELECT value FROM monthly_airline_metrics").fetchone()[0] == Decimal("74.00")
