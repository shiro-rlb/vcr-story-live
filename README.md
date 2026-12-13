# VCR STORY 参加者配信一覧（非公式）

VCR STORY（VAULTROOM × Crazy Raccoon スト鯖、2026-12-13開幕）の参加者と配信先の一覧サイト。非公式ファンサイト。

## 構成
- `index.html` … サイト本体（検索・所属フィルタ・配信中表示）
- `participants.json` … 参加者データ（名前／所属／youtube_url／twitch_url／icon_url／status）
- `live.json` … 配信中判定結果（GitHub Actions が約10分おきに更新）
- `check_live.py` … 配信中判定スクリプト（Twitch: decapi.me uptime、YouTube: チャンネル/live → watch ページの isLiveNow 確認）

## 参加者の追加・修正
`participants.json` に1件追加して push するだけ。形式：
```json
{"name": "名前", "affiliation": "所属 or null", "youtube_url": "https://www.youtube.com/@handle or null",
 "twitch_url": "https://www.twitch.tv/login or null", "status": "confirmed",
 "twitch_login": "login or null", "youtube_key": "@handle or UC... or null", "icon_url": "アイコンURL or null"}
```
status は `confirmed`（参加確認済み）か `expected`（登場期待）。

## 出典
参加者情報は CF/Room・ゆるゲーのまとめを参照。公式の参加者一覧は未発表。
