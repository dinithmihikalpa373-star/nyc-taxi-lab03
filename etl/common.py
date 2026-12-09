"""Provided classroom infrastructure: local CSV, typed rows and PostgreSQL COPY."""
import csv
import hashlib
import shutil
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / 'data/samples'
CACHE = ROOT / 'data/raw/yellow_taxi'
ZONE_PATH = ROOT / 'data/raw/reference/taxi_zone_lookup.csv'
MONTHS = [date(2024, m, 1) for m in (1, 2, 3)]
MAPPING = {
    'VendorID': 'vendor_id',
    'tpep_pickup_datetime': 'pickup_datetime',
    'tpep_dropoff_datetime': 'dropoff_datetime',
    'passenger_count': 'passenger_count',
    'trip_distance': 'trip_distance',
    'PULocationID': 'pickup_location_id',
    'DOLocationID': 'dropoff_location_id',
    'payment_type': 'payment_type',
    'fare_amount': 'fare_amount',
    'tip_amount': 'tip_amount',
    'total_amount': 'total_amount',
}
OPTIONAL = {'passenger_count', 'payment_type', 'tip_amount'}
INTS = {'vendor_id', 'passenger_count', 'pickup_location_id',
        'dropoff_location_id', 'payment_type'}
DATES = {'pickup_datetime', 'dropoff_datetime'}


def connect(env_file):
    import psycopg
    from dotenv import dotenv_values
    cfg = dotenv_values(env_file)
    if cfg.get('DB_NAME') not in {'nyc_taxi_lab03', 'nyc_taxi_lab03_test'}:
        raise ValueError('Use a dedicated Lab 03 database, never Lab 02')
    return psycopg.connect(host=cfg['DB_HOST'], port=cfg['DB_PORT'],
        dbname=cfg['DB_NAME'], user=cfg['DB_USER'],
        password=cfg['DB_PASSWORD'], connect_timeout=10)


def path_for(month, cache=CACHE):
    name = f'yellow_tripdata_{month:%Y-%m}.csv'
    return cache / f'year={month:%Y}' / f'month={month:%m}' / name


def copy_sample(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def seed_samples(cache=CACHE, zones_path=ZONE_PATH, restore=False):
    # Preserve a staged correction on ordinary setup/reruns.
    for month in MONTHS:
        path = path_for(month, cache)
        if restore or not path.exists():
            copy_sample(SAMPLES / path.name, path)
    if restore or not zones_path.exists():
        copy_sample(SAMPLES / 'taxi_zone_lookup.csv', zones_path)


def stage_correction(cache=CACHE):
    path = path_for(MONTHS[0], cache)
    copy_sample(SAMPLES / 'corrections' / path.name, path)
    return path


def fingerprint(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def parse_value(value, target):
    if value is None or not value.strip():
        return None
    if target in INTS:
        return int(value)
    if target in DATES:
        result = datetime.fromisoformat(value)
        if result.tzinfo is not None:
            raise ValueError('Expected timezone-naive local timestamp')
        return result
    result = Decimal(value)
    if not result.is_finite():
        raise ValueError(f'Non-finite numeric value: {target}')
    return result


def transform(path):
    # Tiny classroom files: standard-library parsing, exact decimal values.
    # Row ordinal is captured before filtering. Missing optional fields are NULL.
    with path.open(newline='', encoding='utf-8-sig') as handle:
        reader = csv.DictReader(handle)
        names = reader.fieldnames or []
        by_lower = {n.lower(): n for n in names}
        if len(by_lower) != len(names):
            raise ValueError('Ambiguous case-insensitive source columns')
        for original, target in MAPPING.items():
            if original.lower() not in by_lower and target not in OPTIONAL:
                raise ValueError(f'Missing required source field: {original}')
        source_rows, cleaned = 0, []
        for ordinal, row in enumerate(reader, 1):
            source_rows += 1
            if None in row or any(v is None for v in row.values()):
                raise ValueError('Malformed CSV row')
            values = {target: parse_value(row.get(by_lower.get(original.lower())), target)
                      for original, target in MAPPING.items()}
            pickup, dropoff = values['pickup_datetime'], values['dropoff_datetime']
            distance = values['trip_distance']
            if pickup is None or dropoff is None or dropoff < pickup:
                continue
            if distance is not None and distance < 0:
                continue
            cleaned.append((ordinal, *values.values()))
    if not cleaned:
        raise ValueError('No accepted records; refusing empty replacement')
    return source_rows, cleaned


def copy_trips(cur, rows, month, filename):
    from psycopg import sql
    columns = ['source_row_number', *MAPPING.values(), 'source_month', 'source_file']
    statement = sql.SQL('COPY raw.yellow_taxi_trips ({}) FROM STDIN').format(
        sql.SQL(', ').join(map(sql.Identifier, columns)))
    with cur.copy(statement) as copy:
        for row in rows:
            copy.write_row((*row, month, filename))


def prepare(env_file, zones_path=ZONE_PATH):
    with zones_path.open(newline='', encoding='utf-8-sig') as handle:
        rows = [(int(r['LocationID']), r['Borough'] or None,
                 r['Zone'] or None, r['service_zone'] or None)
                for r in csv.DictReader(handle)]
    if not rows or len({r[0] for r in rows}) != len(rows):
        raise ValueError('Invalid zone reference data')
    with connect(env_file) as conn, conn.cursor() as cur:
        cur.execute((ROOT / 'sql/init.sql').read_text(encoding='utf-8'))
        cur.execute('DELETE FROM raw.taxi_zones')
        with cur.copy('COPY raw.taxi_zones (location_id, borough, zone, service_zone) FROM STDIN') as copy:
            for row in rows:
                copy.write_row(row)
    print(f'Prepared database; loaded {len(rows)} zones')
