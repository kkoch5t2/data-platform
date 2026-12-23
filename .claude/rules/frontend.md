---
paths:
  - "src/**"
  - "functions/**"
  - "public/**"
---
# 画面

- 青基調。情報密度を適切に保ち、不要な余白を減らす
- 色は意味として使い、凡例と表示色を一致させる。地図の色分けは区別しやすくする
- グラフは何を示すかが直感的に分かる形にする
- 数字の近くに意味・出典・限界を示す。データがない場合は理由を示す
- PC と幅390px（必要に応じて320px）で確認し、横はみ出し・重なり・読み込み停止・JSエラーがないことを見る
- 共通ヘッダー・フッターは `functions/_shared/navigation.js` `footer.js` の定義を使い、静的ページと Functions で一致させる
- Pages Functions で HTML に埋め込む値は escape し、外部URLは http/https に限る
- 公開URLと `public/_routes.json` の対象を変える場合は、影響を先に整理する
