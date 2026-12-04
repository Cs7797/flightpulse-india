from calendar import month_abbr, month_name
from datetime import date
import re

import pymupdf

NUMBER = r"\d+\.\d+"
OTP_AXIS = r"0\s+20\s+40\s+60\s+80\s+100(?:\s+120)?"
CANCEL_AXIS = r"\s+".join(f"{n:.2f}" for n in range(0, 101, 10))
MARKET_HEADER = "Alliance Air Air India Group Akasa Air Indigo Spice Jet Fly91 Indiaone Air Star Air"
AIRLINE_COLUMNS = (
    "Alliance Air", "Air India Group", "Akasa Air", "Indigo",
    "Spice Jet", "Fly91", "Indiaone Air", "Star Air",
)
OTP_SCOPE = ("for ten major airports viz. Bangalore, Delhi, Hyderabad, Mumbai, Chennai, Kolkata, "
             "Ahmedabad, Cochin, Guwahati and Lucknow.")


def capture(pattern, text, description):
    match = re.search(pattern, text, re.MULTILINE)
    if not match:
        raise ValueError(f"Could not read {description}")
    return match


def compact(text):
    return " ".join(text.split())


def chart_rows(text, axis, caption):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    text = "\n".join(lines)
    pattern = rf"^((?:{NUMBER}\n)+){axis}\n((?:[a-zA-Z][a-zA-Z0-9 ]*\n)+){re.escape(caption)}$"
    for match in re.finditer(pattern, text, re.MULTILINE):
        values, labels = [block.splitlines() for block in match.groups()]
        if len(values) != len(labels):
            raise ValueError(f"Unpaired values in {caption} chart")
        yield list(zip(labels, values)), text[match.end():].splitlines()


def extract_report(path, source):
    with pymupdf.open(path) as doc:
        pages = [page.get_text() for page in doc]
    if len(pages) != 18:
        raise ValueError("Expected the reviewed 18-page DGCA layout")

    month = source["month"]
    period = date.fromisoformat(month + "-01")
    year = period.year
    name = f"{month_name[period.month]} {year}"
    intro = compact(pages[0])
    capture(rf"analysed for the month of {name}\.", intro, "reporting period")
    capture(r"Air India Group includes Air India & Air India Express", intro, "Air India Group members")
    capture(re.escape(OTP_SCOPE), compact(pages[5]), "ten-airport OTP definition")
    capture(r"delay of more than 15 minutes from the scheduled departure time",
            compact(pages[8]), "OTP cutoff")

    rows = []

    def add(grain, metric, value, page, reference, method, airline="", airport="", observed=month):
        unit = "lakh_passengers" if metric == "passengers" else "percent"
        rows.append(dict(month=observed, source_month=month, grain=grain, airline=airline,
                         airport=airport, metric=metric, value=value, unit=unit,
                         page=page, reference=reference, method=method))

    bars = capture(rf"Air India Express ({NUMBER}) ({NUMBER}) ({NUMBER}) ({NUMBER}) 0\.00 "
                   rf".*? YoY MoM Pax Carried \(in Lakhs\) {year-1} {year}",
                   intro, "Passenger Growth chart")
    add("market", "passengers", bars[4], 1, "Passenger Growth, current-year monthly bar", "pdf_chart")
    rate = capture(rf"for the month of {name} has been ({NUMBER})\s*%",
                   compact(pages[1]), "overall cancellation")
    add("market", "cancellation", rate[1], 2, "Overall cancellation rate", "pdf_text")
    cancellations = list(chart_rows(pages[1], CANCEL_AXIS, "Cancellation Rate (%)"))
    if len(cancellations) != 1:
        raise ValueError("Expected one airline cancellation chart")
    for airline, value in cancellations[0][0]:
        add("airline", "cancellation", value, 2, "Cancellation Rate", "pdf_chart", airline=airline)

    for page, title, grain in [(5, "OTP at Ten Major Airports", "airline"),
                               (5, "OTP of Ten Major Airports", "airport")]:
        charts = [(rows, suffix) for rows, suffix in chart_rows(pages[page], OTP_AXIS, "OTP (%)")
                  if suffix[1:2] == [title]]
        if len(charts) != 1:
            raise ValueError(f"Expected chart: {title}")
        for label, value in charts[0][0]:
            airline, airport = (label, "") if grain == "airline" else ("", label)
            add(grain, "otp", value, page + 1, title, "pdf_chart", airline, airport)

    for page, count in [(6, 2), (7, 2), (8, 1)]:
        charts = list(chart_rows(pages[page], OTP_AXIS, "OTP (%)"))
        if len(charts) != count:
            raise ValueError(f"Unexpected number of OTP charts on page {page + 1}")
        for airports, suffix in charts:
            airline = suffix[1]
            for airport, value in airports:
                add("airline_airport", "otp", value, page + 1, "Airport-wise OTP",
                    "pdf_chart", airline, airport)

    market_table = compact(pages[2])
    capture(rf"MARKET SHARE OF SCHEDULED DOMESTIC AIRLINES \(YEAR {year}\) Month "
            rf"Passengers Carried \(in Lakhs\)/Market Share \(%\) {MARKET_HEADER} Jan ",
            market_table, "market table header")
    load_table = compact(pages[16])
    capture(rf"MONTH-WISE SEAT FACTOR OF SCHEDULED OPERATORS IN {year} "
            rf"\(PASSENGER LOAD FACTOR IN PERCENTAGE\) Month "
            rf"{MARKET_HEADER} Jan ", load_table, "load factor header")

    for m in range(1, period.month + 1):
        observed = f"{year}-{m:02}"
        label = month_abbr[m]
        market = capture(rf"\b{label} Pax Carried ((?:{NUMBER} ){{8}})"
                         rf"Market Share ((?:{NUMBER} ){{8}})(?!\d)", market_table, f"{label} market table")
        load = capture(rf"\b{label} ((?:{NUMBER} ){{8}})(?!\d)", load_table, f"{label} load factor")
        for metric, values, page, reference in [
            ("passengers", market[1], 3, "Market share table, Pax Carried"),
            ("market_share", market[2], 3, "Market share table, Market Share"),
            ("load_factor", load[1], 17, "Table 1, passenger load factor"),
        ]:
            for airline, value in zip(AIRLINE_COLUMNS, values.split()):
                add("airline", metric, value, page, reference, "pdf_table",
                    airline=airline, observed=observed)
    return rows
