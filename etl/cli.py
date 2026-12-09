"""Run from repository root: uv run --project etl python etl/cli.py ..."""
import argparse
from pathlib import Path
from common import ROOT, prepare, connect, seed_samples, stage_correction
from policy import parse_month
from pipeline import load_month, run_range


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--env-file', type=Path, default=ROOT / '.env')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('setup')
    sub.add_parser('stage-correction')
    sub.add_parser('restore-samples')
    sub.add_parser('status')
    load = sub.add_parser('load')
    load.add_argument('--month', type=parse_month, required=True)
    for flag in ('force', 'fail-after-delete'):
        load.add_argument('--' + flag, action='store_true')
    backfill = sub.add_parser('backfill')
    backfill.add_argument('--start-month', type=parse_month, required=True)
    backfill.add_argument('--end-month', type=parse_month, required=True)
    args = p.parse_args()
    if args.command == 'setup':
        seed_samples()
        prepare(args.env_file)
    elif args.command == 'stage-correction':
        print(f'Staged corrected January file: {stage_correction()}')
    elif args.command == 'restore-samples':
        seed_samples(restore=True)
        print('Original working samples restored; database unchanged')
    elif args.command == 'status':
        with connect(args.env_file) as conn, conn.cursor() as cur:
            cur.execute('SELECT source_month, source_rows, accepted_rows, loaded_rows, left(checksum,12), completed_at FROM meta.loaded_files ORDER BY source_month')
            for row in cur:
                print(*row, sep=' | ')
            cur.execute('SELECT source_month, failed_at, error_type FROM meta.ingestion_failures ORDER BY attempt_id')
            for row in cur:
                print('FAILED:', *row)
    elif args.command == 'load':
        if args.fail_after_delete and not args.force:
            p.error('--fail-after-delete requires --force')
        load_month(args.month, args.env_file,
                   force=args.force, fail_after_delete=args.fail_after_delete)
    else:
        run_range(args.start_month, args.end_month, args.env_file)


if __name__ == '__main__':
    main()
