---
name: release-check
description: マージやデプロイの前に、リリースできる状態かを確認するときに使う。
---
1. `git status` が clean で、対象の Issue と PR が分かっている
2. `git diff origin/main...HEAD` を読み、生成データ・秘密情報・個人パスがないことを確認する
3. `npm ci && npm audit --omit=dev`
4. 変更領域の `scripts/test-*` と監査
5. データがある環境で `npm run release:check`。ない環境では `npm run build` まで行い、データ監査は未確認と書く
6. e2e スキルで PC / 390px
7. CI（Build check）が成功している
8. 戻し方を確認する: コードは revert PR、配信は Cloudflare の直前のデプロイ
