# DATLUME 障害対応手順

最終更新: 2026-12-24

## 重大度
| 重大度 | 状態 | 目安 |
|---|---|---|
| 高 | 本番が表示できない、誤った数値を公開している、秘密情報の漏えい | すぐ対応し、すぐ報告する |
| 中 | 日次更新が止まりデータが古くなる、監査やCIが失敗し続ける | 当日中に原因を特定する |
| 低 | 一部ソースの取得失敗（前回正常データを保持している） | Issueで継続管理する |

## 手順
1. **影響確認**: 本番の表示、`data/automation/last-success-date`、`npm run report:update-status`
2. **原因特定**: `data/automation/logs/failures.log`（job・step・コマンド）→ 同じ日の `logs/<日付>.log`。週次は `weekly-audit-logs/`
3. **Issue**: 既存を検索して更新。なければ作成
4. **復旧**: 原因を直す。次回の定期実行か手動実行で確認する
5. **確認**: ジョブの成功記録、本番照合、本番E2E
6. **記録**: Issueに原因・対応・検証結果・再発防止を書いて閉じる

## してはいけないこと
- 監査・件数ガードを緩めて公開する
- `data/automation/transactions/` やロックを手で消す（次回の実行が自動で復旧する）
- 運用Ubuntuの未コミット変更や worktree を消す
- push 済みの公開データ履歴を巻き戻す

## 代表的な事象
| step / 症状 | 確認 |
|---|---|
| `release-check`（npm audit） | `npm audit --omit=dev`。vuln-scan スキル。例: #12 |
| 調達ソースの取得失敗 | 公式サイトの応答。前回正常データの保持を確認。例: #6 |
| `production-e2e` の一時的なネットワークエラー | 再実行で確認。例: #11 |
| `git status` が clean でない | 差分の出所を確認する。破棄しない |
| 週次監査が SKIP し続ける | 日次の保留トランザクションがある。日次を先に復旧する |
| Cloudflare deploy 失敗 | `last-production-verification.json`。次回の実行が再試行する |

## 切り戻し
- コード: revert の PR を作る
- 配信: Cloudflare Pages の直前の正常デプロイへ戻す（本番操作なので承認を得る）
- データ: `data/backups/` の SQLite（日次、7日分）

## 監視
定期監視・定期保守の一覧と実行方法は `docs/operations/scheduled-tasks.md`。
