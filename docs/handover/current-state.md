# DATLUME 現状調査（ChatGPT → Claude Code 移行）

調査日: 2026-12-24 JST / 対象: `main` d683669（調査開始時点）

「確認」は実環境で見たもの、「未確認」は見ていないもの。公開リポジトリのため、端末の接続情報と秘密情報の所在の詳細は書かない。

## 古い引き継ぎ書の扱い
所有者の方針（2026-12-24）: 「引き継ぎ書20260926時点.txt」は現行の運用資料として採用しない。現状を正とし、現在も有効な恒久方針だけを `AGENTS.md`、`.claude/`、`docs/` に取り込む。古い数値・パス・環境・完了状況は事実として転記しない。

このファイルは受け取っておらず、**内容は未読**。取り込んだ方針は所有者の依頼文に書かれたもの。ファイルにしかない情報と、ファイルと現状の突き合わせは未確認。

依頼文が古い資料の内容として挙げた点と現状の比較:

| 依頼文の記載 | 現状 |
|---|---|
| 主なコマンド（release:check、e2e、audit:data、audit:html など） | `package.json` にすべて存在する |
| 監査スクリプト3本（生成HTML、データ整合、e2e-deep） | 存在する |
| 上場企業分析機能の「構想」 | 大部分が実装済み（下の表） |
| Ubuntu の開発ディレクトリ | 運用機に存在し、`main` と一致 |
| Windows の開発ディレクトリ | 未確認（Windows機は移行の対象外） |
| GEPS の T2、灯油の内数などの品質上の注意 | 現行コードに反映されていることを確認（`import_geps.py`、`audit-data-integrity.py`） |

## 構成（確認）
```
公式データ/API/Web
  → collector/（Python, source_catalog.json に35ソース）
  → data/raw, data/public_it.db（SQLite）, 正規化データ  ※運用Ubuntu, Git管理外
  → src/data, public/data（JSON）
  → Astro 7.4.13 静的生成 + sitemap
  → Cloudflare Pages（datlume）+ Pages Functions（上場・未上場・調達の企業詳細）
```
- フロント: Astro、ECharts 6、MapLibre GL JS
- 保存形式は JSON と SQLite。Parquet と DuckDB はリポジトリ内で使われていない
- 監査: `scripts/audit-*.py`、E2E: `scripts/e2e-*.cjs`、デプロイ: `deploy-datlume.sh`
- 公開経路と更新手順は `docs/02`〜`docs/05`、画面とcollectorの対応は `docs/09`

## GitHub（確認）
- 公開リポジトリ。既定ブランチ `main`、ブランチ保護とルールセットはなし
- CI は `.github/workflows/ci.yml` の Build check（`npm ci` → `npm audit --omit=dev` → `npm run build`）のみ。2026-12-10 の途中から失敗していた
- Dependabot alerts と secret scanning は無効。Actions の Secrets は未確認（この環境から参照できない）
- 調査開始時の open Issue: #6（取得失敗）、#11（本番E2Eの一時エラー）、#12（日次更新の停止）。open PR はなし
- closed Issue: #1、#3、#4、#5。merged PR: #2、#7〜#10
- ブランチは `main` のほか作業済みの11本が残っている

## 調査後の変化（2026-12-24 08:50 JST）
- 日次更新は復旧した（#12 完了）。調達 855,913件、最終日 2026-12-23
- 週次監査も成功（2026-12-24 03:48）
- 依存監査の失敗がなくなり、CI は成功している
- 定期監視は Claude の定期タスクへ移行した（`docs/operations/scheduled-tasks.md`）
- JETRO全国・地方と仙台市の取得失敗は継続（#6）

## 発生中の問題（調査開始時）
- 日次更新の最後の成功は 2026-12-10。`npm audit` 6件で `release:check` が停止（#12、PR #13 で修正）
- 週次監査は日次の保留トランザクションのため SKIP。最後の成功は 2026-12-06
- JETRO全国・地方は10月中旬から前回データを保持、仙台市も取得失敗が継続（#6）
- 話題のトピック更新は継続して公開されていた

## 開発PC（確認）
| 端末 | 状態 | 役割 |
|---|---|---|
| BMAX B4 Turbo（Ubuntu 24.04） | 接続成功 | 運用と開発の正本。cron が稼働。Node 22.23.5（定期ジョブ）、Python 3.12 |
| CHUWI LarkBox X（Ubuntu） | 調査時は電源オフ。電源投入後に接続成功 | DATLUME の checkout はない |
| MINISFORUM NAB7（Windows） | 移行の対象外 | 運用に不要 |
| Dell Inspiron 5405（Windows） | 移行の対象外 | 運用に不要 |

- DATLUME の運用は BMAX だけで完結するため、Windows 2台は対象外にした（2026-12-24 所有者判断）。2台に未 push の作業があるかは確認していない
- 運用Ubuntuの正本は `main` と一致し差分なし。過去の作業用 worktree が多数あり、1つに未コミット変更がある（保全し、触っていない）
- cron: 日次（6〜13時・15〜23時と起動時）、トピック（14〜23時）、週次監査（03:30）、Search Console レポート（09:30）。同じ crontab に他プロジェクトもある
- DATLUME データの定期バックアップは、SQLite の日次7世代以外は確認できていない

## Cloudflare（確認、読み取りのみ）
- Pages プロジェクト `datlume`、本番ブランチ `main`、Git連携なし（直接アップロード）
- 環境変数・バインディングなし。直近10件のデプロイは成功
- `datlume.com` と `www.datlume.com` が有効。ゾーンは Free プラン
- Bot対策とWAFの方針は `docs/08`。現在の設定値との照合は未確認
- APIトークンの権限範囲は未確認

## 本番（一部確認）
- 運用Ubuntuから: トップ200、www/http/pages.dev は `datlume.com` へ301、404・robots.txt・sitemap.xml・favicon は正常、canonical あり
- ブラウザ表示（PC/スマホ）、下層ページ、JSエラーは調査時点で未確認
- クラウドの Claude Code からはネットワーク設定で遮断される

## MCP・外部接続
| 接続 | Claude から | 書き込み | 用途 |
|---|---|---|---|
| 運用Ubuntu コネクタ | 利用可 | 可 | コマンド、ファイル、プロセス |
| CHUWI コネクタ | 利用可（電源投入後） | 可 | DATLUME の運用では使わない |
| GitHub | 利用可 | 可 | Issue、PR、マージ（リポジトリ設定と Secrets は不可） |
| SwitchBot | 利用可 | 可 | Ubuntu 2台の電源 |
| Cloudflare | コネクタなし | — | 運用Ubuntu経由の API で参照 |

ChatGPT 側に登録されていた接続の一覧は入手していないため、対応漏れの有無は未確認。

## 上場企業分析の実装状況
| 区分 | 内容 |
|---|---|
| 実装済み | JPXマスタとEDINETコードの対応、有報の取得（変換CSV、XBRLフォールバック）、正規化（連結優先、IFRS概念の対応）、外れ値・前期値照合の監査、企業詳細、2〜5社比較、業種、ランキング、銀行・保険の表示名の区別 |
| 一部 | セグメント収益性、主要株主（検証できた企業のみ）、イベント表示（`docs/listed-companies-prd-notes.md`） |
| 未実装 | 年代別の年収分布、採用・離職の内訳、資本関係ネットワーク、株価データ連携 |

区分はコードと設計メモの確認による。数値の原典照合は今回行っていない。

## テスト（クラウド環境、2026-12-24）
- `npm run build` 成功（このcloneには収集データがないため、企業詳細などを含まない336ページ）
- `scripts/test-*` は15本と Node の2本が成功。`collector.test_market_classifier` 成功
- `collector.test_youtube_topics` は4件中2件失敗（#17）
- `audit:data`、`audit:html`、E2E はこの環境では未実行
