from hashlib import sha256

import pytest

from src.download import download_report, read_sources, ROOT
from src.extract import chart_rows, extract_report, OTP_AXIS


def test_manifest_has_six_ordered_sources():
    sources = read_sources()
    assert [source["month"] for source in sources] == [f"2026-{m:02}" for m in range(5, 11)]


def test_download_reuses_verified_cache(tmp_path, monkeypatch):
    content = b"cached content"
    path = tmp_path / "2026-09.pdf"
    path.write_bytes(content)

    def fail(*args, **kwargs):
        pytest.fail("Valid cache caused a download")

    monkeypatch.setattr("src.download.urlopen", fail)
    assert download_report({"month": "2026-09", "sha256": sha256(content).hexdigest()}, tmp_path) == path


def test_chart_preserves_zero_and_checks_pairing():
    text = "0.0\n98.0\n0\n20 40 60 80 100 120\nBOM\nDEL\nOTP (%)\nAkasa Air"
    rows = list(chart_rows(text, OTP_AXIS, "OTP (%)"))
    assert rows == [([("BOM", "0.0"), ("DEL", "98.0")], ["", "Akasa Air"])]
    with pytest.raises(ValueError, match="Unpaired"):
        list(chart_rows(text.replace("DEL\n", ""), OTP_AXIS, "OTP (%)"))


def test_official_september_values():
    source = next(s for s in read_sources() if s["month"] == "2026-09")
    path = download_report(source, ROOT / "data/cache")
    rows = extract_report(path, source)
    values = {(r["grain"], r["airline"], r["airport"], r["metric"]): r["value"]
              for r in rows if r["month"] == source["month"]}
    assert values["market", "", "", "passengers"] == "118.23"
    assert values["market", "", "", "cancellation"] == "1.15"
    assert values["airline", "Indigo", "", "otp"] == "91.1"
    assert values["airline", "Spice Jet", "", "market_share"] == "0.6"
    assert values["airport", "", "MAA", "otp"] == "95.3"
    assert values["airline_airport", "Akasa Air", "COK", "otp"] == "98.1"
