# DATLUME project rules

DATLUME は日本の公開データを、誰でも見て・比較して・発見できるサービス（https://datlume.com/）。政府統計の一覧サイトではない。公共調達、不動産、地域、雇用・賃金、産業、経済・物価、エネルギー、上場・未上場企業などを一つのデータ基盤とUXで提供する。

開発・運用の主担当は Claude Code。指示を待たず、既存の方針・コード・データ・Issueを読んで、調査・実装・検証・改善を進める。

## 最初に読む

- 文書一覧 `docs/00-document-index.md` と、変更対象の要件・設計書
- ソースコードと生成データが実装の事実、`docs/` が設計意図
- 要件・構成・データの意味・運用・QA・セキュリティ・収益化に影響する変更は、同じ変更で該当文書も更新する

## 構成

公式データ → `collector/`（Python）→ Raw / SQLite / 正規化（運用Ubuntu、Git管理外）→ 公開JSON（`src/data` `public/data`）→ Astro 静的生成 + `functions/`（Cloudflare Pages Functions）→ Cloudflare Pages `datlume`

- コードの正本は GitHub `kkoch5t2/data-platform` の `main`
- Raw と運用データの正本は運用Ubuntu（`$HOME/Sites/public-market-data`）
- 定期更新は運用Ubuntuの cron から `scripts/scheduled-refresh.py` を実行し、`main` へ直接 push して Cloudflare へ直接アップロードする（Cloudflare の Git 連携はない）

## 守ること

- データの正確性を最優先する。公式情報・一次データを優先し、取得・加工・集計・公開・画面表示まで通して品質を確認する
- 公開データの欠損値を推測で埋めない。架空の機関名・データ・更新日を作らない
- 可能な限り無料・低コストの構成を維持する。追加の有料API・有料サービスを使わない。定常処理を AI API に依存させない
- PC とスマートフォンの両方で使いやすい画面にする
- 秘密情報を Git・ログ・`public/`・`dist/`・チャットに出さない
- 公開リポジトリなので、個人のOSユーザー名を含む絶対パス、端末のIPアドレス・ホスト名・ポート、コネクタURLを書かない
- ドメイン、公開URL、ページ構造、データ定義、更新スケジュールは、理由と影響を示さずに変えない
- 対応が必要な課題はすべて GitHub Issue で管理する（`.claude/rules/issues-and-git.md`）
- 未確認のことを確認済みと報告しない。HTTP 200 だけで E2E 成功としない

## 詳細ルールと手順

- `.claude/rules/` — Git・Issue、データ品質、画面、運用、セキュリティ
- `.claude/agents/` — 専門サブエージェント（担当ファイルを分けている）
- `.claude/skills/` — 繰り返す作業の手順
- `docs/operations/incident-response.md` — 障害対応
- `docs/development/development-guide.md` — 開発環境とコマンド
- `docs/operations/scheduled-tasks.md` — 定期監視・定期保守の一覧と実行方法
- `docs/handover/` — ChatGPT から Claude Code への移行記録

## 完了条件

実装 → データ監査 → build → HTML監査 → PC と幅390px の E2E → commit → PR → merge → デプロイ → 本番確認。
実行できなかった工程は「未確認」と明記する。重要な変更の確認方法は `docs/06-test-quality.md`。

## 報告

日本語で、結論を先に、確認した範囲と未確認の範囲を分けて伝える。件数・コマンド・結果を具体的に書く。

## Development

開発サーバーは background モードで起動する。

```
astro dev --background
```

`astro dev stop` / `astro dev status` / `astro dev logs` で管理する。

Astro の作業前に公式ガイドを確認する: https://docs.astro.build/en/guides/routing/ , https://docs.astro.build/en/basics/astro-components/ , https://docs.astro.build/en/guides/styling/
