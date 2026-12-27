#!/usr/bin/env python3
import argparse, sqlite3, sys

from collect_jetro import DB_PATH, export_json, init_db, seed_from_json
from backfill_available import fetch_local_page, load_local_list, make_local_opener, save_local_items
from core import jetro_list
from core.source_run import SourceRun

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--pages', type=int, default=20)
    p.add_argument('--probe', action='store_true')
    args = p.parse_args()
    if args.probe:
        try:
            op, ref = make_local_opener()
            load_local_list(op, save_raw=False)
        except Exception as exc:
            print(f'JETRO local probe failed: {type(exc).__name__}: {exc}', file=sys.stderr, flush=True)
            raise SystemExit(1)
        print('JETRO local probe ok', flush=True)
        return

    with SourceRun('jetro_local', 'JETRO 地方政府公共調達データベース') as run:
        conn = sqlite3.connect(DB_PATH)
        init_db(conn)
        seed_from_json(conn)
        op, ref = make_local_opener()
        since = jetro_list.gap_start(conn, 'jetro-local')
        saved = 0
        for page in range(max(0, args.pages)):
            data = fetch_local_page(op, ref, page * 30)
            saved += save_local_items(conn, data.get('items', []))
        missing = jetro_list.unsaved(conn, load_local_list(op), 'jetro-local', since)
        saved += save_local_items(conn, missing)
        print(f'new_notices={len(missing)}', flush=True)
        summary = export_json(conn)
        local_records = conn.execute("SELECT COUNT(*) FROM procurements WHERE source_id LIKE 'jetro-local:%'").fetchone()[0]
        run.set_metrics(records=local_records, fetched=saved, totalRecords=summary['records'])
        print(f'local_fetched={saved} local_stored={local_records} stored={summary["records"]}')

if __name__ == '__main__':
    main()
