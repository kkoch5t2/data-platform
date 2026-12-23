---
name: incident-response
description: 更新停止、ビルドやデプロイの失敗、本番表示の異常などの障害に対応するときに使う。
---
`docs/operations/incident-response.md` の手順に従う。
1. 影響を確認する（本番は表示できるか、データはいつのものか）
2. `data/automation/logs/failures.log` で job と step を特定する
3. 既存 Issue を探して更新する
4. 正常データを壊さず原因を直す。監査・ガードは緩めない
5. 定期ジョブの成功と本番確認まで追う
