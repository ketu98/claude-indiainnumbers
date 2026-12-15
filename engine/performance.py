"""Feedback loop: how did each of our videos actually do? (YouTube Analytics API, read-only)

Runs as the last step of .github/workflows/youtube.yml (which already holds the channel's sign-in), at most every 6 hours.
For every live episode it reads, once it is 48 hours old and again daily until day 7:
  Shorts:    views, stayed-to-watch % (engaged views ÷ views, the API's version of Studio's "Stayed to watch"),
             average % watched, likes, comments, shares, subscribers gained, share of views from the Shorts feed.
  Long-form: views, average view duration and %, retention at 30 s and at the half-way point, the biggest drop
             (and which chapter it falls in), subscribers gained, and where the views came from (search, suggested, browse).
Then it scores every Short, groups the results by format and category (from episodes/LOG.md), and writes
research/performance/latest.md (what to repeat, what to avoid) + research/performance/data.json.
RUNBOOK.md step 1b and LONGFORM.md step 1b read it before every new video.

It only READS analytics. It never uploads, edits, comments or changes anything on YouTube.
If the sign-in can't read analytics (scope missing or the YouTube Analytics API not enabled in the Google Cloud project),
it falls back to public numbers (views, likes, comments) and says so at the top of latest.md (fix: channel/YOUTUBE_SETUP.md, step 7).

usage: python3 engine/performance.py [--dry-run] [--force]   (--force ignores the 6-hour throttle; --dry-run prints, writes nothing)
Needs env YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
"""
import datetime as dt, glob, json, os, re, statistics, sys
from quality_gate import lane_of

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'research', 'performance')
DATA = os.path.join(OUT, 'data.json')
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(dt.timezone.utc)
DRY, FORCE = '--dry-run' in sys.argv, '--force' in sys.argv
MIN_AGE_H, FINAL_AGE_D, EVERY_H = 48, 7, 6
# Shorts: thresholds on stayed % = engaged views ÷ views from the API. It reads ~10 points LOWER than Studio's "Stayed to watch"
# (Dec 2026: Ep 23 Studio 58% → API 48%, Ep 22 Studio 11% → API 8%), so Studio's 55 / 40 become 45 / 30 here.
GOOD, BAD = 45.0, 30.0
COMPLETE = 0.85   # the Analytics API runs 1–2 days behind public counts: judge a video only once it has >= 85% of its public views


def log(*a): print(*a, flush=True)


# ---------------------------------------------------------------- clients
def creds():
    from google.oauth2.credentials import Credentials
    # scopes=None: refresh with whatever the owner granted (upload + youtube, plus yt-analytics.readonly once added)
    return Credentials(None, refresh_token=os.environ['YT_REFRESH_TOKEN'], token_uri='https://oauth2.googleapis.com/token',
                       client_id=os.environ['YT_CLIENT_ID'], client_secret=os.environ['YT_CLIENT_SECRET'])


def clients():
    from googleapiclient.discovery import build
    c = creds()
    return build('youtube', 'v3', credentials=c, cache_discovery=False), build('youtubeAnalytics', 'v2', credentials=c, cache_discovery=False)


def secs(iso):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


# ---------------------------------------------------------------- episodes
def is_long(E): return E.get('kind') == 'long' or bool(E.get('chapters')) or (E.get('github') or {}).get('kind') == 'long'


def log_rows():
    """episodes/LOG.md → {ep: {'category', 'format', 'kind'}}"""
    out = {}
    for line in open(os.path.join(ROOT, 'episodes', 'LOG.md'), encoding='utf-8'):
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        if len(c) >= 5 and c[0].isdigit():
            out[int(c[0])] = {'category': c[2], 'format': c[3], 'kind': c[4]}
    return out


def live_episodes():
    L = log_rows(); eps = []
    for epj in glob.glob(os.path.join(ROOT, 'episodes', '*', 'episode.json')):
        E = json.load(open(epj, encoding='utf-8')); u = E.get('upload') or {}
        if not (u.get('video_id') and u.get('published')) or u.get('cancelled'): continue
        pub = dt.datetime.fromisoformat(u.get('publish_at') or u['published'].replace(' ', 'T') + '+05:30')
        n = int(E['ep']); meta = L.get(n, {})
        eps.append({'ep': n, 'video_id': u['video_id'], 'url': u.get('url'), 'title': E.get('title', ''), 'published': pub,
                    'long': is_long(E), 'lane': lane_of(E), 'format': E.get('format') or meta.get('format', ''), 'category': meta.get('category', ''),
                    'chapters': (E.get('github') or {}).get('chapters') or [],
                    'guess': ((E.get('research') or {}).get('guess_test') or {}).get('most_people_guess', '')})
    return sorted(eps, key=lambda e: e['ep'])


# ---------------------------------------------------------------- analytics
def q(ya, vid, start, metrics, dims=None):
    kw = dict(ids='channel==MINE', startDate=start, endDate=NOW.strftime('%Y-%m-%d'), metrics=metrics, filters=f'video=={vid}')
    if dims: kw['dimensions'] = dims
    r = ya.reports().query(**kw).execute()
    head = [h['name'] for h in r.get('columnHeaders', [])]
    return [dict(zip(head, row)) for row in r.get('rows', []) or []]


def measure(yt, ya, e, duration):
    start = (e['published'] - dt.timedelta(days=1)).strftime('%Y-%m-%d')   # analytics days are US Pacific
    base = 'views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained'
    try:
        rows = q(ya, e['video_id'], start, base + ',engagedViews')
    except Exception as x:
        if 'engagedViews' not in str(x) and '400' not in str(x): raise
        rows = q(ya, e['video_id'], start, base)
    m = rows[0] if rows else {}
    views = int(m.get('views', 0) or 0)
    r = {'views': views, 'likes': int(m.get('likes', 0) or 0), 'comments': int(m.get('comments', 0) or 0),
         'shares': int(m.get('shares', 0) or 0), 'subs_gained': int(m.get('subscribersGained', 0) or 0),
         'avg_view_s': round(float(m.get('averageViewDuration', 0) or 0), 1), 'avg_view_pct': round(float(m.get('averageViewPercentage', 0) or 0), 1),
         'watch_min': round(float(m.get('estimatedMinutesWatched', 0) or 0), 1), 'secs': duration}
    if m.get('engagedViews') is not None and views:
        r['stayed_pct'] = round(100 * float(m['engagedViews']) / views, 1)
    src = {s['insightTrafficSourceType']: int(s['views']) for s in q(ya, e['video_id'], start, 'views', 'insightTrafficSourceType')}
    tot = sum(src.values()) or 1
    r['sources'] = {k: round(100 * v / tot) for k, v in sorted(src.items(), key=lambda kv: -kv[1]) if v}
    if e['long'] and duration:
        curve = sorted((float(p['elapsedVideoTimeRatio']), float(p['audienceWatchRatio']))
                       for p in q(ya, e['video_id'], start, 'audienceWatchRatio', 'elapsedVideoTimeRatio'))
        if curve:
            at = lambda t: min(curve, key=lambda p: abs(p[0] * duration - t))[1]
            r['ret_30s'] = round(100 * at(30), 1); r['ret_half'] = round(100 * at(duration / 2), 1)
            drops = [(curve[i - 1][1] - curve[i][1], curve[i][0]) for i in range(2, len(curve))]   # skip the first point (intro spike)
            if drops:
                d, ratio = max(drops); t = ratio * duration
                ch = [name for s, name in e['chapters'] if s <= t]
                r['biggest_drop'] = {'at_s': int(t), 'lost_pct': round(100 * d, 1), 'chapter': ch[-1] if ch else ''}
    return r


def public_only(yt, ids):
    out = {}
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part='statistics,contentDetails', id=','.join(ids[i:i + 50])).execute().get('items', []):
            s = v['statistics']
            out[v['id']] = {'views': int(s.get('viewCount', 0)), 'likes': int(s.get('likeCount', 0)),
                            'comments': int(s.get('commentCount', 0)), 'secs': secs(v['contentDetails']['duration'])}
    return out


# ---------------------------------------------------------------- report
def verdict(r):
    s = r.get('stayed_pct')
    if s is None: return ''
    return '🟢' if s >= GOOD else '🔴' if s < BAD else '🟡'


def groups(rows, key):
    g = {}
    for r in rows:
        if r.get('stayed_pct') is not None and r.get(key) and r['views'] >= 100: g.setdefault(r[key], []).append(r)
    out = []
    for k, v in g.items():
        out.append({'name': k, 'n': len(v), 'stayed': round(statistics.median(x['stayed_pct'] for x in v), 1),
                    'views': int(statistics.median(x['views'] for x in v)), 'best': max(v, key=lambda x: x['stayed_pct'])['title']})
    return sorted(out, key=lambda x: -x['stayed'])


def render(D):
    rows = list(D['videos'].values())
    for r in rows: r['lane'] = r.get('lane') or lane_of(r)
    pending = sorted([r for r in rows if not r['long'] and r.get('age_h', 0) >= MIN_AGE_H and r.get('complete') is False], key=lambda r: -r['ep'])
    S = sorted([r for r in rows if not r['long'] and r.get('age_h', 0) >= MIN_AGE_H and r.get('complete') is not False], key=lambda r: (r.get('stayed_pct') is None, -(r.get('stayed_pct') or 0), -r['views']))
    Lg = sorted([r for r in rows if r['long'] and r.get('age_h', 0) >= MIN_AGE_H], key=lambda r: -r['ep'])
    fresh = sorted([r for r in rows if r.get('age_h', 0) < MIN_AGE_H], key=lambda r: -r['ep'])
    L = [f"# Our performance · {D['updated'][:16].replace('T', ' ')} IST", '']
    if D.get('mode') != 'analytics':
        L += [f"⚠️ **Public numbers only** ({D.get('why', 'analytics not readable')}): no stayed-to-watch or retention yet. "
              'Fix: channel/YOUTUBE_SETUP.md step 7. Judge Shorts by views only until then.', '']
    L += ['How our own videos did (48 h+ old; updated daily until day 7). **Read this before picking every topic.**',
          f'Shorts are judged by **stayed %** (engaged views ÷ views; reads ~10 points below Studio\'s "Stayed to watch"): 🟢 ≥ {GOOD:.0f}% (YouTube keeps pushing it), '
          f'🟡 {BAD:.0f}–{GOOD:.0f}%, 🔴 < {BAD:.0f}% (the feed stops after a small test). Views follow stayed %, not the other way round.', '']
    if S and D.get('mode') == 'analytics':
        recent = sorted(S, key=lambda r: -r['ep'])[:21]    # the last ~week of Shorts: what works with today's style
        L += ['## What to repeat and what to avoid (Shorts)', '', f'Groups use our latest {len(recent)} judged Shorts.', '']
        for title, key in (('By lane', 'lane'), ('By format', 'format'), ('By category', 'category')):
            G = groups(recent, key)
            if G:
                L += [f'**{title}** (median stayed % · median views · count · best one)', '']
                L += [f"- {'🟢' if g['stayed'] >= GOOD else '🔴' if g['stayed'] < BAD else '🟡'} `{g['name']}`: {g['stayed']}% · {g['views']:,} views · {g['n']} · {g['best'][:60]}" for g in G]
                L.append('')
        top = [r for r in S if r.get('stayed_pct') is not None and r['views'] >= 200][:5]   # tiny samples aren't examples to copy
        low = sorted([r for r in S if r.get('stayed_pct') is not None], key=lambda r: r['stayed_pct'])[:5]
        L += ['**Best 5** (copy the hook mechanics: what the first second shows, what the viewer guesses wrong)', '']
        L += [f"- Ep {r['ep']:02d} · {r['stayed_pct']}% stayed · {r['views']:,} views · {r['title']}" + (f" · common guess: {r['guess'][:60]}" if r.get('guess') else '') for r in top]
        L += ['', '**Worst 5** (don\'t repeat the angle; re-angle the subject if you reuse it)', '']
        L += [f"- Ep {r['ep']:02d} · {r['stayed_pct']}% stayed · {r['views']:,} views · {r['title']}" for r in low]
        subs = sum(r.get('subs_gained', 0) for r in S); views = sum(r['views'] for r in S)
        L += ['', f"**Subscribers**: {subs} gained from {views:,} Shorts views (1 per {views // max(subs, 1):,} views). "
              'If this stays above 1 per 1,000, the closing line and series naming need work, not the topics.', '']
    L += ['## All Shorts', '', '| | Ep | Age (d) | Len | Views | Stayed % | Avg watched | Likes | Comm. | Shares | Subs | Shorts feed % | Format | Category | Title |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in S:
        L.append(f"| {verdict(r)} | {r['ep']:02d} | {r['age_h'] / 24:.1f} | {r.get('secs', '')}s | {r['views']:,} | {r.get('stayed_pct', '–')} | "
                 f"{r.get('avg_view_pct', '–')}% | {r['likes']} | {r['comments']} | {r.get('shares', '–')} | {r.get('subs_gained', '–')} | "
                 f"{(r.get('sources') or {}).get('SHORTS', '–')} | {r['format']} | {r['category']} | [{r['title'][:60]}]({r['url']}) |")
    if pending:
        L += ['', '⏳ Data still coming in (YouTube Analytics is 1–2 days behind; judged once it catches up): ' +
              '; '.join(f"Ep {r['ep']:02d} {r['views']:,} public views (analytics so far {r.get('api_views', 0):,}, stayed so far {r.get('stayed_pct', '–')}%) · {r['title'][:50]}" for r in pending)]
    if fresh:
        L += ['', f"Under 48 h old (not judged yet): " + '; '.join(f"Ep {r['ep']:02d} {r['views']:,} views" for r in fresh)]
    L += ['', '## Long-form', '']
    if not Lg:
        L.append('No long-form video is 48 h old yet.')
    else:
        L += ['Judge by: retention at 30 s (aim 60%+; under 50% = the opening/title promise doesn\'t match), average % watched (aim 35%+), '
              'and where views come from (a new channel\'s long-form lives on YouTube search: `YT_SEARCH`; 0 search views = the title isn\'t something people type).', '',
              '| Ep | Age (d) | Len | Views | Avg watched | Kept at 30 s | Kept at half | Biggest drop | Subs | Sources % | Title |',
              '|---|---|---|---|---|---|---|---|---|---|---|']
        for r in Lg:
            d = r.get('biggest_drop') or {}
            drop = f"{d['at_s'] // 60}:{d['at_s'] % 60:02d} −{d['lost_pct']}% ({d.get('chapter') or '?'})" if d else '–'
            src = ', '.join(f"{k} {v}" for k, v in list((r.get('sources') or {}).items())[:4]) or '–'
            L.append(f"| {r['ep']:02d} | {r['age_h'] / 24:.1f} | {r.get('secs', 0) // 60}:{r.get('secs', 0) % 60:02d} | {r['views']:,} | "
                     f"{r.get('avg_view_pct', '–')}% ({r.get('avg_view_s', '–')} s) | {r.get('ret_30s', '–')}% | {r.get('ret_half', '–')}% | {drop} | "
                     f"{r.get('subs_gained', '–')} | {src} | [{r['title'][:60]}]({r['url']}) |")
    return '\n'.join(L) + '\n'


# ---------------------------------------------------------------- main
def main():
    old = json.load(open(DATA, encoding='utf-8')) if os.path.exists(DATA) else {'videos': {}}
    if not FORCE and old.get('updated'):
        age = NOW - dt.datetime.fromisoformat(old['updated'])
        if age < dt.timedelta(hours=EVERY_H): log(f'performance: updated {age} ago, skipping (use --force)'); return
    missing = [k for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN') if not os.environ.get(k)]
    if missing: log(f'performance: secrets not set ({", ".join(missing)})'); return
    yt, ya = clients()
    eps = live_episodes()
    pub = public_only(yt, [e['video_id'] for e in eps])
    D = {'updated': NOW.astimezone(IST).isoformat(timespec='minutes'), 'mode': 'analytics', 'videos': dict(old.get('videos', {}))}
    for e in eps:
        key = f"{e['ep']:02d}"; prev = D['videos'].get(key) or {}
        age_h = (NOW - e['published']).total_seconds() / 3600
        p = pub.get(e['video_id'], {})
        row = {**prev, 'ep': e['ep'], 'title': e['title'], 'url': e['url'], 'long': e['long'], 'lane': e['lane'], 'format': e['format'],
               'category': e['category'], 'guess': e['guess'], 'published': e['published'].isoformat(), 'age_h': round(age_h, 1),
               **{k: p[k] for k in ('views', 'likes', 'comments', 'secs') if k in p}}
        done = bool(prev.get('final'))
        if age_h >= MIN_AGE_H and D['mode'] == 'analytics' and not done:
            try:
                row.update(measure(yt, ya, e, p.get('secs', 0)))
                row['api_views'] = row.pop('views'); row['views'] = p.get('views', row['api_views'])
                row['complete'] = row['api_views'] >= COMPLETE * max(row['views'], 1) or row['views'] < 50
                row['measured'] = D['updated']; row['final'] = age_h >= FINAL_AGE_D * 24 and row['complete']
            except Exception as x:
                msg = str(x)
                if any(s in msg for s in ('403', 'insufficient', 'Insufficient', 'has not been used', 'disabled', 'forbidden', 'Forbidden')):
                    D['mode'] = 'public'
                    D['why'] = 'the sign-in cannot read YouTube Analytics yet' if 'nsufficient' in msg or 'scope' in msg.lower() else \
                               'the YouTube Analytics API is not enabled or not allowed for this Google Cloud project'
                    log(f'performance: analytics not available ({msg[:200]}) → public numbers only')
                else:
                    log(f"performance: Ep {e['ep']:02d} failed: {msg[:200]}")
        D['videos'][key] = row
    if D['mode'] != 'analytics': D.setdefault('why', 'analytics not readable')
    md = render(D)
    if DRY: print(md); return
    os.makedirs(OUT, exist_ok=True)
    json.dump(D, open(DATA, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    open(os.path.join(OUT, 'latest.md'), 'w', encoding='utf-8').write(md)
    log(md[:2500])


if __name__ == '__main__':
    main()
