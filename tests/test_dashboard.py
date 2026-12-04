from streamlit.testing.v1 import AppTest

from src.download import ROOT


def test_dashboard_renders_snapshot_and_updates_filters():
    app = AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "FlightPulse India"
    assert app.metric[0].value == "132.96 lakh"
    assert app.metric[1].value == "0.84%"
    assert len(app.get("plotly_chart")) == 7
    app.select_slider[0].set_value(("2026-05", "2026-09"))
    app.multiselect[0].set_value(["SpiceJet"])
    app.selectbox[0].set_value("GAU")
    app.run()
    assert not app.exception
    assert app.metric[0].value == "118.23 lakh"
    assert app.metric[1].value == "1.15%"
    app.multiselect[0].set_value([]).run()
    assert not app.exception
    assert len(app.info) == 4
