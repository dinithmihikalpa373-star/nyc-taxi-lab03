CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS meta;
CREATE TABLE IF NOT EXISTS raw.yellow_taxi_trips (
    trip_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vendor_id INTEGER,
    pickup_datetime TIMESTAMP NOT NULL,
    dropoff_datetime TIMESTAMP NOT NULL,
    passenger_count INTEGER,
    trip_distance NUMERIC(12,3),
    pickup_location_id INTEGER,
    dropoff_location_id INTEGER,
    payment_type INTEGER,
    fare_amount NUMERIC(14,2),
    tip_amount NUMERIC(14,2),
    total_amount NUMERIC(14,2),
    source_month DATE NOT NULL CHECK (EXTRACT(DAY FROM source_month)=1),
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL CHECK (source_row_number > 0),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source_month, source_row_number)
);
CREATE TABLE IF NOT EXISTS raw.taxi_zones (
    location_id INTEGER PRIMARY KEY,
    borough TEXT, zone TEXT, service_zone TEXT
);
CREATE TABLE IF NOT EXISTS meta.loaded_files (
    source_month DATE PRIMARY KEY,
    source_file TEXT NOT NULL,
    checksum TEXT NOT NULL CHECK (length(checksum)=64),
    source_rows BIGINT NOT NULL CHECK (source_rows >= 0),
    accepted_rows BIGINT NOT NULL CHECK (accepted_rows >= 0),
    loaded_rows BIGINT NOT NULL CHECK (loaded_rows >= 0),
    completed_at TIMESTAMPTZ NOT NULL,
    CHECK (source_rows >= accepted_rows AND accepted_rows=loaded_rows)
);
CREATE TABLE IF NOT EXISTS meta.ingestion_failures (
    attempt_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_month DATE NOT NULL,
    failed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    error_type TEXT NOT NULL
);
