#!/usr/bin/env python3
"""VCR STORY 参加者の配信中判定。participants.json を読み live.json を書く。
Twitch: decapi.me uptime（"offline" を含まなければ配信中）
YouTube: チャンネル/live ページの canonical が watch?v= かつ "isLive":true なら配信中
"""
import json, re, subprocess, concurrent.futures, datetime, os

BASE = os.path.dirname(os.path.abspath(__file__))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "Chrome/120 Safari/537.36")

def curl(args, timeout=25):
    try:
        r = subprocess.run(['curl', '-s', '-m', str(timeout)] + args,
                           capture_output=True, text=True)
        return r.stdout
    except Exception:
        return ''

def check_twitch(login):
    if not login:
        return None
    out = curl(['https://decapi.me/twitch/uptime/' + login], 15).strip()
    if not out:
        return None
    return 'offline' not in out.lower()

def check_youtube(p):
    url = p.get('youtube_url')
    if not url:
        return None
    live_url = url.rstrip('/') + '/live'
    html = curl(['-A', UA, '-H', 'Accept-Language: ja', live_url], 25)
    if not html:
        return None
    m = re.search(r'<link rel="canonical" href="https://www\.youtube\.com/watch\?v=([\w-]+)"', html)
    if not m:
        return False
    # 予約枠（upcoming）も canonical が watch になるため、watch ページで isLiveNow を確認する
    watch = curl(['-A', UA, '-H', 'Accept-Language: ja',
                  'https://www.youtube.com/watch?v=' + m.group(1)], 25)
    if '"isLiveNow":true' in watch:
        return 'https://www.youtube.com/watch?v=' + m.group(1)
    return False

def check(p):
    tw = check_twitch(p.get('twitch_login'))
    yt = check_youtube(p)
    entry = {}
    if yt:
        entry['youtube'] = yt
    if tw:
        entry['twitch'] = True
    return p['name'], entry

def main():
    ps = json.load(open(os.path.join(BASE, 'participants.json'), encoding='utf-8'))
    live = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for name, entry in ex.map(check, ps):
            if entry:
                live[name] = entry
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    out = {'updated_at': now.isoformat(timespec='seconds'), 'live': live}
    with open(os.path.join(BASE, 'live.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"live: {len(live)} / {len(ps)}  at {out['updated_at']}")

if __name__ == '__main__':
    main()
