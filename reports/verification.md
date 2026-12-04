# Verification

Verified on 5 December 2026 with Python 3.12.5 and PostgreSQL 18.6. The source manifest pins six May–October 2026 reports. The initial July–September review established the ten-airport definition and the May, June and October issues used the same scope and carrier grouping. See the [source definitions](sources.md) and [official URLs](../data/sources.csv).

## Data quality

| Check | Result |
| --- | ---: |
| PDF reports and consecutive reporting months | 6 |
| Airlines or groups / airports | 8 / 10 |
| Source rows extracted | 1,502 |
| Current-issue source rows | 566 |
| Historical table rows audited | 936 |
| Accepted current-issue rows | 564 |
| Rejected rows / rows with duplicate keys | 2 / 2 |
| Rows missing required fields | 0 |
| Missing reporting months / unexplained coverage gaps | 0 / 0 |
| Unprinted airline–airport observations | 29 |
| Quarantined airline–airport observations | 1 |
| Later-report differences for current-issue facts in the release | 5 |

The source test pairs PDF chart labels to numeric values by vertical position and cross-checks each current-month market-share, passenger and load-factor row with the PDF tables. It also checks the market passenger bar and regenerates every tracked snapshot file. Published market totals from page 1 and sums of rounded airline rows from page 3 differ by at most 0.01 lakh over this window.

Both August values for Alliance Air at GAU are preserved in the [rejection log](../data/verified/rejected_records.csv). The June through October reports each repeat IndiaOne Air's May market share as 0.0%. The May report gives 0.01%. The [discrepancy audit](../data/verified/source_discrepancies.csv) keeps the reported values and references for all five repetitions.

## PostgreSQL

| Table | Rows after first and repeat loads |
| --- | ---: |
| Monthly market metrics | 12 |
| Monthly airline metrics | 222 |
| Monthly airport metrics | 60 |
| Monthly airline–airport metrics | 270 |
| Report sources | 6 |
| Airlines | 8 |
| Airports | 10 |
| **Total** | **588** |

Two runs of `python -m src.pipeline --load` against the same dedicated database reported identical counts. Total durations were 1.342 s and 1.345 s with the PDF cache populated. A run with a fresh PDF cache, using `python -m src.pipeline --cache data/cache/recheck --output data/output/cold --load`, took 5.175 s and returned the same counts. These are individual timings on one machine and include the database load. Run the final query in [queries.sql](../sql/queries.sql) to check table counts.

## Tests and dashboard

`python -m pip check` and `python -m compileall -q src dashboard tests` passed. With `TEST_DATABASE_URL` pointing to a separate local PostgreSQL database, `python -m pytest -ra` passed **18 tests with zero skips**, including five database integration tests. They check initial and repeated loads, concurrent loads, primary-key enforcement, invalid values, rollback and removal of stale facts. The PostgreSQL server used for this verification was an isolated local cluster.

The dashboard interaction test changed the period, airline and airport selections against the checked-in snapshot. The local Streamlit server returned HTTP 200 and rendered the reliability and airport charts with official values in the browser.
