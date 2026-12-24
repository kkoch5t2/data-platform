# DATLUME の Claude Code 環境

最終更新: 2026-12-24 / 追跡: #14

## 構成
| 種類 | 場所 | 内容 |
|---|---|---|
| 共通ルール | `AGENTS.md`（`CLAUDE.md`） | 目的、構成、守ること、完了条件、報告 |
| 詳細ルール | `.claude/rules/` | issues-and-git、security（常時）、data-quality、frontend、operations（対象ファイルを扱うとき） |
| サブエージェント | `.claude/agents/` | data-engineer、qa-engineer、security-engineer、frontend-engineer、data-analyst、devops-engineer |
| 手順 | `.claude/skills/` | datasource-research、new-collector、data-audit、e2e、release-check、deploy-production、production-check、vuln-scan、github-issue、incident-response |
| 権限 | `.claude/settings.json` | 秘密ファイルの読み取りと force push を拒否。`main` への push とデプロイは確認 |

手順書: 開発 `docs/development/development-guide.md`、QA `docs/06`、デプロイ `docs/05` と deploy-production、障害 `docs/operations/incident-response.md`、セキュリティ `docs/08`。

サブエージェントは担当ファイルを分けている。同じファイルに触る作業は並行させず、主担当のセッションが調整する。

`.claude/settings.json` の allow は、そのフォルダを信頼した後に有効になる。権限ルールはコマンドの書き方を変えると一致しないため、境界の保証にはならない。

## MCP
リポジトリに `.mcp.json` は置かない（接続先URLと認証情報を公開リポジトリに書かないため）。接続は Claude のアカウント側のコネクタで管理する。一覧は `current-state.md`。

## 運用の始め方
1. このリポジトリで Claude Code を開く（運用作業は運用Ubuntuのコネクタを使う）
2. 依頼は目的を伝えればよい。Claude は Issue を確認し、ルールと skills に従って進める
3. 定期監視は `docs/operations/scheduled-tasks.md`
4. 承認が必要なのは、削除・失効・停止・公開設定・DNS・課金など戻せない操作

## 移行判定（2026-12-24 14:20 JST）
**完全移行済み。** 依頼の Phase 7 の条件（開発、GitHub、データ処理、QA、MCP、運用機への接続、Cloudflare確認、デプロイ、障害手順、恒久ルール、引き継ぎ）と定期監視の定時起動を、下の表のとおり確認した。限定監視の 0:00 の枠は、同じ定期タスクだが定時起動の実績がまだない。

移行後も残る運用上の課題: 単体テスト2件の失敗（#17）、JETRO・仙台市の取得失敗（#6）、依存の自動反映（#15）、GitHub の保護設定（#18）。

## 動作検証
| 操作 | 結果 | 確認した内容 |
|---|---|---|
| リポジトリ読み取り・Git状態 | 成功 | クラウドと運用Ubuntu |
| ファイル編集・commit・push | 成功 | PR #13 |
| 単体テスト | 一部失敗 | `test_youtube_topics` 2件（#17） |
| build | 成功 | クラウド。依存修正の前後で `dist/` 一致 |
| Issue の参照・作成・更新 | 成功 | #14、#15、#17、#18 の作成 |
| PR の作成・マージ | 成功 | PR #13 |
| サブエージェントと skills の読み込み | 成功 | クラウド（2.1.357）と運用Ubuntu（2.1.326）で6エージェントと10 skillsを確認 |
| サブエージェントの実行 | 成功 | 運用Ubuntu（Claude Code 2.1.326）で qa-engineer を呼び出し、担当範囲の応答を確認 |
| Cloudflare の状態確認 | 成功 | 運用Ubuntu経由の読み取り |
| データ監査・build・デプロイ・本番照合 | 成功 | 運用Ubuntuで日次更新を手動実行（データ commit 913635d、#12） |
| 本番E2E | 成功 | 10スイート。日次実行中の1回は防災タイルの読み込み待ちで失敗し、再実行で成功（#11） |
| 日次の定期実行と成功記録 | 成功 | 2026-12-24 07:06 に記録。本番照合とコミット一致（#12 を完了） |
| 週次監査 | 成功 | 2026-12-24 03:48 |
| 定期監視（総合 8:30）の定時起動 | 成功 | 2026-12-24 08:32 に自動起動し、10項目を実行 |
| 定期監視（限定）の定時起動 14:00 | 成功 | 2026-12-24 14:02 に自動起動。新規・悪化・復旧なし（#16） |
| 定期監視（限定）の定時起動 0:00 | 未確認 | 初回は 2026-12-25 0:00 |
| CHUWI への接続 | 成功 | 電源投入後（NAB7 と Dell は移行の対象外） |
