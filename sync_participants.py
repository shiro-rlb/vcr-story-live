#!/usr/bin/env python3
"""参加者リストを元サイト2件から同期する（新規追加・リンク補完・expected→confirmed昇格）。
取得失敗や件数異常のときは何も変更せず終了する。"""
import json, re, sys, html as H
import urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36'}
CF_URL = 'https://cf-room.com/vcr-story'
YU_URL = 'https://yuruge.jp/article/vcr-story-participants'
SUFFIXES = ['HOLOSTARS English -TEMPUS-', '個人勢・そのほか', 'カラフルピーチ', 'にじさんじ',
            'のりプロ', 'インテンション', 'ネオポルテ', 'ホロスターズ', 'ぶいすぽっ！',
            'ななしいんく', 'ODYSSEY', 'REJECT', 'YUMENOS', 'まじめにヤバシティ', 'Crazy Raccoon']


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', errors='ignore')


def clean(t):
    return H.unescape(re.sub(r'<[^>]+>', '', t)).strip()


def norm(name):
    return re.sub(r'[\s　・.]', '', name or '').lower()


def yt_key(url):
    if not url:
        return None
    m = re.search(r'youtube\.com/(@[^/?]+)', url)
    if m:
        return m.group(1)
    m = re.search(r'youtube\.com/channel/(UC[\w-]+)', url)
    if m:
        return m.group(1)
    m = re.search(r'youtube\.com/(?:c/|user/)([^/?]+)', url)
    if m:
        return '@' + m.group(1)
    return None


def tw_login(url):
    if not url:
        return None
    m = re.search(r'twitch\.tv/([^/?]+)', url)
    return m.group(1).lower() if m else None


def parse_cf(s):
    start = s.find('VCR STORYの参加者一覧')
    end = s.find('初GTA・久しぶり')
    if start < 0:
        return []
    body = s[start:end if end > start else None]
    out, aff = [], None
    for m in re.finditer(r'<h3[^>]*>(.*?)</h3>|<li[^>]*>(.*?)</li>', body, re.S):
        if m.group(1) is not None:
            aff = re.sub(r'（\d+名）', '', clean(m.group(1))).strip()
            continue
        li = m.group(2)
        links = re.findall(r'href="(https?://[^"]*(?:youtube\.com|twitch\.tv)[^"]*)"', li)
        text = clean(li)
        name = re.split(r'YouTube|Twitch|参加を表明', text)[0].strip()
        if not name:
            continue
        status = 'expected' if (aff and 'これから登場が期待される' in aff) else 'confirmed'
        affiliation = None if status == 'expected' else aff
        if status == 'expected':
            for suf in SUFFIXES:
                if name.endswith(suf) and len(name) > len(suf):
                    affiliation = suf
                    name = name[:-len(suf)]
                    break
        out.append({'name': name,
                    'affiliation': affiliation,
                    'youtube_url': next((l for l in links if 'youtube' in l), None),
                    'twitch_url': next((l for l in links if 'twitch' in l), None),
                    'status': status})
    return out


def parse_yu(s):
    out = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
        cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.S)
        if len(cells) < 2:
            continue
        name = clean(cells[0])
        links = [l for l in re.findall(r'href="(https?://[^"]*(?:youtube\.com|twitch\.tv)[^"]*)"', row)
                 if '/watch' not in l]
        if not name or name == '配信者' or not links:
            continue
        out.append({'name': name, 'affiliation': None,
                    'youtube_url': next((l for l in links if 'youtube' in l), None),
                    'twitch_url': next((l for l in links if 'twitch' in l), None),
                    'status': 'confirmed'})
    return out


def resolve_icon(p):
    if p.get('youtube_url'):
        try:
            page = fetch(p['youtube_url'])
            m = re.search(r'https://yt3\.googleusercontent\.com/[^"\' ]+', page)
            if m:
                return re.sub(r'=s\d+-', '=s176-', m.group(0))
        except Exception:
            pass
        if p.get('youtube_key'):
            return 'https://unavatar.io/youtube/' + p['youtube_key']
    if p.get('twitch_login'):
        try:
            u = fetch('https://decapi.me/twitch/avatar/' + p['twitch_login']).strip()
            if u.startswith('http'):
                return u
        except Exception:
            pass
    return None


def main():
    try:
        cf = parse_cf(fetch(CF_URL))
        yu = parse_yu(fetch(YU_URL))
    except Exception as e:
        print('fetch failed, no change:', e)
        return 0
    print('cf-room:', len(cf), 'yuruge:', len(yu))
    if len(cf) + len(yu) < 100:
        print('parsed count too small, no change')
        return 0

    data = json.load(open('participants.json', encoding='utf-8'))
    people = data if isinstance(data, list) else data.get('participants', [])

    by_name = {norm(p['name']): p for p in people}
    by_tw = {p['twitch_login']: p for p in people if p.get('twitch_login')}
    by_yt = {p['youtube_key']: p for p in people if p.get('youtube_key')}

    added = upgraded = filled = 0
    for src in cf + yu:
        tw, yt = tw_login(src['twitch_url']), yt_key(src['youtube_url'])
        q = by_name.get(norm(src['name'])) or (by_tw.get(tw) if tw else None) \
            or (by_yt.get(yt) if yt else None)
        if q is None:
            q = {'name': src['name'], 'affiliation': src['affiliation'],
                 'youtube_url': src['youtube_url'], 'twitch_url': src['twitch_url'],
                 'status': src['status'], 'twitch_login': tw, 'youtube_key': yt,
                 'icon_url': None}
            q['icon_url'] = resolve_icon(q)
            people.append(q)
            by_name[norm(q['name'])] = q
            if tw:
                by_tw[tw] = q
            if yt:
                by_yt[yt] = q
            added += 1
            print('added:', q['name'], q['status'])
            continue
        if q.get('status') == 'expected' and src['status'] == 'confirmed':
            q['status'] = 'confirmed'
            upgraded += 1
            print('upgraded:', q['name'])
        for f in ('affiliation', 'youtube_url', 'twitch_url'):
            if not q.get(f) and src.get(f):
                q[f] = src[f]
                filled += 1
        if not q.get('twitch_login') and tw:
            q['twitch_login'] = tw
        if not q.get('youtube_key') and yt:
            q['youtube_key'] = yt
        if not q.get('icon_url'):
            q['icon_url'] = resolve_icon(q)

    print('total', len(people), 'added', added, 'upgraded', upgraded, 'filled', filled)
    if added or upgraded or filled:
        if isinstance(data, list):
            json.dump(people, open('participants.json', 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
        else:
            data['participants'] = people
            json.dump(data, open('participants.json', 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
