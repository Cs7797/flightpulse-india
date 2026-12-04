import argparse
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import pandas as pd

from src.clean import clean_records
from src.download import ROOT, download_report, read_sources
from src.extract import extract_report
from src.validate import FILES, find_revisions, validate_records


def process_reports(manifest, cache, output, dsn=None):
    start = perf_counter()
    sources = read_sources(manifest)
    records = []
    for source in sources:
        try:
            records.extend(extract_report(download_report(source, cache), source))
        except (OSError, ValueError, RuntimeError) as error:
            raise ValueError(f"{source['month']}: {error}") from error

    data = clean_records(records)
    accepted, repeats, rejected, quality = validate_records(data, [s["month"] for s in sources])
    revisions = find_revisions(accepted, repeats)
    quality.update(reports=len(sources), airlines=accepted["airline"].replace("", pd.NA).nunique(),
                   airports=accepted["airport"].replace("", pd.NA).nunique(),
                   later_table_differences=len(revisions))
    output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records).to_csv(output / "raw_records.csv", index=False)
    rejected.to_csv(output / "rejected_records.csv", index=False)
    revisions.to_csv(output / "source_discrepancies.csv", index=False)
    if any(quality[key] for key in ["unexplained_rejections", "unexplained_gaps",
                                   "unexpected_keys", "missing_months"]):
        (output / "failed_quality.json").write_text(json.dumps(quality, indent=2) + "\n", encoding="utf-8")
        raise ValueError(f"Validation failed. See {output / 'failed_quality.json'}")

    database_counts = None
    if dsn:
        from src.database import load_data
        database_counts = load_data(dsn, sources, accepted)

    for grain, filename in FILES.items():
        rows = accepted.loc[accepted["grain"].eq(grain)].drop(columns="grain")
        unused_keys = {"market": ["airline", "airport"], "airline": ["airport"],
                       "airport": ["airline"], "airline_airport": []}
        rows.drop(columns=unused_keys[grain]).to_csv(output / filename, index=False)
    pd.DataFrame(sources).to_csv(output / "report_sources.csv", index=False)
    (output / "quality.json").write_text(json.dumps(quality, indent=2) + "\n", encoding="utf-8")
    (output / "failed_quality.json").unlink(missing_ok=True)
    return {**quality, "database_counts": database_counts, "elapsed_seconds": round(perf_counter() - start, 3)}


def main():
    parser = argparse.ArgumentParser(description="Validate DGCA reports and optionally load PostgreSQL.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/sources.csv")
    parser.add_argument("--cache", type=Path, default=ROOT / "data/cache")
    parser.add_argument("--output", type=Path, default=ROOT / "data/output")
    parser.add_argument("--load", action="store_true", help="Load into DATABASE_URL after validation.")
    args = parser.parse_args()
    dsn = os.environ.get("DATABASE_URL") if args.load else None
    if args.load and not dsn:
        parser.error("Set DATABASE_URL before using --load")
    try:
        print(json.dumps(process_reports(args.manifest, args.cache, args.output, dsn), indent=2))
    except (OSError, ValueError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
