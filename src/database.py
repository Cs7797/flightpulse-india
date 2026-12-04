from datetime import date

import psycopg
from psycopg import sql

from src.clean import AIRPORTS
from src.download import ROOT

SCHEMA = ROOT / "sql/schema.sql"
FACTS = {
    "market": ("monthly_market_metrics", []),
    "airline": ("monthly_airline_metrics", ["airline"]),
    "airport": ("monthly_airport_metrics", ["airport"]),
    "airline_airport": ("monthly_airline_airport_metrics", ["airline", "airport"]),
}


def load_data(dsn, sources, records):
    months = sorted(source["month"] for source in sources)
    if (not months or len(months) != len(set(months)) or set(records["month"]) != set(months)
            or not records["source_month"].eq(records["month"]).all()):
        raise ValueError("Database load requires current records for every supplied source month")
    if not records["grain"].isin(FACTS).all():
        raise ValueError("Database load received an unsupported record grain")

    dates = [date.fromisoformat(month + "-01") for month in months]
    source_rows = [
        (date.fromisoformat(s["month"] + "-01"), s["url"], s["filename"], s["accessed_on"], s["sha256"])
        for s in sorted(sources, key=lambda s: s["month"])
    ]
    names = sorted(set(records["airline"]) - {""})
    airport_rows = [(code, AIRPORTS[code]) for code in sorted(set(records["airport"]) - {""})]

    try:
        with psycopg.connect(dsn) as conn, conn.cursor() as cur:
            # Serialize snapshot replacements, including the first run's schema creation.
            cur.execute("SELECT pg_advisory_xact_lock(hashtext('flightpulse.load_data'))")
            cur.execute(SCHEMA.read_text(encoding="utf-8"))
            cur.executemany("""
                INSERT INTO report_sources (month, url, filename, accessed_on, sha256)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (month) DO UPDATE SET
                    url = EXCLUDED.url,
                    filename = EXCLUDED.filename,
                    accessed_on = EXCLUDED.accessed_on,
                    sha256 = EXCLUDED.sha256
                """, source_rows)
            cur.executemany("INSERT INTO airlines (name) VALUES (%s) ON CONFLICT DO NOTHING",
                            [(name,) for name in names])
            cur.executemany("""
                INSERT INTO airports (code, name) VALUES (%s, %s)
                ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name
                """, airport_rows)

            counts = {}
            for grain, (table, keys) in FACTS.items():
                columns = ["month", *keys, "metric", "value", "unit", "page", "reference", "method"]
                batch = records.loc[records["grain"].eq(grain), columns].copy()
                batch["month"] = batch["month"].map(lambda month: date.fromisoformat(month + "-01"))
                batch["page"] = batch["page"].astype(int)

                cur.execute(sql.SQL("DELETE FROM {} WHERE month = ANY(%s)").format(sql.Identifier(table)),
                            (dates,))
                insert = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                    sql.Identifier(table),
                    sql.SQL(", ").join(map(sql.Identifier, columns)),
                    sql.SQL(", ").join(sql.Placeholder() for _ in columns),
                )
                cur.executemany(insert, batch.itertuples(index=False, name=None))
                cur.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table)))
                counts[table] = cur.fetchone()[0]

            for table in ("report_sources", "airlines", "airports"):
                cur.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table)))
                counts[table] = cur.fetchone()[0]
    except psycopg.Error as error:
        detail = error.diag.message_primary or type(error).__name__
        raise ValueError(f"PostgreSQL load failed: {detail}") from error
    return counts
