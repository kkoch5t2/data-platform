# DATLUME 開発手順

最終更新: 2026-12-24

## 必要な環境
- Node.js 22.23.4 以上（運用は NVM の 22.23.5）、npm 10
- Python 3。追加ライブラリは `collector/requirements-*.txt` ほか、Excel/PDF を扱う collector は openpyxl などを使う
- Playwright と Chromium（`npm ci` 後に `npx playwright install chromium`。用意済みの環境では不要）

## どこで何ができるか
| 作業 | クラウドの Claude Code | 運用Ubuntu |
|---|---|---|
| コード修正、テスト、build | できる | できる |
| `audit:data` / `release:check` | できない（収集データがGit管理外） | できる |
| 収集 | 公式サイトへの通信とキーがある範囲 | できる |
| 本番 datlume.com の確認 | 環境のネットワーク設定で遮断される場合がある | できる |
| デプロイ | できない（認証情報を置かない） | できる |

## 流れ
1. Issue を確認する
2. `claude/<内容>` などの作業ブランチを `origin/main` から作る。運用Ubuntuの正本では切り替えず、別の worktree を使う
3. 実装と対象テスト
4. `npm ci && npm audit --omit=dev && npm run build`
5. PR（Issue番号、確認した範囲、未確認の範囲を書く）
6. CI 成功後にマージし、release-check / deploy-production / production-check の順に進める

## テスト
```bash
for f in scripts/test-*.py; do python3 "$f"; done
python3 -m collector.test_market_classifier
python3 -m collector.test_youtube_topics
node scripts/test-e2e-navigation.cjs
node scripts/test-hazard-tiles.mjs
```
現状の失敗と未整備は #17。
