---
paths:
  - "scripts/**"
  - "deploy-datlume.sh"
  - ".github/**"
---
# 運用スクリプト

- 変更前に `docs/05-operations.md` を読む。ロック（update.lock / release.lock）とトランザクション復旧の順序を保つ
- 収集・監査に失敗したデータを公開しない。監査やガードの条件を緩めて通さない
- `deploy-datlume.sh` の件数ガードを回避しない
- 運用Ubuntuの正本は `main` で clean に保つ。定期ジョブは差分があると停止する
- `data/automation/transactions/` を手で消さない。次の実行が復旧に使う
- lockfile を変えたら運用Ubuntuで `npm ci` が必要（#15 が解決するまで）
