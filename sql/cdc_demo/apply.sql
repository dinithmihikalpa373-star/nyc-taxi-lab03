BEGIN;
DO $$
DECLARE
    last_id bigint;
    e record;
BEGIN
    IF current_database() <> 'nyc_taxi_lab03' THEN
        RAISE EXCEPTION 'Use the dedicated Lab 03 database';
    END IF;
    SELECT last_event_id INTO last_id FROM cdc_demo.checkpoint
    WHERE singleton FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Missing CDC checkpoint; reset demo before replay';
    END IF;
    FOR e IN SELECT * FROM cdc_demo.change_log
        WHERE event_id > last_id ORDER BY event_id
    LOOP
        IF e.op = 'D' THEN
            DELETE FROM cdc_demo.target_customers
            WHERE customer_id = e.customer_id;
        ELSE
            INSERT INTO cdc_demo.target_customers(customer_id, city)
            VALUES (e.customer_id, e.city)
            ON CONFLICT (customer_id) DO UPDATE SET city=EXCLUDED.city;
        END IF;
        UPDATE cdc_demo.checkpoint SET last_event_id=e.event_id
        WHERE singleton;
    END LOOP;
END;
$$;
COMMIT;