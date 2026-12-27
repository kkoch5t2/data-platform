"""Read JETRO procurement lists from the data embedded in the official list page.

Since October 2026 the list pages carry every row as ``var d={...}`` and the
former ``view_interface.php`` list API only answers 503.  Rows are turned back
into the item shape of that API (xid, aid, title, date, agency, paKind) so
record IDs and stored definitions stay the same.
"""
import json
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

REQUIRED_COLUMNS = ('xid', 'aid', 'title', 'date', 'agency', 'type')
# Gazette holidays around New Year last about a week; a longer silence means the
# published list has stopped moving.
MAX_AGE_DAYS = 14
MAX_UNRESOLVED_RATIO = 0.01
# How far before the newest stored notice to look for rows that were never saved.
LOOKBACK_DAYS = 30


class ListFormatError(ValueError):
    """The page no longer looks the way this reader expects; keep the old data."""


def parse_embedded(html):
    match = re.search(r'\bvar d=(?=\{)', html)
    if not match:
        raise ListFormatError('embedded list data not found')
    try:
        data, _ = json.JSONDecoder().raw_decode(html, match.end())
    except json.JSONDecodeError as exc:
        raise ListFormatError(f'embedded list data is not valid JSON: {exc}') from exc
    columns, rows, masters = data.get('cols'), data.get('rows'), data.get('masters')
    if not isinstance(columns, list) or set(REQUIRED_COLUMNS) - set(columns):
        raise ListFormatError(f'unexpected columns: {columns}')
    if not isinstance(rows, list) or not rows:
        raise ListFormatError('embedded list has no rows')
    if not isinstance(masters, dict) or not all(
            isinstance(masters.get(name), dict) for name in ('agencies', 'paKinds')):
        raise ListFormatError('code tables are missing')
    return data


def to_items(data, *, require_kind, today=None):
    """Return items newest first. ``require_kind`` is False for the local list,
    whose rows carry no notice type."""
    columns = data['cols']
    agencies, kinds = data['masters']['agencies'], data['masters']['paKinds']
    today = today or datetime.now(ZoneInfo('Asia/Tokyo')).date()
    dated, unresolved = [], 0
    for row in data['rows']:
        if not isinstance(row, list) or len(row) != len(columns):
            raise ListFormatError('row width does not match the columns')
        record = dict(zip(columns, row))
        compact = str(record['date'])
        try:
            if not re.fullmatch(r'\d{8}', compact):
                raise ValueError(compact)
            published = date(int(compact[:4]), int(compact[4:6]), int(compact[6:]))
        except ValueError as exc:
            raise ListFormatError(f'unexpected date: {compact!r}') from exc
        xid, aid = str(record['xid']), str(record['aid'])
        if not xid.isdigit() or not re.fullmatch(r'[0-9A-Za-z]+', aid):
            raise ListFormatError(f'unexpected record id: {xid!r} {aid!r}')
        agency = agencies.get(record['agency'], '')
        kind = kinds.get(record['type'], '')
        if not agency or (require_kind and not kind):
            unresolved += 1
        dated.append((published, {
            'xid': xid, 'aid': aid, 'title': str(record['title']),
            'date': f'{published.year}年{published.month}月{published.day}日',
            'agency': agency, 'paKind': kind, 'typeCode': str(record['type']),
            'isoDate': published.isoformat(),
        }))
    if unresolved > len(dated) * MAX_UNRESOLVED_RATIO:
        raise ListFormatError(f'{unresolved}/{len(dated)} rows have unknown agency or notice type codes')
    newest = max(published for published, _ in dated)
    if (today - newest).days > MAX_AGE_DAYS:
        raise ListFormatError(f'newest notice is {newest.isoformat()}; the list looks stale')
    # Stable sort keeps the publisher's order within one day.
    dated.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in dated]


def select(items, params=None):
    """The filters the collectors used to send to the list API."""
    params = dict(params or {})
    kind = params.pop('type', None)
    keyword = params.pop('keyword', None)
    start = params.pop('from', '').replace('/', '-')
    end = params.pop('to', '').replace('/', '-')
    if params:
        raise ValueError(f'unsupported list filters: {sorted(params)}')
    return [item for item in items
            if (not kind or item['typeCode'] == kind)
            and (not keyword or keyword in item['title'])
            and (not start or item['isoDate'] >= start)
            and (not end or item['isoDate'] <= end)]


def gap_start(conn, prefix):
    """First notice date worth checking for gaps. Call before saving anything."""
    newest = conn.execute('SELECT MAX(notice_date) FROM procurements WHERE source_id LIKE ?',
                          (prefix + ':%',)).fetchone()[0]
    return (date.fromisoformat(newest) - timedelta(days=LOOKBACK_DAYS)).isoformat() if newest else ''


def unsaved(conn, items, prefix, since=''):
    """Items from ``since`` on that the database does not have yet, so an outage
    is filled in without relying on a remembered start date. Older rows that
    were never collected stay out: adding them is a separate coverage decision."""
    known = {row[0] for row in conn.execute(
        'SELECT source_id FROM procurements WHERE source_id LIKE ?', (prefix + ':%',))}
    return [item for item in items
            if item['isoDate'] >= since and f"{prefix}:{int(item['xid'])}:{item['aid']}" not in known]
