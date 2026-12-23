---
name: vuln-scan
description: 依存パッケージや設定の脆弱性を調べるときに使う。
---
1. `npm audit --omit=dev` と `npm audit`
2. 影響するパッケージを `npm ls <名前>` で辿り、build時だけか、配信される成果物に含まれるかを分ける
3. 後方互換な更新を優先する。直接更新できない場合は `package.json` の `overrides`。`--force` は使わない
4. `npm ci` → `npm audit --omit=dev` → `npm run build` → 更新前後の `dist/` を `diff -rq`
5. 秘密情報の混入確認: `git ls-files` に `.env`・鍵・token がないこと。値は出力しない
6. Issue に影響評価と結果を書く。攻撃に使える環境情報は公開 Issue に書かない
