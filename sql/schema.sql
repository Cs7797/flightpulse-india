CREATE TABLE IF NOT EXISTS report_sources (
    month date PRIMARY KEY CHECK (EXTRACT(DAY FROM month) = 1),
    url text NOT NULL CHECK (url LIKE 'https://%'),
    filename text NOT NULL CHECK (filename <> ''),
    accessed_on date NOT NULL,
    sha256 text NOT NULL CHECK (sha256 ~ '^[a-f0-9]{64}$')
);

CREATE TABLE IF NOT EXISTS airlines (
    name text PRIMARY KEY CHECK (name <> '')
);

CREATE TABLE IF NOT EXISTS airports (
    code text PRIMARY KEY CHECK (code ~ '^[A-Z]{3}$'),
    name text NOT NULL UNIQUE CHECK (name <> '')
);

CREATE TABLE IF NOT EXISTS monthly_market_metrics (
    month date NOT NULL REFERENCES report_sources (month),
    metric text NOT NULL CHECK (metric IN ('passengers', 'cancellation')),
    value numeric(10, 2) NOT NULL CHECK (value >= 0 AND value < 'NaN'::numeric
        AND (metric = 'passengers' OR value <= 100)),
    unit text NOT NULL CHECK (unit = CASE WHEN metric = 'passengers' THEN 'lakh_passengers' ELSE 'percent' END),
    page smallint NOT NULL CHECK (page > 0),
    reference text NOT NULL CHECK (reference <> ''),
    method text NOT NULL CHECK (method IN ('pdf_chart', 'pdf_text')),
    PRIMARY KEY (month, metric)
);

CREATE TABLE IF NOT EXISTS monthly_airline_metrics (
    month date NOT NULL REFERENCES report_sources (month),
    airline text NOT NULL REFERENCES airlines (name),
    metric text NOT NULL CHECK (metric IN ('passengers', 'market_share', 'cancellation', 'load_factor', 'otp')),
    value numeric(10, 2) NOT NULL CHECK (value >= 0 AND value < 'NaN'::numeric
        AND (metric = 'passengers' OR value <= 100)),
    unit text NOT NULL CHECK (unit = CASE WHEN metric = 'passengers' THEN 'lakh_passengers' ELSE 'percent' END),
    page smallint NOT NULL CHECK (page > 0),
    reference text NOT NULL CHECK (reference <> ''),
    method text NOT NULL CHECK (method IN ('pdf_table', 'pdf_chart')),
    PRIMARY KEY (month, airline, metric)
);

CREATE TABLE IF NOT EXISTS monthly_airport_metrics (
    month date NOT NULL REFERENCES report_sources (month),
    airport text NOT NULL REFERENCES airports (code),
    metric text NOT NULL CHECK (metric = 'otp'),
    value numeric(10, 2) NOT NULL CHECK (value BETWEEN 0 AND 100),
    unit text NOT NULL CHECK (unit = 'percent'),
    page smallint NOT NULL CHECK (page > 0),
    reference text NOT NULL CHECK (reference <> ''),
    method text NOT NULL CHECK (method = 'pdf_chart'),
    PRIMARY KEY (month, airport, metric)
);

CREATE TABLE IF NOT EXISTS monthly_airline_airport_metrics (
    month date NOT NULL REFERENCES report_sources (month),
    airline text NOT NULL REFERENCES airlines (name),
    airport text NOT NULL REFERENCES airports (code),
    metric text NOT NULL CHECK (metric = 'otp'),
    value numeric(10, 2) NOT NULL CHECK (value BETWEEN 0 AND 100),
    unit text NOT NULL CHECK (unit = 'percent'),
    page smallint NOT NULL CHECK (page > 0),
    reference text NOT NULL CHECK (reference <> ''),
    method text NOT NULL CHECK (method = 'pdf_chart'),
    PRIMARY KEY (month, airline, airport, metric)
);
