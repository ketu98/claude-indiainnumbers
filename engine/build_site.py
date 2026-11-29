#!/usr/bin/env python3
"""Build the indiainnumbers.org website from the episodes.

    python3 engine/build_site.py            # -> _site/  (only episodes already public on YouTube)
    python3 engine/build_site.py --all      # also unpublished ones (local preview only, never deploy this)

Every public episode with an `article.md` becomes a page at /facts/<slug>/: the article, the key numbers as charts
(from the episode's visuals), the video and the sources. Static pages, sitemap, RSS and robots.txt are added.
Deployed by .github/workflows/site.yml to Cloudflare Pages. Plain HTML + one CSS file: no tracking, no JS needed.
"""
import glob, html, json, os, re, shutil, sys, datetime as dt
import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '_site')
SITE = 'https://indiainnumbers.org'
NAME = 'India in Numbers'
TAGLINE = 'Big questions about India, answered with real, sourced numbers.'
YT = 'https://www.youtube.com/@IndiaInNumbersPanel'
EMAIL = 'hello@indiainnumbers.org'
CAT_LABEL = {'transport': 'Transport', 'digital': 'Digital India', 'geography': 'Geography', 'everyday': 'Everyday India',
             'nature': 'Nature & Wildlife', 'space': 'Space & Science', 'science': 'Space & Science', 'energy': 'Energy',
             'food': 'Food', 'tourism': 'Tourism', 'sports': 'Sports', 'cities': 'Cities', 'prices': 'Money & Prices',
             'culture': 'Culture', 'world': 'India vs the World', 'education': 'Education', 'records': 'Records', 'tech': 'Tech in Numbers'}
E = html.escape

# ------------------------------------------------------------------ data
def log_categories():
    cats = {}
    for ln in open(os.path.join(ROOT, 'episodes', 'LOG.md'), encoding='utf-8'):
        c = [x.strip() for x in ln.strip().strip('|').split('|')]
        if len(c) > 3 and c[0].isdigit(): cats[int(c[0])] = c[2]
    return cats

def clean_title(t):
    t = re.sub(r'[\U0001F000-\U0001FFFF☀-➿️]', '', t)
    return re.sub(r'\s+', ' ', t).strip()

def load(include_all=False):
    cats = log_categories(); eps = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'episodes', 'ep*', 'episode.json'))):
        folder = os.path.dirname(p); art = os.path.join(folder, 'article.md')
        if not os.path.exists(art): continue
        d = json.load(open(p, encoding='utf-8')); u = d.get('upload') or {}
        if not (u.get('published') or include_all): continue
        when = (u.get('published') or (d.get('github') or {}).get('made') or '2026-01-01')[:10]
        body = open(art, encoding='utf-8').read().strip()
        first = re.sub(r'[*_`\[\]]|\(http[^)]*\)', '', body.split('\n\n')[0]).strip()
        eps.append(dict(d=d, ep=int(d['ep']), slug=d['slug'], q=d['topic'], title=clean_title(d['title']), date=when,
                        cat=cats.get(int(d['ep']), ''), body=body, summary=first,
                        vid=u.get('video_id'), long=d.get('kind') == 'long', url=f"/facts/{d['slug']}/", sect='facts',
                        charts=charts_for(d), sources=d.get('sources', [])))
    return sorted(eps, key=lambda e: (e['date'], e['ep']), reverse=True)

def load_tech():
    """Tech in Numbers posts: tech/<date>_<slug>/post.json + article.md. Published once their date has arrived."""
    posts, today = [], dt.date.today().isoformat()
    for p in sorted(glob.glob(os.path.join(ROOT, 'tech', '*', 'post.json'))):
        folder = os.path.dirname(p); art = os.path.join(folder, 'article.md')
        if not os.path.exists(art): continue
        d = json.load(open(p, encoding='utf-8'))
        if d['date'] > today: continue
        body = open(art, encoding='utf-8').read().strip()
        first = re.sub(r'[*_`\[\]]|\(http[^)]*\)', '', body.split('\n\n')[0]).strip()
        posts.append(dict(d=d, ep=0, slug=d['slug'], q=d['title'], title=d['title'], date=d['date'], cat='tech', body=body,
                          summary=first, vid=None, long=False, url=f"/tech/{d['slug']}/", sect='tech',
                          charts=[c for c in (chart(V) for V in d.get('charts', [])) if c], sources=d.get('sources', [])))
    return sorted(posts, key=lambda e: (e['date'], e['slug']), reverse=True)

# ------------------------------------------------------------------ number formatting
def indian(n):
    s = str(int(round(abs(n)))); neg = n < 0
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]; parts = []
        while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ','.join(parts + [tail])
    return ('-' if neg else '') + s

def fmt(v, V):
    dec = V.get('decimals', 0 if float(v).is_integer() else 2)
    s = indian(v) if dec == 0 else f'{v:,.{dec}f}'
    return f"{V.get('prefix', '')}{s}{V.get('unit', V.get('suffix', ''))}"

# ------------------------------------------------------------------ charts (inline SVG, readable in light and dark)
def html_bars(V):
    """Horizontal bars as HTML, so labels stay readable at phone width."""
    items = V['items']; mx = V.get('max') or max(x[1] for x in items) or 1
    hl = V.get('highlight', -1); hl = hl if isinstance(hl, list) else [hl]; out = []
    for i, (lab, val) in enumerate(items):
        out.append(f'<div class="row"><span class="lab">{E(str(lab))}</span><span class="track">'
                   f'<span class="fill{" hl" if i in hl else ""}" style="width:{max(2, 100 * val / mx):.1f}%"></span></span>'
                   f'<span class="val">{E(fmt(val, V))}</span></div>')
    return f'<div class="hbars" role="img" aria-label="{E(V.get("title", "chart"))}">{"".join(out)}</div>'

def svg_vs(V):
    (la, a), (lb, b) = V['a'], V['b']; mx = max(a, b) or 1; W, H, base = 420, 280, 240; out = []
    for i, (lab, val, side) in enumerate(((la, a, 'a'), (lb, b, 'b'))):
        x = 90 + i * 160; h = max(6, 190 * val / mx); cls = 'bar hl' if V.get('highlight', 'b') == side else 'bar'
        out.append(f'<rect x="{x}" y="{base - h:.1f}" width="90" height="{h:.1f}" rx="8" class="{cls}"/>'
                   f'<text x="{x + 45}" y="{base - h - 10:.1f}" text-anchor="middle" class="val">{E(fmt(val, V))}</text>'
                   f'<text x="{x + 45}" y="{base + 26}" text-anchor="middle" class="lab">{E(str(lab))}</text>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{E(V.get("title", "comparison"))}">{"".join(out)}</svg>'

def chart(V):
    t = V.get('type'); title = V.get('title') or V.get('kicker') or ''; sub = V.get('subtitle', '')
    if t == 'bars': inner = html_bars(V)
    elif t == 'vs':
        inner = svg_vs(V)
        if V.get('pill'): sub = (sub + ' · ' if sub else '') + V['pill']['text']
    elif t == 'bigstat':
        inner = f'<div class="big">{E(fmt(V["value"], V))}</div><div class="lbl">{E(V.get("label", ""))}</div>'
        if V.get('then'): inner += f'<div class="then">{E(V["then"]["text"])}</div>'
        title = V.get('title', '')
    elif t == 'fact':
        inner = f'<div class="big">{E(V["big"])}</div>' + ''.join(f'<div class="then">{E(l["text"])}</div>' for l in V.get('lines', []))
        title = V.get('kicker', '')
    elif t == 'gauge':
        val = V['value']
        s = f'{int(val)} min {round((val % 1) * 60)} s' if V.get('format') == 'mm:ss' else fmt(val, V)
        inner = f'<div class="big">{E(s)}</div><div class="lbl">{E(V.get("unit_label", ""))}</div>'
        if V.get('sub'): inner += f'<div class="then">{E(V["sub"]["text"])}</div>'
    else: return ''
    head = (f'<h3>{E(title)}</h3>' if title else '') + (f'<p class="sub">{E(sub)}</p>' if sub else '')
    return f'<figure class="card {t}">{head}{inner}</figure>'

def charts_for(d, limit=8):
    lines = list(d.get('lines', [])) + [l for c in d.get('chapters', []) for l in c['lines']]
    seen, out = set(), []
    for l in lines:
        V = l.get('visual') or {}; key = json.dumps(V, sort_keys=True)
        if key in seen: continue
        seen.add(key); c = chart(V)
        if c: out.append(c)
    return out[:limit]

# ------------------------------------------------------------------ page shell
CSS = """
:root{--bg:#fbfaff;--ink:#1b1530;--soft:#5d5775;--line:#e6e2f2;--card:#fff;--acc:#ff7a2f;--acc2:#5b3fd6;--bar:#c9c1ee;--chip:#f1edff}
@media (prefers-color-scheme:dark){:root{--bg:#120e22;--ink:#f1eefb;--soft:#a9a3c2;--line:#2c2546;--card:#1b1631;--acc:#ff9a52;--acc2:#a28bff;--bar:#3d3466;--chip:#251e40}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.65 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif}
a{color:var(--acc2)}a:hover{color:var(--acc)}
.wrap{max-width:760px;margin:0 auto;padding:0 16px}
header.top{border-bottom:1px solid var(--line);background:var(--card)}
header.top .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:60px;flex-wrap:wrap}
.logo{display:flex;align-items:center;gap:10px;font-weight:800;font-size:19px;color:var(--ink);text-decoration:none}
.logo svg{width:28px;height:28px}
nav a{margin-left:16px;color:var(--soft);text-decoration:none;font-size:15px}nav a:hover{color:var(--acc)}
.hero{padding:44px 0 20px}.hero h1{font-size:clamp(28px,6vw,42px);line-height:1.15;margin:0 0 10px}
.hero p{color:var(--soft);font-size:19px;margin:0}
.kicker{display:inline-block;font-size:13px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--acc);margin-bottom:8px}
.list{list-style:none;padding:0;margin:24px 0}
.list li{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin-bottom:14px}
.list h2{font-size:21px;line-height:1.3;margin:4px 0 6px}.list h2 a{color:var(--ink);text-decoration:none}.list h2 a:hover{color:var(--acc)}
.list p{margin:0;color:var(--soft);font-size:16px}
.meta{font-size:14px;color:var(--soft)}
article h1{font-size:clamp(28px,6vw,40px);line-height:1.18;margin:8px 0 6px}
article h2{font-size:24px;margin:34px 0 8px}
article .lead{font-size:20px}
article table{border-collapse:collapse;width:100%;margin:12px 0;font-size:16px}
article th,article td{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left}
.grid{display:grid;gap:14px;margin:18px 0}
.card{margin:0;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}
.card h3{margin:0;font-size:17px}.card .sub{margin:2px 0 8px;color:var(--soft);font-size:14px}
.card svg{width:100%;height:auto;display:block}
.card .lab{fill:var(--soft);font-size:15px}.card .val{fill:var(--ink);font-size:15px;font-weight:700}
.card .bar{fill:var(--bar)}.card .bar.hl{fill:var(--acc)}
.hbars .row{display:grid;grid-template-columns:minmax(90px,34%) 1fr auto;gap:10px;align-items:center;margin:8px 0;font-size:15px}
.hbars .lab{color:var(--soft);line-height:1.25}.hbars .val{font-weight:700;white-space:nowrap}
.hbars .track{background:var(--chip);border-radius:6px;height:22px;overflow:hidden}.hbars .fill{display:block;height:100%;background:var(--bar);border-radius:6px}.hbars .fill.hl{background:var(--acc)}
.card .big{font-size:clamp(34px,8vw,48px);font-weight:800;color:var(--acc);line-height:1.1;margin-top:4px}
.card .lbl{color:var(--ink);font-weight:600}.card .then{color:var(--soft);font-size:15px}
.video{display:flex;gap:16px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;margin:26px 0;text-decoration:none;color:var(--ink)}
.video img{width:120px;height:auto;border-radius:10px;flex:none}.video b{display:block;font-size:17px}.video span{color:var(--soft);font-size:15px}
.sources{font-size:15px}.sources li{margin-bottom:4px;overflow-wrap:anywhere}
.box{background:var(--chip);border-radius:14px;padding:20px;margin:28px 0}.box h2{margin-top:0}
.btn{display:inline-block;background:var(--acc);color:#fff;font-weight:700;padding:10px 18px;border-radius:999px;text-decoration:none}
.btn:hover{color:#fff;filter:brightness(1.05)}
footer{border-top:1px solid var(--line);margin-top:48px;padding:24px 0 40px;color:var(--soft);font-size:14px}
footer a{color:var(--soft);margin-right:14px}
"""

LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#1b1530"/>'
        '<rect x="7" y="17" width="4" height="8" rx="1.5" fill="#22b8d6"/><rect x="14" y="11" width="4" height="14" rx="1.5" fill="#ffb347"/>'
        '<rect x="21" y="6" width="4" height="19" rx="1.5" fill="#ff7a2f"/></svg>')

def page(path, title, desc, body, extra_head='', og_image=''):
    url = SITE + path; t = title if title == NAME else f'{title} | {NAME}'
    og = f'<meta property="og:image" content="{E(og_image)}">' if og_image else ''
    return f"""<!doctype html>
<html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(t)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{NAME}"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}">{og}<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/style.css">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">{extra_head}
</head><body>
<header class="top"><div class="wrap"><a class="logo" href="/">{LOGO}<span>{NAME}</span></a>
<nav><a href="/facts/">All facts</a><a href="/tech/">Tech</a><a href="/exam-pack/">Exam pack</a><a href="{YT}" rel="noopener">YouTube</a></nav></div></header>
<main class="wrap">{body}</main>
<footer><div class="wrap"><p>{E(TAGLINE)} Every number links to its source.</p>
<p><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy/">Privacy</a><a href="/feed.xml">RSS</a></p>
<p>© {dt.date.today().year} {NAME}</p></div></footer>
</body></html>"""

def nice_date(s):
    try: return dt.date.fromisoformat(s).strftime('%-d %B %Y')
    except Exception: return s

def item(e):
    cat = CAT_LABEL.get(e['cat'], '')
    return (f'<li><span class="meta">{E(cat + " · " if cat else "")}{nice_date(e["date"])}</span>'
            f'<h2><a href="{e["url"]}">{E(e["q"])}</a></h2><p>{E(e["summary"][:180])}{"…" if len(e["summary"]) > 180 else ""}</p></li>')

EXAM_BOX = ('<div class="box"><h2>Preparing for an exam?</h2><p>Every month we collect the most useful India numbers '
            '(economy, transport, environment, science, records) into one sourced fact pack for UPSC, SSC, banking and state exams.</p>'
            '<a class="btn" href="/exam-pack/">See the exam fact pack</a></div>')

# ------------------------------------------------------------------ pages
def article_page(e, others):
    d = e['d']; md = markdown.markdown(e['body'], extensions=['tables'])
    md = md.replace('<p>', '<p class="lead">', 1)
    charts = e['charts']
    vid = ''
    if e['vid']:
        url = f'https://www.youtube.com/watch?v={e["vid"]}' if e['long'] else f'https://youtube.com/shorts/{e["vid"]}'
        vid = (f'<a class="video" href="{url}" rel="noopener"><img src="https://i.ytimg.com/vi/{e["vid"]}/hqdefault.jpg" alt="" loading="lazy" width="120" height="90">'
               f'<div><b>Watch the {"video" if e["long"] else "60-second Short"}</b><span>{E(e["title"])}</span></div></a>')
    src = ''.join(f'<li><a href="{E(s["url"])}" rel="noopener nofollow">{E(s["name"])}</a></li>' for s in e['sources'])
    rel = [o for o in others if o['slug'] != e['slug']][:3]
    related = (f'<h2>More {"Tech in Numbers" if e["sect"] == "tech" else "India numbers"}</h2><ul class="list">' + ''.join(item(o) for o in rel) + '</ul>') if rel else ''
    cat = CAT_LABEL.get(e['cat'], '')
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': e['q'], 'description': e['summary'][:300],
          'datePublished': e['date'], 'dateModified': e['date'], 'mainEntityOfPage': SITE + e['url'],
          'author': {'@type': 'Organization', 'name': NAME, 'url': SITE},
          'publisher': {'@type': 'Organization', 'name': NAME, 'url': SITE}}
    if e['vid']: ld['image'] = f'https://i.ytimg.com/vi/{e["vid"]}/hqdefault.jpg'
    body = (f'<article><p class="meta" style="margin-top:28px"><a href="/{e["sect"]}/">{"Tech in Numbers" if e["sect"] == "tech" else "Facts"}</a>{E(" · " + cat if cat and e["sect"] != "tech" else "")} · {nice_date(e["date"])}</p>'
            f'<h1>{E(e["q"])}</h1>{md}'
            + (f'<h2>The key numbers</h2><div class="grid">{"".join(charts)}</div>' if charts else '')
            + vid + f'<h2>Sources</h2><ol class="sources">{src}</ol></article>' + EXAM_BOX + related)
    head = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    og = ld.get('image', '')
    return page(e['url'], e['q'], e['summary'][:155], body, head, og)

def static_pages():
    P = {}
    P['/about/'] = ('About', f'{NAME} answers questions about India with real, sourced numbers.', f"""
<article><h1>About {NAME}</h1>
<p class="lead">{NAME} answers one question about India at a time, using real numbers from official and reputable sources.</p>
<p>How many tigers live in India? How many UPI payments happen every second? Is Bengaluru's traffic really the worst? Every article
starts with a question people actually ask, finds at least three solid numbers, and links every one of them to its source:
government ministries, PIB, RBI, NPCI, ISRO, the Census, the World Bank, the UN, or reputable news outlets quoting them.</p>
<h2>How we work</h2>
<ul><li>Official data first. When sources disagree, we use the official figure or leave the number out.</li>
<li>We show the year of every figure, and update articles when newer data is released.</li>
<li>We calculate "per day" and "per second" numbers from the official totals and say so.</li>
<li>No opinions on politics or religion. Just the numbers.</li></ul>
<h2>Videos</h2><p>Every article also has a short video on our <a href="{YT}">YouTube channel</a>, presented by our panel of animated hosts.</p>
<p>Spotted a mistake? Please <a href="/contact/">tell us</a> and we'll fix it.</p></article>""")
    P['/contact/'] = ('Contact', f'How to contact {NAME}.', f"""
<article><h1>Contact</h1>
<p class="lead">Found a wrong number, have a question you'd like answered, or want to work with us?</p>
<p>Email: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p>You can also leave a comment on any of our <a href="{YT}">YouTube videos</a>. We read them all, and the best questions become future articles.</p></article>""")
    P['/privacy/'] = ('Privacy policy', f'Privacy policy for {NAME}.', f"""
<article><h1>Privacy policy</h1><p class="meta">Last updated: {nice_date(dt.date.today().isoformat())}</p>
<p>{NAME} ({SITE.replace('https://', '')}) is a free information website. This page explains what data is collected when you use it.</p>
<h2>What we collect</h2><p>We do not ask you to create an account, and we do not use our own cookies or tracking scripts.
Our hosting provider (Cloudflare) processes basic technical data, such as IP addresses, to deliver the site and protect it from abuse.</p>
<h2>Links to other sites</h2><p>Articles link to YouTube and to the sources of our numbers. Those sites have their own privacy policies.</p>
<h2>Advertising</h2><p>We may show advertising in future, for example through Google AdSense. If we do, third-party vendors, including Google,
may use cookies to serve ads based on your visits to this and other websites. You can opt out of personalised advertising in
<a href="https://adssettings.google.com">Google's Ads Settings</a>. We will update this page before any advertising is added.</p>
<h2>Purchases</h2><p>If you buy a fact pack, the payment is handled by the payment platform shown at checkout. We never see your card or bank details.</p>
<h2>Contact</h2><p>Questions about privacy: <a href="mailto:{EMAIL}">{EMAIL}</a>.</p></article>""")
    P['/exam-pack/'] = ('Exam fact pack', 'A monthly pack of sourced India numbers for UPSC, SSC, banking and state exams.', f"""
<article><span class="kicker">Coming soon</span><h1>The monthly India in Numbers exam pack</h1>
<p class="lead">The most exam-worthy India numbers of the month, in one clean, printable PDF. Every figure sourced.</p>
<ul><li>Economy and digital payments: UPI, GDP, inflation, trade</li><li>Transport and infrastructure: railways, flights, roads</li>
<li>Environment and wildlife: forests, tigers, energy</li><li>Science and space: ISRO, records, rankings</li>
<li>Each number with its year and official source, so you can quote it with confidence</li></ul>
<p>Built for UPSC, SSC, banking, railway and state PSC aspirants. The first pack is being prepared now.</p>
<p>Want it when it's ready? Email <a href="mailto:{EMAIL}?subject=Exam%20pack">{EMAIL}</a> with the subject "Exam pack",
or follow us on <a href="{YT}">YouTube</a>.</p></article>""")
    return P

def build(include_all=False):
    eps = load(include_all); tech = load_tech()
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    def write(path, text):
        f = os.path.join(OUT, path.strip('/'), 'index.html') if path.endswith('/') else os.path.join(OUT, path.lstrip('/'))
        os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w', encoding='utf-8').write(text)
    open(os.path.join(OUT, 'style.css'), 'w').write(CSS.strip())
    open(os.path.join(OUT, 'favicon.svg'), 'w').write(LOGO.replace('aria-hidden="true"', 'xmlns="http://www.w3.org/2000/svg"'))
    for e in eps: write(e['url'], article_page(e, eps))
    for t in tech: write(t['url'], article_page(t, tech))
    tech_box = (f'<h2 style="margin-top:36px">Tech in Numbers</h2><ul class="list">{"".join(item(t) for t in tech[:4])}</ul>'
                f'<p><a href="/tech/">All tech articles →</a></p>') if tech else ''
    latest = ''.join(item(e) for e in eps[:10])
    write('/', page('/', NAME, TAGLINE + ' New facts every day: transport, money, nature, space and more.',
                    f'<section class="hero"><span class="kicker">New facts every day</span><h1>India, explained in numbers</h1>'
                    f'<p>{E(TAGLINE)} Every figure links to its source.</p></section>'
                    f'<ul class="list">{latest}</ul><p><a href="/facts/">All facts →</a></p>' + tech_box + EXAM_BOX))
    write('/tech/', page('/tech/', 'Tech in Numbers', 'Research articles on the hottest tech topics, told through Indian data: phones, AI, 5G, startups, chips and more.',
                         f'<section class="hero"><span class="kicker">Tech in Numbers</span><h1>Tech, explained with Indian data</h1>'
                         f'<p>Research articles on the biggest tech stories, with every number sourced.</p></section>'
                         f'<ul class="list">{"".join(item(t) for t in tech)}</ul>'))
    write('/facts/', page('/facts/', 'All facts', f'Every {NAME} article: sourced answers to questions about India.',
                          f'<section class="hero"><h1>All facts</h1><p>{len(eps)} questions about India, answered with sourced numbers.</p></section>'
                          f'<ul class="list">{"".join(item(e) for e in eps)}</ul>'))
    for path, (t, desc, body) in static_pages().items(): write(path, page(path, t, desc, body))
    write('/404.html', page('/404.html', 'Page not found', 'Page not found.',
                            '<section class="hero"><h1>That page isn\'t here</h1><p><a href="/">Go to the latest facts →</a></p></section>'))
    today = dt.date.today().isoformat()
    urls = [('/', eps[0]['date'] if eps else today), ('/facts/', eps[0]['date'] if eps else today)] + \
           [(e['url'], e['date']) for e in eps] + [('/tech/', tech[0]['date'] if tech else today)] + \
           [(t['url'], t['date']) for t in tech] + [(p, today) for p in static_pages()]
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + ''.join(f'<url><loc>{SITE}{u}</loc><lastmod>{m}</lastmod></url>' for u, m in urls) + '</urlset>\n')
    open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    def rfc(s): return dt.datetime.fromisoformat(s).strftime('%a, %d %b %Y 06:00:00 +0530')
    open(os.path.join(OUT, 'feed.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{NAME}</title><link>{SITE}/</link><description>{E(TAGLINE)}</description>'
        + ''.join(f'<item><title>{E(e["q"])}</title><link>{SITE}{e["url"]}</link><guid>{SITE}{e["url"]}</guid>'
                  f'<pubDate>{rfc(e["date"])}</pubDate><description>{E(e["summary"])}</description></item>'
                  for e in sorted(eps + tech, key=lambda x: x['date'], reverse=True)[:30])
        + '</channel></rss>\n')
    print(f'site: {len(eps)} fact articles, {len(tech)} tech articles -> {OUT}')

if __name__ == '__main__':
    build('--all' in sys.argv)
