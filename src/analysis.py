import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from src.download import ROOT
from src.validate import FILES

VERIFIED = ROOT / "data/verified"


def read_facts(directory, grain):
    return pd.read_csv(directory / FILES[grain], dtype={"month": "string"})


def monthly_changes(values, relative=False):
    values = values.sort_index()
    months = pd.PeriodIndex(values.index, freq="M")
    consecutive = np.r_[False, np.diff(months.asi8) == 1]
    if relative:
        previous = values.shift().replace(0, np.nan)
        change = 100 * (values / previous - 1)
    else:
        change = values.diff()
    change.loc[~consecutive] = np.nan
    return change


def summarize(directory):
    market = read_facts(directory, "market").pivot(index="month", columns="metric", values="value").sort_index()
    airlines = read_facts(directory, "airline")
    airports = read_facts(directory, "airport")
    otp = airlines.loc[airlines["metric"].eq("otp")].pivot(index="month", columns="airline", values="value")
    cancellations = airlines.loc[airlines["metric"].eq("cancellation")].pivot(
        index="month", columns="airline", values="value"
    )
    share = airlines.loc[airlines["metric"].eq("market_share")].pivot(index="month", columns="airline", values="value")

    stats = otp.agg(["count", "mean", "median", "std", "min", "max"]).T
    stats = stats.rename(columns={"count": "months", "mean": "mean_pct", "median": "median_pct",
                                  "std": "sd_pp", "min": "min_pct", "max": "max_pct"})
    stats["range_pp"] = stats["max_pct"] - stats["min_pct"]
    stats["first_place_months"] = otp.rank(axis=1, method="min", ascending=False).eq(1).sum()
    for airline in stats.index:
        paired = pd.concat([otp[airline], cancellations[airline]], axis=1).dropna()
        stats.loc[airline, "paired_months"] = len(paired)
        stats.loc[airline, "spearman_rho"] = (
            spearmanr(paired.iloc[:, 0], paired.iloc[:, 1]).statistic
            if len(paired) >= 5 and paired.nunique().gt(1).all() else np.nan
        )

    otp_changes = monthly_changes(otp).stack()
    cancellation_changes = monthly_changes(cancellations).stack()
    market["passengers_mom_pct"] = monthly_changes(market["passengers"], relative=True)
    market["cancellation_change_pp"] = monthly_changes(market["cancellation"])
    airport_latest = airports.loc[airports["month"].eq(market.index[-1])].set_index("airport")["value"]

    def largest_change(changes):
        if changes.empty:
            return None
        month, airline = changes.abs().idxmax()
        return dict(month=month, airline=airline, change_pp=round(float(changes.loc[month, airline]), 2))

    return dict(
        months=market.index.tolist(),
        market=json.loads(market.round(2).to_json(orient="index")),
        airline_otp=json.loads(stats.sort_values("mean_pct", ascending=False).round(2).to_json(orient="index")),
        largest_otp_change=largest_change(otp_changes),
        largest_airline_cancellation_change=largest_change(cancellation_changes),
        monthly_otp_spread_pp=(otp.max(axis=1) - otp.min(axis=1)).round(2).to_dict(),
        share_change_pp=(share.iloc[-1] - share.iloc[0]).round(2).sort_values(ascending=False).to_dict(),
        latest_airport_otp_pct=airport_latest.sort_values(ascending=False).to_dict(),
    )


def main():
    parser = argparse.ArgumentParser(description="Summarize FlightPulse's validated observations.")
    parser.add_argument("--data", type=Path, default=VERIFIED)
    args = parser.parse_args()
    print(json.dumps(summarize(args.data), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
