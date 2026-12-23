---
name: new-collector
description: 新しいcollectorを作る、または取得方式を作り直すときに使う。
---
1. Issue を確認し、似た collector を読む（`collector/collect_*.py`、共通処理は `collector/core/`）
2. 実装する: 原本保存 → ヘッダー・単位・件数の検証 → 全検証が通ってから公開JSONを原子的に書き換える。仕様変化は黙って通さず停止する
3. `collector/source_catalog.json` に frequency / maxAgeHours / minRecords / command を登録する
4. `scripts/audit-<名前>.py` を作り、`package.json` の `collect:<名前>` `audit:<名前>` と `audit:data` に追加する
5. 定期実行に入れる場合は `scripts/collect-daily.sh` のステップと月次/週次マーカー（`scripts/scheduled-refresh.py` の `MARKERS`）を追加する
6. `python3 collector/check_health.py --source <id>`、`npm run audit:<名前>`、`npm run build`
7. `docs/04-data-design.md`、`docs/09-system-inventory.md`、`/about-data/` を更新する
