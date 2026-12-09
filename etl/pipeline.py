import os
from pathlib import Path

from common import connect, copy_trips, transform, fingerprint, path_for
from policy import choose_action, months_between

def apply_month(cur, month, filename, checksum, source_rows,
                 cleaned, fail_after_delete=False):
    cur.execute('DELETE FROM raw.yellow_taxi_trips WHERE source_month=%s',
                 (month,))
    if fail_after_delete:
        raise RuntimeError('Simulated failure after DELETE')
    copy_trips(cur, cleaned, month, filename)
    cur.execute('SELECT count(*) FROM raw.yellow_taxi_trips WHERE source_month=%s',
                 (month,))
    loaded = cur.fetchone()[0]
    if loaded != len(cleaned):
        raise RuntimeError('Loaded count differs from accepted count')
    cur.execute("""
        INSERT INTO meta.loaded_files
            (source_month, source_file, checksum, source_rows,
             accepted_rows, loaded_rows, completed_at)
        VALUES (%s,%s,%s,%s,%s,%s,clock_timestamp())
        ON CONFLICT (source_month) DO UPDATE SET
            source_file=EXCLUDED.source_file,
            checksum=EXCLUDED.checksum,
            source_rows=EXCLUDED.source_rows,
            accepted_rows=EXCLUDED.accepted_rows,
            loaded_rows=EXCLUDED.loaded_rows,
            completed_at=EXCLUDED.completed_at
        """, (month, filename, checksum, source_rows, len(cleaned), loaded))


def load_month(month, env_file='.env', force=False, fail_after_delete=False):
    file_path = path_for(month)
    
    if not file_path.exists():
        raise FileNotFoundError(f'Missing file: {file_path}')

    checksum = fingerprint(file_path)

    with connect(env_file) as conn, conn.cursor() as cur:
        # Lock the month to prevent concurrent modifications
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (str(month),))
        
        # Check ledger (Using month, not month_str)
        cur.execute("SELECT checksum FROM meta.loaded_files WHERE source_month = %s", (month,))
        row = cur.fetchone()
        previous_checksum = row[0] if row else None

        action = choose_action(previous_checksum, checksum, force)
        
        if action == 'SKIP':
            print(f"{month.strftime('%Y-%m')}: SKIP")
            return

        # Read and clean data
        source_rows, cleaned = transform(file_path)

        print(f"{month.strftime('%Y-%m')}: {action}")
        
        try:
            apply_month(cur, month, file_path.name, checksum, source_rows, cleaned, fail_after_delete)
            conn.commit()
            print(f"Successfully loaded {len(cleaned)} rows.")
        except Exception as e:
            conn.rollback()
            # Log failure
            try:
                with conn.cursor() as err_cur:
                    err_cur.execute("""
                        INSERT INTO meta.ingestion_failures (source_month, error_message, failed_at)
                        VALUES (%s, %s, clock_timestamp())
                    """, (month, str(e)))
                conn.commit()
            except Exception as log_err:
                print(f"Failed to log error: {log_err}")
            raise e

def run_range(start, end, env_file, **options):
    for month in months_between(start, end):
        load_month(month, env_file, **options)
