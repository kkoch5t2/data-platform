---
name: deploy-production
description: 本番（Cloudflare Pages datlume）へ反映するときに使う。本番を変えるので、依頼または承認がある場合に限る。
---
通常の経路は、`main` へのマージ後に運用Ubuntuの定期ジョブが公開する。急ぐ場合は運用Ubuntuで手動実行する。

```bash
cd "$HOME/Sites/public-market-data"
git status --porcelain            # 空であること
bash scripts/daily-refresh.sh     # 収集 → 監査 → build → ローカルE2E → push → deploy → 本番照合 → 本番E2E
```

- 長時間かかるので、切断されても続くように起動し、`data/automation/logs/<日付>.log` を追う
- lockfile を変えた場合は先に `npm ci`（`release.lock` を取得して実行する）
- `deploy-datlume.sh` を直接使うのは、full build と監査が済んでいる場合だけ
- 失敗したら `data/automation/logs/failures.log` の step を確認し、incident-response スキルへ
- 反映後は production-check スキルを実行する
