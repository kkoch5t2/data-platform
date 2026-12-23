---
name: e2e
description: ブラウザでのPC/スマホの表示確認（E2E）を実行するときに使う。
---
```bash
npm run build
npx wrangler pages dev dist --port 8788 --compatibility-date 2026-10-01   # 別プロセスで起動。Functions も動く
E2E_BASE_URL=http://127.0.0.1:8788 npm run e2e:smoke
E2E_BASE_URL=http://127.0.0.1:8788 npm run e2e:deep
```

領域別: `npm run e2e:agriculture` `e2e:jma-weather` `e2e:public-transport` `e2e:workplace` など（`package.json` 参照）。
`E2E_ONLY=/,/procurement/` で対象を絞れる。絞った場合は、絞った範囲だけを確認済みと報告する。

確認する: HTTP、title、h1、favicon、canonical、ロゴ、画像、undefined、NaN、表、KPI、横スクロール、読み込み停止、JSエラー、HTTPエラー。PC と 390px の両方。
終わったら起動した dev サーバーを止める。
