-- Run ONLY in the dedicated nyc_taxi_lab03 database. Destroys demo data only.
BEGIN;
DO $$ BEGIN
    IF current_database() <> 'nyc_taxi_lab03' THEN
        RAISE EXCEPTION 'Reset allowed only in nyc_taxi_lab03';
    END IF;
END $$;
TRUNCATE cdc_demo.source_customers, cdc_demo.target_customers,
         cdc_demo.change_log, cdc_demo.checkpoint RESTART IDENTITY;
INSERT INTO cdc_demo.checkpoint(singleton,last_event_id) VALUES (true,0);
COMMIT;
