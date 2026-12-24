# DATLUME Claude Code 移行計画

最終更新: 2026-12-24 / 追跡: #14

## そのまま移行できるもの
- コード、`docs/`、collector、監査、E2E、デプロイスクリプト
- 運用Ubuntuの cron による定期更新（AIに依存しないため変更しない）
- GitHub の Issue / PR 運用

## 設定を整えたもの
- `AGENTS.md`（`CLAUDE.md` はそのシンボリックリンク）、`.claude/rules` `agents` `skills` `settings.json`
- 障害対応手順、開発手順
- ChatGPT 側の定期監視 → `docs/operations/scheduled-tasks.md`（#16）

## 端末の扱い
| 対象 | 扱い |
|---|---|
| CHUWI | 電源投入後に接続を確認した。DATLUME の運用には使わない |
| NAB7 / Dell | 移行の対象外（2026-12-24 所有者判断）。未 push の作業の有無は未確認 |

## 代替手段を使うもの
| 対象 | 方法 |
|---|---|
| Cloudflare の確認 | コネクタがないため運用Ubuntuの認証情報で API を参照する |
| データ監査・release:check・デプロイ・本番確認 | クラウドではなく運用Ubuntuで実行する |

## 移行できない、または未確認
- 古い引き継ぎ書（2026-09-26時点）にしかない情報: 未受領のため未確認。現行資料としては採用しない
- ChatGPT の会話やメモリにだけある知識: 移せない。必要な事項は `docs/` か Issue に書く
- ChatGPT 側の定期タスクの停止: Claude側の動作確認後、所有者の承認を得て所有者が操作する

## セキュリティ上の課題
- GitHub の secret scanning、Dependabot、`main` の保護が無効（#18）
- 端末側の事項は公開リポジトリに書かず、所有者へ直接報告する

## 追加費用
有料サービス・有料APIの追加はない。Claude の定期実行は利用中のプランの利用量を消費する。

## 順序
1. #12 の復旧（データ更新の再開）— 完了
2. 文書と `.claude/` の反映 — 完了
3. 定期監視の稼働確認 — 完了（8:30 と 14:00 の定時起動を確認）
4. 完全移行の判定 — 2026-12-24 に完全移行済みと判定（`claude-environment.md`）
