---
name: production-check
description: 本番 https://datlume.com/ の状態と反映結果を確認するときに使う。
---
ネットワーク上 datlume.com に届く環境（運用Ubuntuなど）で実行する。届かない場合は未確認と書く。

1. 運用Ubuntu: `data/automation/last-success-date`、`last-production-verification.json`、`logs/failures.log`
2. `python3 scripts/verify-production.py --dist dist --base-url https://datlume.com`（dist がそのデプロイの build の場合のみ）
3. `E2E_BASE_URL=https://datlume.com npm run e2e:deep`（PC と 390px）
4. 画面の更新日が期待どおりか

プレビューURLだけで本番確認済みとしない。
