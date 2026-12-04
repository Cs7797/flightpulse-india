import json
import os
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analysis import VERIFIED, read_facts
from src.clean import AIRPORTS

COLORS = {
    "IndiGo": "#1566a5", "Akasa Air": "#138273", "Air India Group": "#7758a6",
    "Alliance Air": "#b85e16", "SpiceJet": "#b63d61", "FLY91": "#477c45",
    "IndiaOne Air": "#6d6475", "Star Air": "#6e6225", "Airport benchmark": "#425a6d",
}
PALETTE = ["#1566a5", "#138273", "#b85e16", "#7758a6", "#b63d61"]


def month_label(month):
    return date.fromisoformat(month + "-01").strftime("%b %Y")


def show_chart(figure):
    figure.update_layout(height=365, margin=dict(t=12, b=12, l=10, r=12),
                         legend=dict(orientation="h", title=None, y=-0.25))
    st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})


def trend(data, months, label, series=None):
    figure = px.line(data.sort_values("month"), x="month", y="value", color=series, markers=True,
                     color_discrete_map=COLORS, color_discrete_sequence=PALETTE,
                     labels={"month": "Month", "value": label})
    figure.update_traces(connectgaps=False)
    figure.update_yaxes(rangemode="tozero")
    figure.update_xaxes(type="category", categoryorder="array", categoryarray=months,
                        tickvals=months, ticktext=[month_label(month) for month in months], title=None)
    show_chart(figure)


def metric_trend(airlines, metric, months, unit):
    rows = airlines.loc[airlines["metric"].eq(metric)]
    if rows.empty:
        st.info("DGCA did not publish this metric for the selected airlines.")
        return
    trend(rows, months, unit, "airline")


def market_indicators(market, otp, latest):
    period = market.loc[market["month"].eq(latest)].set_index("metric")["value"]
    leaders = otp.loc[otp["month"].eq(latest)].sort_values("value", ascending=False)
    passenger, cancellation, punctuality = st.columns(3, border=True)
    passenger.metric("Domestic passengers", f"{period['passengers']:.2f} lakh")
    cancellation.metric("Domestic cancellation rate", f"{period['cancellation']:.2f}%")
    punctuality.metric("Top reported airline OTP", f"{leaders.iloc[0]['value']:.1f}%")
    names = leaders.loc[leaders["value"].eq(leaders.iloc[0]["value"]), "airline"]
    punctuality.caption(", ".join(names) + " · ten-airport sample")


def reliability_tab(airlines, months):
    left, right = st.columns(2)
    with left:
        st.subheader("On-time departures")
        metric_trend(airlines, "otp", months, "On-time departures (%)")
        st.caption("DGCA covers five airline groups or operators across ten airports. "
                   "A departure more than 15 minutes after schedule counts as delayed.")
    with right:
        st.subheader("Domestic cancellations")
        metric_trend(airlines, "cancellation", months, "Cancelled flights (%)")
        st.caption("Carrier cancellation rates cover the scheduled domestic network.")
    otp = airlines.loc[airlines["metric"].eq("otp")]
    if not otp.empty:
        summary = (otp.groupby("airline")["value"].agg(
            months="count", mean="mean", low="min", high="max"
        ).sort_values("mean", ascending=False).reset_index())
        st.subheader("Punctuality over the selected period")
        st.dataframe(summary, hide_index=True, column_config={
            "airline": "Airline", "months": "Months",
            "mean": st.column_config.NumberColumn("Mean (%)", format="%.2f"),
            "low": st.column_config.NumberColumn("Low (%)", format="%.1f"),
            "high": st.column_config.NumberColumn("High (%)", format="%.1f"),
        })
        st.caption("The mean gives each reported month equal weight.")


def market_tab(market, airlines, months):
    left, right = st.columns(2)
    with left:
        st.subheader("Domestic passenger traffic")
        trend(market.loc[market["metric"].eq("passengers")], months, "Passengers (lakh)")
        st.caption("DGCA market totals from page 1. One lakh equals 100,000 passengers.")
    with right:
        st.subheader("Market share by airline")
        metric_trend(airlines, "market_share", months, "Passenger market share (%)")
        st.caption("Share of scheduled domestic passengers as published by DGCA.")
    st.subheader("Passenger load factor")
    metric_trend(airlines, "load_factor", months, "Passenger load factor (%)")


def airports_tab(airports, pairs, months, selected):
    latest = months[-1]
    overview = airports.loc[airports["month"].eq(latest)].copy()
    overview["name"] = overview["airport"].map(AIRPORTS)
    overview = overview.sort_values("value")
    left, right = st.columns(2)
    with left:
        st.subheader(f"Airport punctuality · {month_label(latest)}")
        figure = px.bar(overview, x="value", y="name", orientation="h", text="value",
                        color_discrete_sequence=[COLORS["IndiGo"]],
                        labels={"name": "Airport", "value": "On-time departures (%)"})
        figure.update_traces(texttemplate="%{x:.1f}%", textposition="outside")
        figure.update_xaxes(range=[0, 108])
        show_chart(figure)
        st.caption("DGCA’s airport benchmarks cover the five airlines named in the report.")
    with right:
        airport = st.selectbox("Compare airlines at an airport", sorted(AIRPORTS),
                               index=sorted(AIRPORTS).index("DEL"),
                               format_func=lambda code: f"{AIRPORTS[code]} ({code})")
        airport_series = airports.loc[airports["airport"].eq(airport)].assign(airline="Airport benchmark")
        shown = pairs.loc[pairs["airport"].eq(airport) & pairs["airline"].isin(selected)]
        grid = pd.MultiIndex.from_product([months, sorted(shown["airline"].unique())],
                                          names=["month", "airline"])
        shown = shown.set_index(["month", "airline"]).reindex(grid).reset_index()
        trend(pd.concat([airport_series, shown], ignore_index=True), months,
              "On-time departures (%)", "airline")
        st.caption("Line gaps indicate unreported or quarantined airline–airport observations.")


def sources_tab(directory, months, quality):
    st.subheader("Reports in the selected period")
    sources = pd.read_csv(directory / "report_sources.csv")
    sources = sources.loc[sources["month"].isin(months), ["month", "filename", "url", "accessed_on"]]
    st.dataframe(sources, hide_index=True, column_config={
        "month": "Month", "filename": "Original document",
        "url": st.column_config.LinkColumn("Official DGCA source", display_text="Open PDF"),
        "accessed_on": "Accessed",
    })
    st.subheader("Dataset validation")
    st.write(f"{quality['accepted_records']} accepted current-month observations across "
             f"{quality['reports']} reports · {quality['rejected_records']} rejected")
    st.write("August 2026 reports two Alliance Air values for Guwahati. "
             "The dataset excludes both and retains them in the rejection log.")
    st.caption("PDF pages 1–3 cover market traffic, cancellations and market share. Page 6 covers OTP "
               "benchmarks, pages 7–9 cover airline–airport OTP and page 17 covers load factor. "
               "Air India Group includes Air India and Air India Express.")


def main():
    st.set_page_config(page_title="FlightPulse India", page_icon="✈", layout="wide")
    directory = Path(os.environ.get("FLIGHTPULSE_DATA_DIR", VERIFIED))
    try:
        files = {grain: read_facts(directory, grain) for grain in ("market", "airline", "airport", "airline_airport")}
        quality = json.loads((directory / "quality.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        st.error("No validated dataset found. Run python -m src.pipeline or select data/verified.")
        st.stop()

    st.title("FlightPulse India")
    st.markdown("Airline reliability and market intelligence for scheduled domestic flights in India.")
    all_months = sorted(files["market"]["month"].unique())
    all_carriers = sorted(files["airline"]["airline"].unique())
    with st.sidebar:
        st.header("Filters")
        first, last = st.select_slider("Reporting period", options=all_months,
                                       value=(all_months[0], all_months[-1]), format_func=month_label)
        selected = st.multiselect("Airlines", options=all_carriers,
                                  default=[name for name in COLORS if name in all_carriers][:5])
        st.caption("Airline filters apply to carrier charts. Market and airport benchmarks retain their published scope.")

    months = [month for month in all_months if first <= month <= last]
    data = {grain: facts.loc[facts["month"].isin(months)] for grain, facts in files.items()}
    airlines = data["airline"]
    scoped = airlines.loc[airlines["airline"].isin(selected)]
    st.subheader(f"Market snapshot · {month_label(last)}")
    market_indicators(data["market"], airlines.loc[airlines["metric"].eq("otp")], last)

    reliability, market, airports, sources = st.tabs(["Reliability", "Market", "Airports", "Sources & quality"])
    with reliability:
        reliability_tab(scoped, months)
    with market:
        market_tab(data["market"], scoped, months)
    with airports:
        airports_tab(data["airport"], data["airline_airport"], months, selected)
    with sources:
        sources_tab(directory, months, quality)


if __name__ == "__main__":
    main()
