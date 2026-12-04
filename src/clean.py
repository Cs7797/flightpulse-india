import pandas as pd

AIRLINES = {
    "allianceair": "Alliance Air",
    "airindiagroup": "Air India Group",
    "akasaair": "Akasa Air",
    "indigo": "IndiGo",
    "spicejet": "SpiceJet",
    "fly91": "FLY91",
    "indiaoneair": "IndiaOne Air",
    "starair": "Star Air",
}
AIRPORTS = {
    "AMD": "Ahmedabad", "BLR": "Bengaluru", "BOM": "Mumbai", "CCU": "Kolkata",
    "COK": "Kochi", "DEL": "Delhi", "GAU": "Guwahati", "HYD": "Hyderabad",
    "LKO": "Lucknow", "MAA": "Chennai",
}
OTP_AIRLINES = {"Alliance Air", "Air India Group", "Akasa Air", "IndiGo", "SpiceJet"}
KEY = ["month", "grain", "airline", "airport", "metric"]
COLUMNS = KEY + ["source_month", "value", "unit", "page", "reference", "method"]
DEFINITIONS = {
    "passengers": "Published passengers carried in the reporting month, in lakh (100,000).",
    "market_share": "Published share of scheduled domestic passengers, in percent.",
    "cancellation": "Published share of scheduled domestic flights cancelled, in percent.",
    "load_factor": "Published passenger load factor, in percent of seats filled.",
    "otp": "Published departure punctuality, in percent. DGCA classifies departures "
           "more than 15 minutes after schedule as delayed.",
}
AIRPORT_ALIASES = {
    **{name.lower(): code for code, name in AIRPORTS.items()},
    "bangalore": "BLR",
    "cochin": "COK",
}


def clean_records(records):
    data = pd.DataFrame.from_records(records, columns=COLUMNS)
    for column in COLUMNS:
        data[column] = data[column].astype("string").str.strip().fillna("")
    airline = data["airline"].str.lower().str.replace(r"[\s-]+", "", regex=True)
    data["airline"] = airline.map(AIRLINES).fillna(data["airline"])
    airport = data["airport"].str.lower().map(AIRPORT_ALIASES)
    data["airport"] = airport.fillna(data["airport"].str.upper())
    data["metric"] = data["metric"].str.lower()
    data["unit"] = data["unit"].str.lower()
    data["value"] = pd.to_numeric(data["value"].str.removesuffix("%").str.strip(), errors="coerce")
    data["page"] = pd.to_numeric(data["page"], errors="coerce")
    return data
