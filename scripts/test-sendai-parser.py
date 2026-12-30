#!/usr/bin/env python3
"""Offline tests for the Sendai bid result list."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from collector.collect_sendai_procurement import parse_epi_frame


def row(result_id, date='', winner='-', amount=''):
    money = f"<script>var sMoney = '{amount}';</script>" if amount else ''
    cells = ['入札・見積結果', date, '街灯修繕工事', '000', '一般競争入札', winner]
    html = ''.join(f'<td class="listCol{i}">{v}</td>' for i, v in enumerate(cells, 1))
    return (f'<tr><a href="javascript:doEdit030(\'{result_id}\')">詳細</a>{html}'
            f'<td class="listCol7">{money}</td><td class="listCol8">総務課</td></tr>')


class SendaiResultListTest(unittest.TestCase):
    def parse(self, raw):
        undated = set()
        return parse_epi_frame(raw, 2026, 'construction', '工事', undated), undated

    def test_dated_row(self):
        items, undated = self.parse(row('a', '2026/12/1', '例示建設', '1,000'))
        self.assertEqual([(x['notice_date'], x['amount']) for x in items], [('2026-12-01', 1000)])
        self.assertEqual(undated, set())

    def test_case_without_result_is_counted_not_published(self):
        self.assertEqual(self.parse(row('b', '&nbsp;', '-&nbsp;', '取止め・不調')), ([], {'b'}))

    def test_undated_award_is_not_excused(self):
        for raw in (row('c', winner='例示建設'), row('d', amount='1,000'), row('e', date='未定')):
            self.assertEqual(self.parse(raw), ([], set()))


if __name__ == '__main__':
    unittest.main()
