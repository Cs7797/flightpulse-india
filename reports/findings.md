# Findings from May–October 2026

## Reliability

**IndiGo led the ten-airport OTP series in all six months.** It averaged 88.75% and had the smallest sample standard deviation of the five published airline series, 3.46 percentage points. Akasa Air averaged 86.50%, Air India Group 82.80%, Alliance Air 70.78% and SpiceJet 24.73%. These are equal-weight averages of monthly percentages. The monthly gap between the highest and lowest reported airline rates ranged from 55.9 points in June to 74.5 in September.

**The largest drop in the five published OTP series was Alliance Air's September-to-October change.** Its rate went from 75.0% to 56.7%, down 18.30 points. SpiceJet's domestic cancellation rate had the largest adjacent-month swing across the eight reported operators. It rose from 8.58% in July to 20.92% in August, up 12.34 points. The OTP and cancellation series cover different flight populations.

**October airport benchmarks ranged from 74.1% at Mumbai (BOM) to 96.2% at Chennai (MAA).** The 22.1-point spread compares DGCA's airport figures for the five airlines it names. Individual airline results vary within each airport, and the available charts exclude some airline–airport pairs.

## Market

Domestic traffic fell from 153.90 lakh passengers in May to 118.23 lakh in September, then rose to 132.96 lakh in October. October's 12.46% increase is relative to September's total. Over the same September-to-October interval, the domestic market cancellation rate moved from 1.15% to 0.84%, a decrease of 0.31 percentage points.

In the scheduled domestic passenger market, published share shifted from 64.9% to 66.2% for IndiGo (+1.3 points), from 25.6% to 24.5% for Air India Group (−1.1) and from 2.5% to 1.0% for SpiceJet (−1.5) between May and October. These shifts describe passenger share. The passenger series measures volume and share. Explaining demand changes would require additional data.

## Statistical scope

Pandas and SQL reproduce monthly ranks, adjacent-month changes, means and sample standard deviations. The Python analysis also reports medians, ranges and within-airline Spearman rank correlations between OTP and cancellation rates. Each correlation uses six paired months. Akasa Air's rank correlation was −0.93 and IndiGo's was −0.26 in this window. Different coverages, missing flight denominators and the short series limit interpretation. These figures describe association at the airline-month level. A regression would have too few comparable periods for meaningful time-based validation, so the project reports descriptive results.

Reproduce the figures with `python -m src.analysis` or `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/queries.sql`. The [source manifest](../data/sources.csv) links every PDF. Reliability uses pages 2 and 6–9, and market figures use pages 1 and 3.
