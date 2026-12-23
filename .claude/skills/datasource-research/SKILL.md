---
name: datasource-research
description: DATLUMEに追加・変更するデータソースを調査するときに使う。
---
1. 既存Issue、`collector/source_catalog.json`、`docs/04-data-design.md`、`docs/10-data-coverage.md` で重複を確認する
2. 公式提供元を特定し、取得方式の優先順位（API → JSON → CSV → Excel → HTML → PDF → OCR）で選ぶ
3. 利用条件、費用（有料なら採用しない）、認証、更新頻度、収録期間、地域粒度、単位、定義を原典で確認する
4. サンプルを取得し、件数・欠損・文字コード・ヘッダーを確認する。Rawは `data/raw/` に置き、Gitに入れない
5. 調査結果を Issue に書く: URL、条件、確認できたこと、未確認のこと、採否の案
