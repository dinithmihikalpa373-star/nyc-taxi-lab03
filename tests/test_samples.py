import sys, tempfile, unittest
from pathlib import Path
from decimal import Decimal
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'etl'))
from common import (MAPPING, MONTHS, SAMPLES, seed_samples, stage_correction,
                    transform, path_for, fingerprint)

class SampleTests(unittest.TestCase):
    def test_fixtures_and_correction(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)/'trips'; zones = Path(tmp)/'zones.csv'
            seed_samples(cache, zones)
            expected = [(4,3,60),(2,2,40),(2,2,30)]
            fare_index = 1 + list(MAPPING.values()).index('fare_amount')
            tip_index = 1 + list(MAPPING.values()).index('tip_amount')
            for month, (source,accepted,fare) in zip(MONTHS, expected):
                n, rows = transform(path_for(month, cache))
                self.assertEqual((n,len(rows),sum(row[fare_index] for row in rows)),
                                 (source,accepted,Decimal(fare)))
                if month == MONTHS[1]:
                    self.assertTrue(all(row[tip_index] is None for row in rows))
            jan = path_for(MONTHS[0], cache)
            original = fingerprint(jan)
            stage_correction(cache)
            self.assertNotEqual(fingerprint(jan), original)
            n, rows = transform(jan)
            self.assertEqual((n,len(rows),sum(row[fare_index] for row in rows)), (2,2,Decimal(33)))
            seed_samples(cache,zones)
            self.assertNotEqual(fingerprint(jan), original)
            seed_samples(cache,zones,restore=True)
            self.assertEqual(fingerprint(jan), original)

    def test_missing_required_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'bad.csv'
            path.write_text('VendorID\n1\n')
            with self.assertRaisesRegex(ValueError,'Missing required'):
                transform(path)
