-- Run once in nyc_taxi_lab03 (not in a production database).
BEGIN;
DO $$ BEGIN
    IF current_database() <> 'nyc_taxi_lab03' THEN
        RAISE EXCEPTION 'Use the dedicated Lab 03 database';
    END IF;
END $$;
CREATE SCHEMA IF NOT EXISTS cdc_demo;
CREATE TABLE IF NOT EXISTS cdc_demo.source_customers (
    customer_id integer PRIMARY KEY, city text NOT NULL,
    updated_at timestamp NOT NULL
);
CREATE TABLE IF NOT EXISTS cdc_demo.change_log (
    event_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    op char(1) NOT NULL CHECK (op IN ('I','U','D')),
    customer_id integer NOT NULL, city text
);
CREATE TABLE IF NOT EXISTS cdc_demo.target_customers (
    customer_id integer PRIMARY KEY, city text NOT NULL
);
CREATE TABLE IF NOT EXISTS cdc_demo.checkpoint (
    singleton boolean PRIMARY KEY CHECK (singleton),
    last_event_id bigint NOT NULL
);
-- The explicit reset.sql initializes the checkpoint for a fresh exercise.
CREATE OR REPLACE FUNCTION cdc_demo.capture() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='UPDATE' THEN
        IF NEW.customer_id IS DISTINCT FROM OLD.customer_id THEN
            RAISE EXCEPTION 'customer_id is immutable in this demo';
        END IF;
    END IF;
    IF TG_OP='DELETE' THEN
        INSERT INTO cdc_demo.change_log(op,customer_id,city)
        VALUES ('D',OLD.customer_id,NULL);
        RETURN OLD;
    END IF;
    INSERT INTO cdc_demo.change_log(op,customer_id,city)
    VALUES (CASE WHEN TG_OP='INSERT' THEN 'I' ELSE 'U' END,
            NEW.customer_id,NEW.city);
    RETURN NEW;
END;
$$;
DROP TRIGGER IF EXISTS capture_changes ON cdc_demo.source_customers;
CREATE TRIGGER capture_changes AFTER INSERT OR UPDATE OR DELETE
ON cdc_demo.source_customers FOR EACH ROW EXECUTE FUNCTION cdc_demo.capture();
COMMIT;
