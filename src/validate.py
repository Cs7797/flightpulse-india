import math

import pandas as pd

from src.clean import AIRLINES, AIRPORTS, KEY, OTP_AIRLINES

FILES = {
    "market": "monthly_market_metrics.csv",
    "airline": "monthly_airline_metrics.csv",
    "airport": "monthly_airport_metrics.csv",
    "airline_airport": "monthly_airline_airport_metrics.csv",
}
REFERENCES = {
    ("market", "passengers"): (1, "Passenger Growth, current-year monthly bar", "pdf_chart"),
    ("market", "cancellation"): (2, "Overall cancellation rate", "pdf_text"),
    ("airline", "cancellation"): (2, "Cancellation Rate", "pdf_chart"),
    ("airline", "passengers"): (3, "Market share table, Pax Carried", "pdf_table"),
    ("airline", "market_share"): (3, "Market share table, Market Share", "pdf_table"),
    ("airline", "load_factor"): (17, "Table 1, passenger load factor", "pdf_table"),
    ("airline", "otp"): (6, "OTP at Ten Major Airports", "pdf_chart"),
    ("airport", "otp"): (6, "OTP of Ten Major Airports", "pdf_chart"),
}
PAIR_PAGES = {"Air India Group": 7, "Alliance Air": 7, "SpiceJet": 8, "IndiGo": 8, "Akasa Air": 9}

# Pairs absent from the published charts, including the quarantined August conflict.
SPICE_GAPS = {
    "2026-05": "COK LKO",
    "2026-06": "GAU HYD LKO",
    "2026-07": "GAU HYD LKO MAA",
    "2026-08": "GAU HYD LKO MAA",
    "2026-09": "AMD BLR GAU HYD LKO MAA",
    "2026-10": "AMD GAU HYD MAA",
}
CONFLICT = ("2026-08", "airline_airport", "Alliance Air", "GAU", "otp")


def expected_keys(months):
    keys = set()
    published_gaps = set()
    for month in months:
        for grain, metric in REFERENCES:
            if grain == "market":
                keys.add((month, grain, "", "", metric))
            elif grain == "airline":
                airlines = OTP_AIRLINES if metric == "otp" else set(AIRLINES.values())
                keys.update((month, grain, airline, "", metric) for airline in airlines)
            else:
                keys.update((month, grain, "", code, metric) for code in AIRPORTS)
        for airline in OTP_AIRLINES:
            for airport in AIRPORTS:
                key = (month, "airline_airport", airline, airport, "otp")
                if ((airline == "Alliance Air" and airport == "LKO") or key == CONFLICT
                        or (airline == "SpiceJet" and airport in SPICE_GAPS.get(month, "").split())):
                    published_gaps.add(key)
                else:
                    keys.add(key)
    return keys, published_gaps


def validate_records(data, months):
    data = data.copy()
    months = sorted(months)
    reasons = pd.Series("", index=data.index, dtype="string")

    def flag(mask, reason):
        reasons.loc[mask & reasons.eq("")] = reason

    month_pattern = r"\d{4}-(0[1-9]|1[0-2])"
    flags = {
        "missing_fields": data[["month", "source_month", "grain", "metric", "unit",
                                "reference", "method"]].eq("").any(axis=1)
                          | data[["page", "value"]].isna().any(axis=1),
        "invalid_airline": (data["grain"].isin(["airline", "airline_airport"])
                            != data["airline"].ne("")) | (
                                data["airline"].ne("") & ~data["airline"].isin(AIRLINES.values())),
        "invalid_airport": (data["grain"].isin(["airport", "airline_airport"])
                            != data["airport"].ne("")) | (
                                data["airport"].ne("") & ~data["airport"].isin(AIRPORTS)),
        "mismatched_period": (~data["source_month"].isin(months)
                              | ~data["month"].str.fullmatch(month_pattern)
                              | data["month"].gt(data["source_month"])
                              | data["month"].str[:4].ne(data["source_month"].str[:4])
                              | (data["month"].ne(data["source_month"])
                                 & data["method"].ne("pdf_table"))),
        "invalid_unit": data["unit"].ne(data["metric"].map(
            lambda metric: "lakh_passengers" if metric == "passengers" else "percent")),
        "invalid_value": (~data["value"].map(lambda v: pd.notna(v) and math.isfinite(v))
                          | data["value"].lt(0)
                          | (data["unit"].eq("percent") & data["value"].gt(100))),
    }
    for reason, mask in flags.items():
        flag(mask, reason)

    for index, row in data.loc[reasons.eq("")].iterrows():
        reference = REFERENCES.get((row.grain, row.metric))
        if row.grain == "airline_airport" and row.metric == "otp":
            reference = (PAIR_PAGES.get(row.airline), "Airport-wise OTP", "pdf_chart")
        if reference != (row.page, row.reference, row.method):
            reasons.loc[index] = "invalid_source_reference"
        elif row.metric == "otp" and row.airline and row.airline not in OTP_AIRLINES:
            reasons.loc[index] = "unexpected_otp_airline"

    duplicates = data.duplicated(KEY + ["source_month"], keep=False)
    flag(duplicates, "duplicate_key")
    current = data["month"].eq(data["source_month"])
    accepted = data.loc[reasons.eq("") & current].sort_values(KEY)
    repeats = data.loc[reasons.eq("") & ~current].sort_values(KEY + ["source_month"])
    rejected = data.loc[reasons.ne("")].assign(reason=reasons)
    reviewed = rejected.loc[rejected[KEY].apply(tuple, axis=1).isin([CONFLICT])]
    reviewed_conflict = (len(reviewed) == 2 and set(reviewed["value"]) == {63.5, 92.0}
                         and reviewed["reason"].eq("duplicate_key").all()
                         and reviewed["source_month"].eq("2026-08").all())

    expected, known_gaps = expected_keys(months)
    actual = set(accepted[KEY].itertuples(index=False, name=None))
    covered = sorted(accepted["month"].unique().tolist())
    absent = sorted(expected - actual)
    unexpected = sorted(actual - expected)
    expected_months = pd.period_range(months[0], months[-1], freq="M").astype(str) if months else []
    missing_months = sorted(set(expected_months) - set(covered))
    quality = dict(
        source_records=len(data),
        current_source_records=int(current.sum()),
        historical_records_audited=len(repeats),
        accepted_records=len(accepted),
        rejected_records=len(rejected),
        duplicate_records=int(duplicates.sum()),
        missing_field_records=int(flags["missing_fields"].sum()),
        months=covered,
        missing_months=missing_months,
        published_airline_airport_gaps=len(known_gaps - {CONFLICT}),
        quarantined_airline_airport_gaps=int(reviewed_conflict),
        unexplained_gaps=absent,
        unexpected_keys=unexpected,
        unexplained_rejections=len(rejected) - (2 if reviewed_conflict else 0),
        report_counts=accepted.groupby("grain").size().to_dict(),
    )
    return accepted, repeats, rejected, quality


def find_revisions(accepted, repeats):
    original = accepted[KEY + ["source_month", "value", "page"]]
    matches = repeats.merge(original, on=KEY, suffixes=("_later", "_original"), validate="many_to_one")
    return matches.loc[matches["value_later"].ne(matches["value_original"])]
