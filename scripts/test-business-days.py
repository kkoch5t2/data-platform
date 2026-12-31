#!/usr/bin/env python3
"""Freshness expectations around weekends and government holidays."""
import sys
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from collector.core.business_days import expected_notice_date


class ExpectedNoticeDateTest(unittest.TestCase):
    def check(self, now, expected):
        self.assertEqual(expected_notice_date(datetime.fromisoformat(now)), date.fromisoformat(expected))

    def test_ordinary_days(self):
        self.check('2026-12-23T08:00', '2026-12-21')
        self.check('2026-12-23T15:00', '2026-12-22')

    def test_weekend(self):
        self.check('2026-12-21T08:00', '2026-12-18')

    def test_year_end_closure(self):
        for now in ('2026-12-31T08:00', '2027-01-04T15:00', '2027-01-05T08:00'):
            self.check(now, '2026-12-28')
        self.check('2027-01-05T15:00', '2027-01-04')

    def test_national_holiday(self):
        self.check('2027-01-12T08:00', '2027-01-08')


if __name__ == '__main__':
    unittest.main()
