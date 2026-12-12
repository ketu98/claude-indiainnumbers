"""Niche scout: what is pulling views, likes and comments in our niche right now (read-only YouTube Data API).

Runs in a GitHub workflow (daily before the Short is made, and on demand) with a read-only YouTube Data API key
(repo secret YT_API_KEY, set up by the owner). It only READS public data (search, video and channel statistics, top comments,
and our own channel's public upload stats); it never uploads, edits or comments, and it doesn't use the upload credentials. Claude sessions can't reach YouTube, so they read the report:
research/scout/latest.md (and research/scout/YYYY-MM-DD.json). Queries: channel/scout.json.

Quota: each search costs 100 units (10,000 a day are free); about 16 Shorts + 8 long-form searches + a few cheap lookups per run (~2,500 units).
usage: python3 engine/scout.py [--dry-run]   (--dry-run prints the report instead of writing it)
"""
import datetime as dt, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'research', 'scout')
DRY = '--dry-run' in sys.argv


def youtube():
    """read-only client from a YouTube Data API key (secret YT_API_KEY): public data only, no access to the channel account."""
    from googleapiclient.discovery import build
    return build('youtube', 'v3', developerKey=os.environ['YT_API_KEY'], cache_discovery=False)


def secs(iso):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def chunks(xs, n=50):
    for i in range(0, len(xs), n): yield xs[i:i + n]


def videos(yt, ids):
    out = {}
    for c in chunks(list(ids)):
        for v in yt.videos().list(part='snippet,statistics,contentDetails', id=','.join(c)).execute().get('items', []):
            s = v['statistics']; sn = v['snippet']
            out[v['id']] = {'id': v['id'], 'title': sn['title'], 'channel': sn['channelTitle'], 'channel_id': sn['channelId'],
                            'published': sn['publishedAt'], 'secs': secs(v['contentDetails']['duration']),
                            'views': int(s.get('viewCount', 0)), 'likes': int(s.get('likeCount', 0)), 'comments': int(s.get('commentCount', 0)),
                            'lang': sn.get('defaultAudioLanguage') or sn.get('defaultLanguage') or '', 'tags': sn.get('tags', [])[:12],
                            'desc': sn.get('description', '')[:400]}
    return out


def channels(yt, ids):
    out = {}
    for c in chunks(list(ids)):
        for ch in yt.channels().list(part='statistics,snippet', id=','.join(c)).execute().get('items', []):
            s = ch['statistics']
            out[ch['id']] = {'subs': int(s.get('subscriberCount', 0)), 'videos': int(s.get('videoCount', 0)), 'since': ch['snippet']['publishedAt'][:10]}
    return out


def top_comments(yt, vid, n=5):
    try:
        r = yt.commentThreads().list(part='snippet', videoId=vid, order='relevance', maxResults=n, textFormat='plainText').execute()
        return [re.sub(r'\s+', ' ', t['snippet']['topLevelComment']['snippet']['textDisplay'])[:160] for t in r.get('items', [])]
    except Exception:
        return []


def main():
    cfg = json.load(open(os.path.join(ROOT, 'channel', 'scout.json'), encoding='utf-8'))
    yt = youtube(); now = dt.datetime.now(dt.timezone.utc)
    after = (now - dt.timedelta(days=cfg.get('days', 10))).strftime('%Y-%m-%dT%H:%M:%SZ')
    found = {}
    for q in cfg['queries']:
        r = yt.search().list(part='id', q=q, type='video', videoDuration='short', order='viewCount', publishedAfter=after,
                             regionCode=cfg.get('region', 'IN'), maxResults=cfg.get('per_query', 15)).execute()
        for it in r.get('items', []):
            found.setdefault(it['id']['videoId'], set()).add(q)
    V = videos(yt, found)
    V = {k: v for k, v in V.items() if 0 < v['secs'] <= 180}
    C = channels(yt, {v['channel_id'] for v in V.values()})
    rows = []
    for v in V.values():
        age_d = max(0.25, (now - dt.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).total_seconds() / 86400)
        ch = C.get(v['channel_id'], {})
        v.update(queries=sorted(found[v['id']]), age_days=round(age_d, 1), views_per_day=int(v['views'] / age_d),
                 like_rate=round(100 * v['likes'] / max(1, v['views']), 2), comment_rate=round(100 * v['comments'] / max(1, v['views']), 3),
                 subs=ch.get('subs'), channel_videos=ch.get('videos'), channel_since=ch.get('since'),
                 breakout=bool(ch.get('subs') is not None and v['views'] > 5 * max(ch.get('subs', 0), 1000)))
        rows.append(v)
    rows.sort(key=lambda v: -v['views_per_day'])
    top = rows[:cfg.get('top', 25)]
    for v in top[:cfg.get('comments_for', 6)]:
        v['top_comments'] = top_comments(yt, v['id'])

    # long-form (4–30 min) in the same niche, for the weekly deep dive (LONGFORM.md step 1b)
    longs = []
    if cfg.get('long_queries'):
        lafter = (now - dt.timedelta(days=cfg.get('long_days', 30))).strftime('%Y-%m-%dT%H:%M:%SZ'); lf = {}
        for q in cfg['long_queries']:
            r = yt.search().list(part='id', q=q, type='video', videoDuration='medium', order='viewCount', publishedAfter=lafter,
                                 regionCode=cfg.get('region', 'IN'), maxResults=cfg.get('long_per_query', 25)).execute()
            for it in r.get('items', []):
                lf.setdefault(it['id']['videoId'], set()).add(q)
        LV = {k: v for k, v in videos(yt, lf).items() if 240 <= v['secs'] <= 1800}
        LC = channels(yt, {v['channel_id'] for v in LV.values()})
        for v in LV.values():
            age_d = max(0.25, (now - dt.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).total_seconds() / 86400)
            ch = LC.get(v['channel_id'], {})
            v.update(queries=sorted(lf[v['id']]), age_days=round(age_d, 1), views_per_day=int(v['views'] / age_d),
                     like_rate=round(100 * v['likes'] / max(1, v['views']), 2), comment_rate=round(100 * v['comments'] / max(1, v['views']), 3),
                     subs=ch.get('subs'), breakout=bool(ch.get('subs') is not None and v['views'] > 3 * max(ch.get('subs', 0), 1000)))
            longs.append(v)
        longs.sort(key=lambda v: -v['views_per_day'])
        longs = longs[:cfg.get('long_top', 15)]
        for v in longs[:cfg.get('long_comments_for', 5)]:
            v['top_comments'] = top_comments(yt, v['id'])

    # our own recent Shorts, for the feedback loop
    mine = []
    try:
        up = 'UU' + cfg['our_channel_id'][2:]      # a channel's public uploads playlist
        ids = [i['contentDetails']['videoId'] for i in yt.playlistItems().list(part='contentDetails', playlistId=up, maxResults=15).execute().get('items', [])]
        M = videos(yt, ids)
        for i in ids:
            if i in M:
                v = M[i]; age_d = max(0.25, (now - dt.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).total_seconds() / 86400)
                mine.append({k: v[k] for k in ('id', 'title', 'published', 'secs', 'views', 'likes', 'comments')} | {'age_days': round(age_d, 1)})
    except Exception as e:
        mine = [{'error': str(e)[:200]}]

    rep = {'date': now.strftime('%Y-%m-%d'), 'window_days': cfg.get('days', 10), 'queries': cfg['queries'], 'top': top, 'long': longs, 'ours': mine}
    md = render_md(rep)
    if DRY:
        print(md); return
    os.makedirs(OUT, exist_ok=True)
    json.dump(rep, open(os.path.join(OUT, f"{rep['date']}.json"), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    open(os.path.join(OUT, 'latest.md'), 'w', encoding='utf-8').write(md)
    print(md[:3000])


def render_md(r):
    L = [f"# Niche scout · {r['date']}", '',
         f"Top Shorts in our niche published in the last {r['window_days']} days, ranked by views per day (YouTube Data API, region IN).",
         'Breakout = views more than 5x the channel\'s subscribers (a small channel the algorithm is pushing). Use this to pick the angle,',
         'title, hook and length; copy the formula, never the video. Full data: the dated .json next to this file.', '',
         '| # | Views/day | Views | Likes % | Comm. % | Len | Channel (subs) | Title |', '|---|---|---|---|---|---|---|---|']
    for k, v in enumerate(r['top'], 1):
        subs = f"{v['subs']:,}" if v.get('subs') is not None else '?'
        L.append(f"| {k} | {v['views_per_day']:,} | {v['views']:,} | {v['like_rate']} | {v['comment_rate']} | {v['secs']}s | "
                 f"{v['channel']} ({subs}){' 🔥' if v['breakout'] else ''} | [{v['title'][:70]}](https://youtube.com/shorts/{v['id']}) |")
    L += ['', '## What people comment on the top Shorts', '']
    for v in r['top']:
        if v.get('top_comments'):
            L.append(f"**{v['title'][:70]}** ({v['comments']:,} comments)")
            L += [f"- {c}" for c in v['top_comments']]
            L.append('')
    if r.get('long'):
        L += ['## Long-form in our niche (last 30 days, 4–30 min)', '',
              'For the weekly deep dive. Breakout here = views more than 3x the channel\'s subscribers. Look at the title wording (what people',
              'search), the thumbnail promise, the length, and what the comments argue about.', '',
              '| # | Views/day | Views | Likes % | Comm. % | Len | Channel (subs) | Title |', '|---|---|---|---|---|---|---|---|']
        for k, v in enumerate(r['long'], 1):
            subs = f"{v['subs']:,}" if v.get('subs') is not None else '?'
            L.append(f"| {k} | {v['views_per_day']:,} | {v['views']:,} | {v['like_rate']} | {v['comment_rate']} | {v['secs'] // 60}:{v['secs'] % 60:02d} | "
                     f"{v['channel']} ({subs}){' 🔥' if v['breakout'] else ''} | [{v['title'][:70]}](https://youtube.com/watch?v={v['id']}) |")
        L.append('')
        for v in r['long']:
            if v.get('top_comments'):
                L.append(f"**{v['title'][:70]}** ({v['comments']:,} comments)")
                L += [f"- {c}" for c in v['top_comments']]
                L.append('')
    L += ['Our own numbers in depth (stayed %, retention, subscribers): research/performance/latest.md', '']
    L += ['## Our latest uploads', '', '| Published | Age (days) | Len | Views | Likes | Comments | Title |', '|---|---|---|---|---|---|---|']
    for v in r['ours']:
        if 'error' in v: L.append(f"| error: {v['error']} |"); continue
        L.append(f"| {v['published'][:10]} | {v['age_days']} | {v['secs']}s | {v['views']:,} | {v['likes']} | {v['comments']} | {v['title'][:70]} |")
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    main()
