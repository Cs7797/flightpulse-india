# DGCA source coverage

The [DGCA aviation statistics portal](https://www.dgca.gov.in/digigov-portal/) publishes monthly performance reports for scheduled domestic airlines. The manifest lists the six official PDFs for May–October 2026, with original filenames, access dates and SHA-256 checksums. The pipeline downloads them directly. July–September were inspected first, followed by the remaining months.

| PDF page | Published series | Scope and units |
| --- | --- | --- |
| 1 | Passenger Growth chart, current-year monthly bar | Scheduled domestic market, lakh passengers (1 lakh = 100,000) |
| 2 | Overall cancellation rate and airline chart | Scheduled domestic market and eight published operators/groups, percent |
| 3 | Market Share of Scheduled Domestic Airlines | Passenger traffic in lakh and published passenger share in percent, eight operators/groups |
| 6 | OTP at Ten Major Airports | Five operators/groups, percent across the reported airport sample |
| 6 | OTP of Ten Major Airports | Airport totals for the five airlines named by DGCA, percent |
| 7–9 | Airport-wise OTP charts | Individual reported airline–airport pairs, percent, with sparse coverage |
| 17 | Table 1 | Passenger load factor by operator/group, percent of seats filled as published |

DGCA treats departures more than 15 minutes after schedule as delayed (page 9). The ten airports are AMD, BLR, BOM, CCU, COK, DEL, GAU, HYD, LKO and MAA. Air India Group includes Air India and Air India Express in this series. Published percentages retain their original scale and rounding. The PDF does not provide the flight counts needed to reconstruct its OTP benchmarks or weight comparisons. The coverage check treats unprinted pairs as missing, and preserves published zeroes.

The late-2025 OTP charts use six metro airports, and February 2026 uses ten. [October 2025 PDF](https://public-prd-dgca.s3.ap-south-1.amazonaws.com/InventoryList/dataReports/aviationDataStatistics/airTransport/domestic/airTraffic/traffic%20Data%20Oct%2025.pdf), [November 2025 PDF](https://public-prd-dgca.s3.ap-south-1.amazonaws.com/InventoryList/dataReports/aviationDataStatistics/airTransport/domestic/airTraffic/traffic%20Data%20Nov%2025.pdf), [December 2025 PDF](https://public-prd-dgca.s3.ap-south-1.amazonaws.com/InventoryList/dataReports/aviationDataStatistics/airTransport/domestic/airTraffic/traffic%20Data%20Dec%2025.pdf), [February 2026 PDF](https://public-prd-dgca.s3.ap-south-1.amazonaws.com/InventoryList/dataReports/aviationDataStatistics/airTransport/domestic/airTraffic/Traffic%20Data%20Feb%2026.pdf).

The analytical window starts in May to keep six consecutive months on the same reported basis. Delay reasons, complaints, fare charts and later months are outside this release.

August 2026 page 7 labels two Alliance Air bars as GAU (63.5% and 92.0%). Both values are kept in the rejection log and neither enters the clean series. There is no basis in the report for relabeling or averaging them.

Published market totals on page 1 and sums of rounded operator figures from page 3 can differ. They are separately sourced. For tables that repeat earlier months, the pipeline uses each month’s own report and records differing repeats from later reports in a separate audit.
