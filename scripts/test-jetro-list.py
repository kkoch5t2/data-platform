#!/usr/bin/env python3
"""Offline tests for reading JETRO's embedded list data."""
import importlib.util
import io
import json
import sqlite3
import sys
import unittest
import urllib.error
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from collector import collect_jetro as jetro
from collector.core import jetro_list

TODAY = date(2026, 12, 27)
COLUMNS = ['xid', 'aid', 'title', 'date', 'agency', 'location', 'cats', 'deadline', 'type']


def row(xid, aid, title, day, agency='0001', kind='01'):
    return [xid, aid, title, day, agency, '13', '0006', '', kind]


def payload(rows, columns=COLUMNS):
    return {'sig': 'f2_20260101', 'cols': columns, 'rows': rows, 'masters': {
        'agencies': {'0001': '衆議院', '0002': '参議院'},
        'paKinds': {'01': '入札公告\r\n（物品・サービス一般）', '06': '落札者等の公示'}}}


def page(data):
    return '<script>var XI=(function(){var c={};var d=' + json.dumps(data, ensure_ascii=False) + ';return c})();</script>'


ROWS = [
    row('1', '2026100100000001', 'システム改修', '20261001'),
    row('2', '2026122500000001', '用紙の購入', '20261225', '0002', '06'),
]


class JetroListTest(unittest.TestCase):
    def items(self, data=None, **kwargs):
        return jetro_list.to_items(data or payload(ROWS), require_kind=True, today=TODAY, **kwargs)

    def test_items_match_the_former_api_shape_newest_first(self):
        first, second = self.items(jetro_list.parse_embedded(page(payload(ROWS))))
        self.assertEqual(
            (first['xid'], first['aid'], first['date'], first['agency'], first['paKind']),
            ('2', '2026122500000001', '2026年12月25日', '参議院', '落札者等の公示'))
        self.assertEqual(jetro.parse_date(second['date']), '2026-10-01')

    def test_saved_record_keeps_id_url_and_notice_type(self):
        conn = sqlite3.connect(':memory:')
        jetro.init_db(conn)
        items = self.items()
        self.assertEqual(len(jetro_list.unsaved(conn, items, 'jetro')), 2)
        jetro.save_items(conn, items)
        self.assertEqual(jetro_list.unsaved(conn, items, 'jetro'), [])
        saved = conn.execute('SELECT source_id,notice_date,notice_type,source_url FROM procurements '
                             'ORDER BY notice_date').fetchone()
        self.assertEqual(saved, (
            'jetro:1:2026100100000001', '2026-10-01', '入札公告 （物品・サービス一般）',
            'https://www.jetro.go.jp/gov_procurement/national/articles/1/2026100100000001.html'))

    def test_gap_fill_starts_shortly_before_the_newest_stored_notice(self):
        conn = sqlite3.connect(':memory:')
        jetro.init_db(conn)
        self.assertEqual(jetro_list.gap_start(conn, 'jetro'), '')
        jetro.save_items(conn, self.items()[1:])  # only the 2026-10-01 notice is stored
        since = jetro_list.gap_start(conn, 'jetro')
        self.assertEqual(since, '2026-09-01')
        older = dict(self.items()[0], xid='9', isoDate='2026-01-05')
        self.assertEqual([i['xid'] for i in jetro_list.unsaved(conn, self.items() + [older], 'jetro', since)], ['2'])
        self.assertEqual(jetro_list.gap_start(conn, 'jetro-local'), '')

    def test_local_rows_without_a_notice_type_are_accepted(self):
        data = payload([row('3', '79af3882804beb9c', '電気の供給', '20261224', kind='')])
        self.assertEqual(jetro_list.to_items(data, require_kind=False, today=TODAY)[0]['paKind'], '')
        with self.assertRaises(jetro_list.ListFormatError):
            self.items(data)

    def test_changed_or_broken_pages_are_rejected(self):
        for html in ('<html><title>メンテナンス中</title></html>', '<script>var d={"cols":</script>',
                     page(payload([])), page(payload(ROWS, COLUMNS[:-1] + ['kind']))):
            with self.assertRaises(jetro_list.ListFormatError):
                jetro_list.parse_embedded(html)
        for rows in ([ROWS[0][:-1]], [row('1', 'a1', 'x', '2026-12-25')], [row('1', 'a1', 'x', '20261340')],
                     [row('x', 'a1', 'x', '20261225')], [row('1', '../a', 'x', '20261225')],
                     [row('1', 'a1', 'x', '20261225', '9999')], [row('1', 'a1', 'x', '20261201')]):
            with self.assertRaises(jetro_list.ListFormatError, msg=rows):
                self.items(payload(rows))

    def test_old_api_filters_and_paging(self):
        items = self.items()
        self.assertEqual([i['xid'] for i in jetro_list.select(items, {'type': '06'})], ['2'])
        self.assertEqual([i['xid'] for i in jetro_list.select(items, {'keyword': 'システム'})], ['1'])
        window = {'from': '2026/10/01', 'to': '2026/10/31'}
        self.assertEqual([i['xid'] for i in jetro_list.select(items, window)], ['1'])
        with self.assertRaises(ValueError):
            jetro_list.select(items, {'agency': '0001'})
        self.assertEqual(jetro.list_page(items, 1)['items'], items[1:])
        self.assertEqual(jetro.list_page(items, 0, window)['pagination']['total'], 1)

    def test_probe_does_not_write_raw_data(self):
        body = page(payload([row('1', 'a1', 'x', jetro_list.datetime.now().strftime('%Y%m%d'))])).encode()
        with patch.object(jetro, '_list_cache', {}), \
                patch.object(jetro, 'open_with_retry', lambda *a, **k: io.BytesIO(body)), \
                patch.object(jetro, 'save_raw_json') as save_raw, \
                patch.object(sys, 'argv', ['collect_jetro.py', '--probe']), \
                redirect_stdout(io.StringIO()):
            jetro.main()
        save_raw.assert_not_called()

    def test_award_backfill_stops_requesting_once_blocked(self):
        spec = importlib.util.spec_from_file_location('backfill', ROOT / 'scripts/backfill-jetro-awards.py')
        backfill = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(backfill)
        calls = []

        class Forbidden:
            status_code = 403

        class Client:
            def get(self, url, timeout):
                calls.append(url)
                return Forbidden()

        def forbidden(*args, **kwargs):
            calls.append('fallback')
            raise urllib.error.HTTPError('u', 403, 'Forbidden', {}, None)

        with patch.object(backfill, 'detail_client', lambda: Client()), \
                patch.object(backfill.jetro, 'fetch_detail', forbidden):
            for number in ('1', '2', '3'):
                self.assertEqual(backfill.fetch_one((number, 't', 'https://example.invalid/' + number))[2],
                                 backfill.BLOCKED)
        self.assertEqual(len(calls), 1)


if __name__ == '__main__':
    unittest.main()
