---
name: data-audit
description: 公開データの数値・件数・鮮度の品質監査をするときに使う。
---
運用Ubuntuなど、収集データがある環境で実行する（Git管理外データがないと失敗する）。

```bash
npm run audit:data
python3 collector/check_health.py
npm run report:update-status
```

上場企業は追加で `npm run validate:listed-financials`、`npm run audit:listed-cross-filing`、`npm run audit:listed-xbrl`。

確認する: 欠損と0の区別、単位、期間、重複、前年との大きな乖離、式の整合（エネルギー総量、灯油の内数）、機関コード、更新日。
失敗は監査条件を緩めず原因を直す。外れ値は原典を確認し、訂正値が確定できなければ欠損にする。
