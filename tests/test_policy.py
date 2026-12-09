import sys
import unittest
from pathlib import Path
from datetime import date
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'etl'))
from policy import choose_action, parse_month, months_between

class PolicyTests(unittest.TestCase):
    def test_new(self):
        self.assertEqual(choose_action(None,'abc'),'LOAD')
    def test_same(self):
        self.assertEqual(choose_action('abc','abc'),'SKIP')
    def test_changed(self):
        self.assertEqual(choose_action('abc','def'),'REPLACE')
    def test_force(self):
        self.assertEqual(choose_action('abc','abc',True),'REPLACE')
    def test_range(self):
        self.assertEqual(list(months_between(date(2023,12,1),date(2024,2,1))),
                         [date(2023,12,1),date(2024,1,1),date(2024,2,1)])
    def test_bad_range(self):
        with self.assertRaises(ValueError):
            list(months_between(date(2024,2,1),date(2024,1,1)))
    def test_bad_month(self):
        with self.assertRaises(ValueError):
            parse_month('2024-13')
