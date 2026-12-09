"""Optional live integration suite. Requires a fresh dedicated test database."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'etl'))
from dotenv import dotenv_values
from common import ROOT, MONTHS, seed_samples, stage_correction, prepare, connect
from pipeline import load_month, run_range

ENV = ROOT / '.env.test'
JAN, FEB, MAR = MONTHS

def state():
    with connect(ENV) as conn, conn.cursor() as cur:
        cur.execute('SELECT * FROM raw.yellow_taxi_trips ORDER BY trip_id')
        rows = cur.fetchall()
        cur.execute('SELECT * FROM meta.loaded_files ORDER BY source_month')
        return rows, cur.fetchall()

def totals():
    with connect(ENV) as conn, conn.cursor() as cur:
        cur.execute('SELECT source_month,count(*),sum(fare_amount) FROM raw.yellow_taxi_trips GROUP BY 1 ORDER BY 1')
        return [(r[0], r[1], int(r[2])) for r in cur.fetchall()]

def main():
    if dotenv_values(ENV).get('DB_NAME') != 'nyc_taxi_lab03_test':
        raise RuntimeError('Create .env.test pointing to nyc_taxi_lab03_test')
    with connect(ENV) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regnamespace('raw'),to_regnamespace('meta')")
        if any(cur.fetchone()):
            raise RuntimeError('Use an empty test database; no reset performed')
    with tempfile.TemporaryDirectory() as tmp:
        cache = Path(tmp)/'trips'; zones = Path(tmp)/'zones.csv'
        seed_samples(cache,zones)
        prepare(ENV,zones)
        assert load_month(JAN,ENV,cache=cache) == 'LOAD'
        before=state()
        assert load_month(JAN,ENV,cache=cache) == 'SKIP' and state()==before
        assert load_month(FEB,ENV,cache=cache) == 'LOAD'
        run_range(JAN,MAR,ENV,cache=cache)
        assert totals()==[(JAN,3,60),(FEB,2,40),(MAR,2,30)]
        stage_correction(cache)
        before=state()
        try:
            load_month(JAN,ENV,cache=cache,force=True,fail_after_delete=True)
        except RuntimeError as exc:
            assert 'Simulated failure' in str(exc) and state()==before
        else:
            raise AssertionError('Expected simulated failure')
        assert load_month(JAN,ENV,cache=cache)=='REPLACE'
        assert totals()==[(JAN,2,33),(FEB,2,40),(MAR,2,30)]
        before=state(); assert load_month(JAN,ENV,cache=cache)=='SKIP' and state()==before
        with connect(ENV) as conn, conn.cursor() as cur:
            cur.execute('SELECT count(*) FROM meta.ingestion_failures')
            assert cur.fetchone()[0]==1
            cur.execute('SELECT count(*) FROM raw.yellow_taxi_trips WHERE source_month=%s AND tip_amount IS NOT NULL',(FEB,))
            assert cur.fetchone()[0]==0
    print('PASS: sample loads, unchanged rerun, range, rollback, correction and retry')

if __name__=='__main__': main()
