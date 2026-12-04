-- Monthly ranks and changes in airline OTP across the ten-airport sample.
WITH changes AS (
    SELECT month, airline, value AS otp_pct,
           LAG(month) OVER history AS previous_month,
           LAG(value) OVER history AS previous_otp
    FROM monthly_airline_metrics
    WHERE metric = 'otp'
    WINDOW history AS (PARTITION BY airline ORDER BY month)
)
SELECT month, airline, otp_pct,
       DENSE_RANK() OVER (PARTITION BY month ORDER BY otp_pct DESC) AS month_rank,
       CASE WHEN month = previous_month + INTERVAL '1 month'
            THEN otp_pct - previous_otp END AS change_pp
FROM changes
ORDER BY month, month_rank, airline;

-- Equal-month OTP averages and variation for carriers with a full series.
WITH coverage AS (
    SELECT COUNT(DISTINCT month) AS months
    FROM monthly_airline_metrics WHERE metric = 'otp'
)
SELECT airline, COUNT(*) AS months, ROUND(AVG(value), 2) AS mean_otp_pct,
       ROUND(STDDEV_SAMP(value), 2) AS sd_pp,
       MIN(value) AS low_pct, MAX(value) AS high_pct
FROM monthly_airline_metrics
WHERE metric = 'otp'
GROUP BY airline
HAVING COUNT(*) = (SELECT months FROM coverage)
ORDER BY mean_otp_pct DESC;

-- Market totals as published on pages 1 and 2, with adjacent-month changes.
WITH monthly AS (
    SELECT month,
           MAX(value) FILTER (WHERE metric = 'passengers') AS passengers_lakh,
           MAX(value) FILTER (WHERE metric = 'cancellation') AS cancellation_pct
    FROM monthly_market_metrics
    GROUP BY month
), changes AS (
    SELECT *, LAG(month) OVER history AS previous_month,
           LAG(passengers_lakh) OVER history AS previous_passengers,
           LAG(cancellation_pct) OVER history AS previous_cancellation
    FROM monthly
    WINDOW history AS (ORDER BY month)
)
SELECT month, passengers_lakh, cancellation_pct,
       CASE WHEN month = previous_month + INTERVAL '1 month' THEN
           ROUND(100 * (passengers_lakh / NULLIF(previous_passengers, 0) - 1), 2)
       END AS passengers_mom_pct,
       CASE WHEN month = previous_month + INTERVAL '1 month' THEN
           cancellation_pct - previous_cancellation
       END AS cancellation_change_pp
FROM changes
ORDER BY month;

-- Largest adjacent changes in airline cancellations, across the domestic network.
WITH history AS (
    SELECT month, airline, value,
           LAG(month) OVER timeline AS previous_month,
           LAG(value) OVER timeline AS previous_value
    FROM monthly_airline_metrics
    WHERE metric = 'cancellation'
    WINDOW timeline AS (PARTITION BY airline ORDER BY month)
)
SELECT month, airline, previous_value, value AS cancellation_pct,
       value - previous_value AS change_pp
FROM history
WHERE month = previous_month + INTERVAL '1 month'
ORDER BY ABS(value - previous_value) DESC, month, airline
LIMIT 10;

-- Published airport and carrier-airport OTP in the latest month.
WITH latest AS (
    SELECT MAX(month) AS month FROM monthly_airport_metrics
)
SELECT by_airline.month, airports.name, by_airline.airline,
       by_airline.value AS carrier_otp_pct, airport.value AS airport_otp_pct,
       by_airline.value - airport.value AS gap_pp
FROM monthly_airline_airport_metrics by_airline
JOIN monthly_airport_metrics airport USING (month, airport, metric)
JOIN airports ON airports.code = by_airline.airport
JOIN latest ON by_airline.month = latest.month
ORDER BY airports.name, carrier_otp_pct DESC, by_airline.airline;

-- Published market share in the first and last reporting months.
WITH bounds AS (
    SELECT MIN(month) AS first_month, MAX(month) AS last_month
    FROM report_sources
)
SELECT first.airline, first.month AS first_month, last.month AS last_month,
       first.value AS first_pct, last.value AS last_pct,
       last.value - first.value AS change_pp
FROM monthly_airline_metrics first
JOIN monthly_airline_metrics last USING (airline, metric)
CROSS JOIN bounds
WHERE first.metric = 'market_share'
  AND first.month = bounds.first_month AND last.month = bounds.last_month
ORDER BY last_pct DESC;

-- Fact counts, source counts and dimension counts.
SELECT 'monthly_market_metrics' AS table_name, COUNT(*) AS rows FROM monthly_market_metrics
UNION ALL SELECT 'monthly_airline_metrics', COUNT(*) FROM monthly_airline_metrics
UNION ALL SELECT 'monthly_airport_metrics', COUNT(*) FROM monthly_airport_metrics
UNION ALL SELECT 'monthly_airline_airport_metrics', COUNT(*) FROM monthly_airline_airport_metrics
UNION ALL SELECT 'report_sources', COUNT(*) FROM report_sources
UNION ALL SELECT 'airlines', COUNT(*) FROM airlines
UNION ALL SELECT 'airports', COUNT(*) FROM airports;
