---
name: github-issue
description: 課題を見つけた、着手する、解決したときの GitHub Issue 操作に使う。
---
1. 検索: `gh api "repos/kkoch5t2/data-platform/issues?state=all&per_page=100"`（`gh issue list --state all --search <語>` も可）
2. 同じ課題があればコメントで状況・検証結果を追記する。なければ作成する
3. 本文: 背景 / 問題 / 影響範囲 / 対応方針 / 完了条件（チェックリスト）
4. 定期監視の追記は、状況が変わらない間は1日1回までにまとめる
5. 閉じるのは完了条件を検証した後。検証内容をコメントに残す

コメントにも秘密情報と端末の接続情報を書かない。
