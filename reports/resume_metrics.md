# Measured résumé metrics

Figures refer to the May–October 2026 release. Commands run from the repository root after setup in the [README](../README.md).

## Data engineering

| Metric | Measured result | Reproduce |
| --- | --- | --- |
| Reports and periods processed | 6 DGCA PDFs covering 6 consecutive months | `python -m src.pipeline` → `reports`, `months` |
| Operators and airports covered | 8 airlines or groups and 10 airports | `python -m src.pipeline` → `airlines`, `airports` |
| Records extracted and validated | 1,502 extracted, including 936 historical table rows audited; 564 accepted current-month facts | `python -m src.pipeline` → `source_records`, `historical_records_audited`, `accepted_records` |
| Rejections and duplicates | 2 rejected chart rows, both on the same duplicate key; 0 missing-field rows | `python -m src.pipeline` → `rejected_records`, `duplicate_records`, `missing_field_records` |
| PostgreSQL storage | 564 facts and 24 source or dimension rows, 588 total | `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/queries.sql` → final count query |
| Runtime | 1.342 s and 1.345 s warm cache, 5.175 s fresh PDF cache, each including load | `python -m src.pipeline --load`; fresh cache example in [verification](verification.md) |
| Repeat-load verification | Identical counts across two runs; repeat, concurrent and rollback tests passed | Run `python -m src.pipeline --load` twice and run `python -m pytest -m integration` with `TEST_DATABASE_URL` |
| Automated tests | 18 passed, including 5 PostgreSQL integration tests; 0 skipped | `python -m pytest -ra` with `TEST_DATABASE_URL` |

## Data science

| Metric | Measured result | Reproduce |
| --- | --- | --- |
| Comparable coverage | 6 months, 5 published OTP airline series across 10 airports; cancellations for 8 operators or groups | `python -m src.analysis` and the rankings query in [queries.sql](../sql/queries.sql) |
| Punctuality | IndiGo led all 6 months and averaged 88.75% OTP; monthly cross-airline spread peaked at 74.5 percentage points in September | `python -m src.analysis` → `airline_otp`, `monthly_otp_spread_pp` |
| Variation across airlines | Sample month-to-month OTP standard deviations ranged from 3.46 points for IndiGo to 8.00 for SpiceJet | `python -m src.analysis` → `airline_otp` |
| Market cancellations and demand | September to October cancellations fell 0.31 points to 0.84% as traffic rose 12.46% to 132.96 lakh | `python -m src.analysis` → `market` |
| Largest adjacent changes | Alliance Air OTP fell 18.30 points from September to October; SpiceJet cancellations rose 12.34 points from July to August | `python -m src.analysis` → `largest_otp_change`, `largest_airline_cancellation_change` |
| Methods and limits | Rankings, relative traffic growth, percentage-point changes, mean, median, sample standard deviation, range and exploratory within-airline Spearman correlations with 6 paired months each. Flight denominators are unavailable and no regression was fitted. | `python -m src.analysis` and [findings](findings.md) |

## Expedia Data Engineer II

- Built a Python ETL pipeline for six official DGCA PDFs, validating 564 monthly aviation records across eight airlines or groups and ten airports.
- Designed a PostgreSQL schema at four reporting grains and implemented transactional snapshot loads that retained 564 facts across repeated runs.
- Audited 936 historical table rows and preserved conflicting source values. Verified the pipeline with 18 automated tests, including PostgreSQL rollback and concurrency checks.

## Expedia Data Scientist I

- Analyzed six months of DGCA data with Python and SQL, finding that IndiGo led the published ten-airport punctuality rankings in every month and averaged 88.75%.
- Measured airline reliability and market changes, including an 18.30-point monthly OTP drop for Alliance Air and a 12.46% October rebound in domestic passenger traffic.
- Built an interactive Streamlit dashboard for 564 official observations, with comparisons across ten airports, passenger demand trends and source links.
