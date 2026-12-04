# FlightPulse India

**Airline Reliability & Market Intelligence**

Compare punctuality, cancellations and passenger demand for India's scheduled domestic airlines using official monthly reports from the Directorate General of Civil Aviation (DGCA). The May–October 2026 release covers eight reported operators or groups and ten airports.

- **Punctuality:** IndiGo led the five reported airlines in all six months and averaged 88.75% on-time performance across the ten-airport sample.
- **Demand and cancellations:** From September to October, domestic passenger traffic rose 12.46% to 132.96 lakh while the market cancellation rate fell 0.31 percentage points to 0.84%.
- **Market share:** Between May and October, IndiGo's reported passenger share rose from 64.9% to 66.2%. SpiceJet's fell from 2.5% to 1.0%.

[Findings](reports/findings.md) · [Source definitions](reports/sources.md) · [Verification](reports/verification.md) · [Résumé metrics](reports/resume_metrics.md)

## Run it

Use Python 3.12 and run the commands from the repository root. On Windows, replace `.venv/bin/python` with `.venv/Scripts/python`.

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run dashboard/app.py
```

Open the local URL printed by Streamlit. The dashboard uses the checked-in [validated snapshot](data/verified) by default and compares airlines, market metrics and airports with period filters. The source tab links to the PDFs and explains coverage gaps.

## Reproduce the data and analysis

```sh
.venv/bin/python -m src.pipeline
.venv/bin/python -m src.analysis --data data/output
```

The [manifest](data/sources.csv) identifies each original PDF, its official URL, access date and SHA-256. The pipeline downloads and caches the PDFs, reads their tables and text-layer chart labels, and uses Pandas to normalize labels and validate reporting periods, units, keys, provenance and expected coverage. The first run needs network access to DGCA. Raw records, clean facts, later-report discrepancies, rejected records and quality counts go into `data/output`. Set `FLIGHTPULSE_DATA_DIR` to that directory to view the reproduced data in Streamlit.

The clean tables have four grains: market-month-metric, airline-month-metric, airport-month-metric and airline-airport-month-metric. Every observation retains a source month, page, title and extraction method. The source month joins to the matching report manifest row. Current-month figures are used for analysis and conflicting repetitions from later issues appear in the audit.

## PostgreSQL and SQL

Start PostgreSQL 18 with Docker Compose or use an existing PostgreSQL server with a dedicated FlightPulse database. The Compose service binds to loopback on port 5433 by default. The credentials below are local development defaults from [.env.example](.env.example).

```sh
docker compose up -d db
export DATABASE_URL=postgresql://flightpulse:flightpulse@127.0.0.1:5433/flightpulse
.venv/bin/python -m src.pipeline --load
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/queries.sql
```

In PowerShell, set `$env:DATABASE_URL` and pass it as `psql $env:DATABASE_URL`. The loader creates the schema on first use. Primary keys enforce each fact grain, and foreign keys connect observations to sources and dimensions. The loader upserts source metadata and replaces facts for the validated months in a single transaction. A database lock serializes concurrent loads. Repeating a load leaves the same facts, and a corrected snapshot can remove a stale row for its month.

[SQL queries](sql/queries.sql) cover rankings, changes between adjacent months, airport benchmarks, market share, variation and row counts. The [Python analysis](src/analysis.py) produces descriptive statistics and an exploratory Spearman correlation by airline.

## Tests

```sh
.venv/bin/python -m pip check
.venv/bin/python -m compileall -q src dashboard tests
.venv/bin/python -m pytest -m "not integration"
docker compose exec -T db createdb -U flightpulse flightpulse_test
export TEST_DATABASE_URL=postgresql://flightpulse:flightpulse@127.0.0.1:5433/flightpulse_test
.venv/bin/python -m pytest -ra
```

Create the test database once. In PowerShell set `$env:TEST_DATABASE_URL`. Database tests require a separate database ending in `_test` and create disposable schemas in it. The full suite checks repeat and concurrent loads, rollback and stale-row removal, the dashboard, and reproduction of the clean CSVs from six source PDFs. GitHub Actions provisions a PostgreSQL service and runs the full suite.

## Limits

DGCA's punctuality sample covers ten airports and five airline groups or operators. Cancellation rates cover the scheduled domestic network. Air India Group combines Air India and Air India Express. Flight counts behind the rates, flight-level records and route-level observations are unavailable in this dataset. The six months support descriptive comparisons, with equal weight for each month, and are too short for a useful forecast or reliable seasonal adjustment. The dashboard is a local Streamlit app.
