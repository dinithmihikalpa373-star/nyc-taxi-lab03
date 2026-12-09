"""Pure decision logic; implement TODO 1 using the lab manual."""
from datetime import date


def parse_month(value):
    if len(value) != 7:
        raise ValueError('Use YYYY-MM')
    month = date.fromisoformat(value + '-01')
    return month


def months_between(start, end):
    if start > end:
        raise ValueError('Start month must not follow end month')
    while start <= end:
        yield start
        start = date(start.year + (start.month == 12),
                     start.month % 12 + 1, 1)


def choose_action(previous_checksum, incoming_checksum, force=False):
    if previous_checksum is None:
        return 'LOAD'
    if previous_checksum == incoming_checksum and not force:
        return 'SKIP'
    return 'REPLACE'