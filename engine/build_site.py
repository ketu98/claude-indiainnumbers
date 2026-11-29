#!/usr/bin/env python3
"""Build the indiainnumbers.org website from the episodes and the Tech in Numbers posts.

    python3 engine/build_site.py            # -> _site/  (only episodes already public on YouTube)
    python3 engine/build_site.py --all      # also unpublished ones (local preview only, never deploy this)

Pages
  /facts/<slug>/  every public episode with episodes/<folder>/article.md
  /tech/<slug>/   every tech/<date>_<slug>/post.json + article.md whose date has arrived
Per article, optional files next to article.md:
  quiz.json   [{"q": "...", "options": ["a", "b", "c", "d"], "answer": 1, "why": "..."}]   (3-5 questions, answer = index)
  extras.json {"hero": {"big": "3,682", "label": "..."},                                   (headline number card)
               "image": {"src": "https://upload.wikimedia.org/...", "alt": "...", "credit": "Photo: X / Wikimedia Commons, CC BY-SA 4.0", "link": "https://commons.wikimedia.org/wiki/File:..."},
               "flow": {"title": "...", "steps": ["...", "..."]},                         (animated flowchart)
               "videos": [{"id": "<YouTube id>", "title": "..."}]}                         (extra embeds, official channels only)
  Tech posts may put the same keys straight into post.json.
Deployed by .github/workflows/site.yml to Cloudflare Pages. No tracking; one small JS file for animations, quizzes and videos.
"""
import glob, hashlib, html, json, os, re, shutil, sys, datetime as dt
import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '_site')
SITE = 'https://indiainnumbers.org'
NAME = 'India in Numbers'
TAGLINE = 'Big questions about India, answered with real, sourced numbers.'
YT = 'https://www.youtube.com/@IndiaInNumbersPanel'
EMAIL = 'hello@indiainnumbers.org'
AUTHOR = 'Aniket Ghosh'   # the site's creator credit (owner's choice, Nov 2026). Never connect it to SIGMA anywhere.
CAT_LABEL = {'transport': 'Transport', 'digital': 'Digital India', 'geography': 'Geography', 'everyday': 'Everyday India',
             'nature': 'Nature & Wildlife', 'space': 'Space & Science', 'science': 'Space & Science', 'energy': 'Energy',
             'food': 'Food', 'tourism': 'Tourism', 'sports': 'Sports', 'cities': 'Cities', 'prices': 'Money & Prices',
             'culture': 'Culture', 'world': 'India vs the World', 'education': 'Education', 'records': 'Records', 'tech': 'Tech in Numbers'}
# accent pair per category (start, end of the gradient)
CAT_COL = {'transport': ('#ff7a2f', '#ffb347'), 'digital': ('#5b3fd6', '#22b8d6'), 'geography': ('#0f8fb3', '#43d1c5'),
           'everyday': ('#e0457b', '#ff9a52'), 'nature': ('#1f9d55', '#9bd35a'), 'space': ('#3b2fb5', '#8f7bff'),
           'science': ('#3b2fb5', '#8f7bff'), 'energy': ('#f0a400', '#ffd54a'), 'food': ('#d9534f', '#ffb347'),
           'tech': ('#2b59ff', '#22d3ee'), 'sports': ('#e0457b', '#8f7bff'), 'cities': ('#ff7a2f', '#e0457b')}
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

def jload(path, default):
    try: return json.load(open(path, encoding='utf-8'))
    except FileNotFoundError: return default

def first_para(body):
    return re.sub(r'[*_`\[\]]|\(http[^)]*\)', '', body.split('\n\n')[0]).strip()

def visuals_of(d):
    lines = list(d.get('lines', [])) + [l for c in d.get('chapters', []) for l in c['lines']]
    seen, out = set(), []
    for l in lines:
        V = l.get('visual') or {}; k = json.dumps(V, sort_keys=True)
        if V.get('type') in ('bars', 'vs', 'bigstat', 'fact', 'gauge', 'flow') and k not in seen: seen.add(k); out.append(V)
    return out

def auto_hero(d, vis):
    hk = d.get('hook') or {}
    if hk.get('stat'): return {'big': hk['stat'], 'label': hk.get('stat_label', '')}
    for V in vis:
        if V['type'] == 'bigstat': return {'big': fmt(V['value'], V), 'label': V.get('label', '')}
        if V['type'] == 'fact': return {'big': V['big'], 'label': V.get('kicker', '')}
        if V['type'] == 'vs': return {'big': fmt(V['b'][1], V), 'label': f"{V.get('title', '')} ({V['b'][0]})"}
    return None

def entry(d, folder, body, **kw):
    ex = jload(os.path.join(folder, 'extras.json'), {})
    for k in ('hero', 'image', 'flow', 'videos'):
        if k in d and k not in ex: ex[k] = d[k]
    vis = kw.pop('vis')
    if ex.get('flow'): vis = vis[:1] + [dict(ex['flow'], type='flow')] + vis[1:]
    return dict(d=d, body=body, summary=first_para(body), quiz=jload(os.path.join(folder, 'quiz.json'), []),
                vis=vis[:9], hero=ex.get('hero') or auto_hero(d, vis), image=ex.get('image'), videos=ex.get('videos', []),
                sources=d.get('sources', []), **kw)

def load(include_all=False):
    cats = log_categories(); eps = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'episodes', 'ep*', 'episode.json'))):
        folder = os.path.dirname(p); art = os.path.join(folder, 'article.md')
        if not os.path.exists(art): continue
        d = json.load(open(p, encoding='utf-8')); u = d.get('upload') or {}
        if not (u.get('published') or include_all): continue
        when = (u.get('published') or (d.get('github') or {}).get('made') or '2026-01-01')[:10]
        eps.append(entry(d, folder, open(art, encoding='utf-8').read().strip(), ep=int(d['ep']), slug=d['slug'], q=d['topic'],
                         title=clean_title(d['title']), date=when, cat=cats.get(int(d['ep']), ''), vid=u.get('video_id'),
                         long=d.get('kind') == 'long', url=f"/facts/{d['slug']}/", sect='facts', vis=visuals_of(d)))
    return sorted(eps, key=lambda e: (e['date'], e['ep']), reverse=True)

def load_tech():
    posts, today = [], dt.date.today().isoformat()
    for p in sorted(glob.glob(os.path.join(ROOT, 'tech', '*', 'post.json'))):
        folder = os.path.dirname(p); art = os.path.join(folder, 'article.md')
        if not os.path.exists(art): continue
        d = json.load(open(p, encoding='utf-8'))
        if d['date'] > today: continue
        posts.append(entry(d, folder, open(art, encoding='utf-8').read().strip(), ep=0, slug=d['slug'], q=d['title'],
                           title=d['title'], date=d['date'], cat='tech', vid=None, long=False, url=f"/tech/{d['slug']}/",
                           sect='tech', vis=[V for V in d.get('charts', []) if V.get('type')]))
    return sorted(posts, key=lambda e: (e['date'], e['slug']), reverse=True)

# ------------------------------------------------------------------ numbers
def indian(n):
    s = str(int(round(abs(n)))); neg = n < 0
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]; parts = []
        while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ','.join(parts + [tail])
    return ('-' if neg else '') + s

def decs(v, V): return V.get('decimals', 0 if float(v).is_integer() else 2)

def fmt(v, V):
    dec = decs(v, V); s = indian(v) if dec == 0 else f'{v:,.{dec}f}'
    return f"{V.get('prefix', '')}{s}{V.get('unit', V.get('suffix', ''))}"

def counter(v, V, cls='big'):
    """A number that counts up when scrolled into view (JS); the final text is in the HTML for no-JS and search engines."""
    return (f'<div class="{cls}" data-to="{v}" data-dec="{decs(v, V)}" data-pre="{E(V.get("prefix", ""))}" '
            f'data-suf="{E(V.get("unit", V.get("suffix", "")))}">{E(fmt(v, V))}</div>')

# ------------------------------------------------------------------ visuals (animated by site.js when they scroll into view)
def v_bars(V):
    items = V['items']; mx = V.get('max') or max(x[1] for x in items) or 1
    hl = V.get('highlight', -1); hl = hl if isinstance(hl, list) else [hl]; out = []
    for i, (lab, val) in enumerate(items):
        out.append(f'<div class="row" style="--i:{i}"><span class="lab">{E(str(lab))}</span><span class="track">'
                   f'<span class="fill{" hl" if i in hl else ""}" style="--w:{max(2, 100 * val / mx):.1f}%"></span></span>'
                   f'<span class="val">{E(fmt(val, V))}</span></div>')
    return f'<div class="hbars">{"".join(out)}</div>'

def v_vs(V):
    (la, a), (lb, b) = V['a'], V['b']; mx = max(a, b) or 1; out = []
    for i, (lab, val, side) in enumerate(((la, a, 'a'), (lb, b, 'b'))):
        hl = ' hl' if V.get('highlight', 'b') == side else ''
        out.append(f'<div class="col" style="--i:{i}"><span class="v">{E(fmt(val, V))}</span>'
                   f'<span class="bar{hl}" style="--h:{max(4, 100 * val / mx):.1f}%"></span><span class="l">{E(str(lab))}</span></div>')
    pill = f'<span class="pill">{E(V["pill"]["text"])}</span>' if V.get('pill') else ''
    return f'<div class="vsbox">{"".join(out)}</div>{pill}'

def v_gauge(V):
    val, mx = V['value'], V.get('max') or V['value']; p = max(0, min(1, val / mx))
    s = f'{int(val)} min {round((val % 1) * 60)} s' if V.get('format') == 'mm:ss' else fmt(val, V)
    return (f'<div class="gauge"><svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="50" class="g0"/>'
            f'<circle cx="60" cy="60" r="50" class="g1" style="--p:{p:.3f}"/></svg><div><div class="big">{E(s)}</div>'
            f'<div class="lbl">{E(V.get("unit_label", ""))}</div>' + (f'<div class="then">{E(V["sub"]["text"])}</div>' if V.get('sub') else '') + '</div></div>')

def v_flow(V):
    steps = ''.join(f'<li style="--i:{i}"><span class="n">{i + 1}</span>{E(s)}</li>' for i, s in enumerate(V.get('steps', [])))
    return f'<ol class="flow">{steps}</ol>'

def visual(V):
    t = V.get('type'); title = V.get('title') or ''; sub = V.get('subtitle', '')
    if t == 'bars': inner = v_bars(V)
    elif t == 'vs': inner = v_vs(V)
    elif t == 'bigstat':
        inner = counter(V['value'], V) + f'<div class="lbl">{E(V.get("label", ""))}</div>'
        if V.get('then'): inner += f'<div class="then">{E(V["then"]["text"])}</div>'
    elif t == 'fact':
        inner = f'<div class="big pop">{E(V["big"])}</div>' + ''.join(f'<div class="then">{E(l["text"])}</div>' for l in V.get('lines', []))
        title = V.get('kicker', '')
    elif t == 'gauge': inner = v_gauge(V)
    elif t == 'flow': inner = v_flow(V); title = title or 'How it happens'
    else: return ''
    head = (f'<h3>{E(title)}</h3>' if title else '') + (f'<p class="sub">{E(sub)}</p>' if sub else '')
    return f'<figure class="card anim {t}">{head}{inner}</figure>'

# ------------------------------------------------------------------ blocks
def hero_art(e, small=False):
    a, b = CAT_COL.get(e['cat'], ('#5b3fd6', '#ff7a2f')); h = e.get('hero') or {}
    bars = ''.join(f'<rect x="{20 + i * 34}" y="{120 - hgt}" width="22" height="{hgt}" rx="4" style="--i:{i}"/>'
                   for i, hgt in enumerate((30, 52, 40, 70, 58, 88, 76, 104)))
    deco = f'<svg class="deco" viewBox="0 0 300 130" aria-hidden="true">{bars}</svg>'
    if small:
        return f'<div class="thumb" style="--a:{a};--b:{b}">{deco}<b>{E(h.get("big", ""))}</b></div>'
    return (f'<div class="heroart anim" style="--a:{a};--b:{b}">{deco}<div class="hnum">{E(h.get("big", ""))}</div>'
            f'<div class="hlab">{E(h.get("label", ""))}</div></div>') if h else ''

def yt_block(vid, title, short):
    return (f'<div class="yt{" short" if short else ""}" data-id="{E(vid)}"><button type="button" aria-label="Play video: {E(title)}">'
            f'<img src="https://i.ytimg.com/vi/{E(vid)}/hqdefault.jpg" alt="" loading="lazy"><span class="play"></span></button>'
            f'<noscript><a href="https://www.youtube.com/watch?v={E(vid)}">Watch on YouTube</a></noscript>'
            f'<p class="cap">{E(title)}</p></div>')

def quiz_block(quiz):
    if not quiz: return ''
    qs = []
    for n, q in enumerate(quiz):
        opts = ''.join(f'<button type="button" data-ok="{1 if i == q["answer"] else 0}">{E(o)}</button>' for i, o in enumerate(q['options']))
        qs.append(f'<div class="q"><p class="qq"><span>Q{n + 1}</span> {E(q["q"])}</p><div class="opts">{opts}</div>'
                  f'<p class="why">{E(q.get("why", ""))}</p><noscript><p>Answer: {E(q["options"][q["answer"]])}. {E(q.get("why", ""))}</p></noscript></div>')
    return (f'<section class="quiz anim"><h2>Quick quiz</h2><p class="sub">Test yourself. Useful for GK and exam prep too.</p>'
            f'{"".join(qs)}<p class="score" aria-live="polite"></p></section>')

def share_block(e):
    u = SITE + e['url']; t = e['q']
    from urllib.parse import quote
    return (f'<div class="share"><span>Share:</span><a href="https://wa.me/?text={quote(t + " " + u)}" rel="noopener">WhatsApp</a>'
            f'<a href="https://twitter.com/intent/tweet?text={quote(t)}&url={quote(u)}" rel="noopener">X</a>'
            f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={quote(u)}" rel="noopener">LinkedIn</a>'
            f'<button type="button" data-copy="{E(u)}">Copy link</button></div>')

def image_block(im):
    if not im: return ''
    link = f' <a href="{E(im["link"])}" rel="noopener nofollow">source</a>' if im.get('link') else ''
    return (f'<figure class="photo"><img src="{E(im["src"])}" alt="{E(im.get("alt", ""))}" loading="lazy">'
            f'<figcaption>{E(im.get("credit", ""))}{link}</figcaption></figure>')

# ------------------------------------------------------------------ page shell
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">')

CSS = r"""
:root{--bg:#f7f5ff;--ink:#17122b;--soft:#5d5775;--line:#e4dff4;--card:#fff;--acc:#ff7a2f;--acc2:#5b3fd6;--bar:#cfc6f5;--chip:#efeaff;--ok:#1f9d55;--bad:#d9534f;--head:#17122b}
@media (prefers-color-scheme:dark){:root{--bg:#0f0b1d;--ink:#f1eefb;--soft:#a9a3c2;--line:#2a2343;--card:#171230;--acc:#ff9a52;--acc2:#a28bff;--bar:#3d3466;--chip:#211a3b;--ok:#5fd38d;--bad:#ff7b7b;--head:#0a0716}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.7 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
h1,h2,h3,.big,.hnum,.logo{font-family:"Space Grotesk",Inter,system-ui,sans-serif}
a{color:var(--acc2)}a:hover{color:var(--acc)}
.wrap{max-width:780px;margin:0 auto;padding:0 16px}.wrap.wide{max-width:1100px}
#progress{position:fixed;top:0;left:0;height:4px;width:0;background:linear-gradient(90deg,var(--acc),var(--acc2));z-index:9}
header.top{background:var(--head);color:#fff;position:sticky;top:0;z-index:5}
header.top .wrap{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:60px;flex-wrap:wrap;max-width:1100px}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;font-size:20px;color:#fff;text-decoration:none;line-height:1.1}.logo small{display:block;font:600 12px Inter,sans-serif;color:#ffb98a;letter-spacing:.04em}
.byline{display:flex;align-items:center;gap:10px;margin:-6px 0 16px;color:var(--soft);font-size:15px}.byline b{color:var(--ink)}
.av{width:34px;height:34px;border-radius:50%;background:linear-gradient(135deg,var(--acc2),var(--acc));color:#fff;display:grid;place-items:center;font:700 14px "Space Grotesk",sans-serif}
.vision{color:#ffcf9e;font-weight:600;margin-top:14px!important}.logo svg{width:30px;height:30px}
nav{display:flex;gap:4px;flex-wrap:wrap}nav a{color:#d8d2f2;text-decoration:none;font-size:15px;padding:6px 10px;border-radius:999px}
nav a:hover{background:#ffffff1a;color:#fff}
.band{background:radial-gradient(1200px 400px at 10% -10%,#5b3fd6aa,transparent),radial-gradient(900px 400px at 100% 0,#ff7a2f88,transparent),var(--head);color:#fff;padding:52px 0 40px}
.band h1{font-size:clamp(32px,7vw,56px);line-height:1.05;margin:8px 0 12px;letter-spacing:-.02em}
.band p{color:#d8d2f2;font-size:19px;margin:0;max-width:640px}
.kicker{display:inline-block;font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}
.band .kicker{color:#ffb98a}
.tickers{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px}
.tickers a{display:flex;flex-direction:column;background:#ffffff14;border:1px solid #ffffff26;border-radius:14px;padding:10px 14px;color:#fff;text-decoration:none;min-width:150px;flex:1}
.tickers b{font:700 24px "Space Grotesk",sans-serif;color:#ffcf9e}.tickers span{font-size:13px;color:#d8d2f2;line-height:1.35}
.tickers a:hover{background:#ffffff22}
.grid2{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px;margin:26px 0}
.tile{background:var(--card);border:1px solid var(--line);border-radius:18px;overflow:hidden;text-decoration:none;color:var(--ink);display:flex;flex-direction:column;transition:transform .2s,box-shadow .2s}
.tile:hover{transform:translateY(-3px);box-shadow:0 12px 30px #2b1d6a22;color:var(--ink)}
.tile .body{padding:14px 16px 18px}.tile h3{font-size:19px;line-height:1.3;margin:4px 0 6px}.tile p{margin:0;color:var(--soft);font-size:15px;line-height:1.5}
.thumb{position:relative;height:120px;background:linear-gradient(135deg,var(--a),var(--b));display:flex;align-items:center;padding:0 18px;overflow:hidden}
.thumb b{position:relative;font:700 34px "Space Grotesk",sans-serif;color:#fff;text-shadow:0 2px 12px #0004}
.deco{position:absolute;right:-10px;bottom:-6px;width:70%;opacity:.28}.deco rect{fill:#fff}
.meta{font-size:13px;color:var(--soft);text-transform:uppercase;letter-spacing:.05em;font-weight:600}
h2.sec{font-size:26px;margin:40px 0 0;display:flex;justify-content:space-between;align-items:baseline}h2.sec a{font-size:15px;font-family:Inter,sans-serif}
.box{background:linear-gradient(135deg,var(--chip),var(--card));border:1px solid var(--line);border-radius:18px;padding:22px;margin:32px 0}.box h2{margin-top:0}
.btn{display:inline-block;background:var(--acc);color:#fff;font-weight:700;padding:11px 20px;border-radius:999px;text-decoration:none}.btn:hover{color:#fff;filter:brightness(1.07)}
article .crumb{margin:26px 0 4px}article h1{font-size:clamp(30px,6.5vw,46px);line-height:1.12;margin:6px 0 18px;letter-spacing:-.015em}
article h2{font-size:26px;margin:38px 0 8px}article .lead{font-size:20px;line-height:1.6}
article table{border-collapse:collapse;width:100%;margin:12px 0;font-size:16px}article th,article td{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left}
.heroart{position:relative;border-radius:22px;overflow:hidden;background:linear-gradient(135deg,var(--a),var(--b));color:#fff;padding:26px 24px;margin:10px 0 22px;min-height:170px}
.heroart .deco{width:55%;opacity:.3}.hnum{position:relative;font-size:clamp(44px,12vw,78px);font-weight:700;line-height:1;text-shadow:0 3px 18px #0003}
.hlab{position:relative;font-size:17px;font-weight:600;margin-top:8px;max-width:520px}
.deco rect{transform-box:fill-box;transform-origin:bottom;animation:grow 1.2s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--i)*80ms)}
@keyframes grow{from{transform:scaleY(.05)}to{transform:scaleY(1)}}
.grid{display:grid;gap:16px;margin:18px 0}
.card{margin:0;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:20px 22px;box-shadow:0 1px 0 var(--line)}
.card h3{margin:0;font-size:18px}.card .sub{margin:2px 0 10px;color:var(--soft);font-size:14px}
.card .big{font-size:clamp(38px,9vw,54px);font-weight:700;color:var(--acc);line-height:1.1;margin-top:6px}
.card .lbl{font-weight:600}.card .then{color:var(--soft);font-size:15px;margin-top:2px}
.hbars .row{display:grid;grid-template-columns:minmax(90px,34%) 1fr auto;gap:10px;align-items:center;margin:9px 0;font-size:15px}
.hbars .lab{color:var(--soft);line-height:1.25}.hbars .val{font-weight:700;white-space:nowrap}
.hbars .track{background:var(--chip);border-radius:8px;height:24px;overflow:hidden}
.hbars .fill{display:block;height:100%;width:var(--w);background:var(--bar);border-radius:8px}.hbars .fill.hl{background:linear-gradient(90deg,var(--acc),#ffb347)}
.vsbox{display:flex;justify-content:center;gap:40px;height:230px;align-items:flex-end;margin-top:8px}
.vsbox .col{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;width:96px}
.vsbox .bar{width:100%;height:var(--h);background:var(--bar);border-radius:10px 10px 4px 4px}.vsbox .bar.hl{background:linear-gradient(180deg,#ffb347,var(--acc))}
.vsbox .v{font-weight:700;margin-bottom:6px;white-space:nowrap}.vsbox .l{color:var(--soft);font-size:14px;margin-top:6px;text-align:center}
.pill{display:inline-block;margin-top:12px;background:var(--acc);color:#fff;font-weight:700;font-size:14px;padding:4px 12px;border-radius:999px}
.gauge{display:flex;gap:18px;align-items:center}.gauge svg{width:120px;flex:none;transform:rotate(-90deg)}
.gauge circle{fill:none;stroke-width:12}.gauge .g0{stroke:var(--chip)}.gauge .g1{stroke:var(--acc);stroke-linecap:round;stroke-dasharray:314.2;stroke-dashoffset:calc(314.2*(1 - var(--p)))}
ol.flow{list-style:none;padding:0;margin:8px 0 0}
.flow li{position:relative;background:var(--chip);border-radius:14px;padding:12px 14px 12px 52px;margin-bottom:26px;font-weight:600}
.flow li:not(:last-child)::after{content:"";position:absolute;left:30px;bottom:-22px;border:9px solid transparent;border-top:12px solid var(--acc)}
.flow .n{position:absolute;left:12px;top:10px;width:28px;height:28px;border-radius:50%;background:var(--acc);color:#fff;display:grid;place-items:center;font-size:14px}
.js .anim .hbars .fill{width:0;transition:width 1.1s cubic-bezier(.2,.8,.2,1) calc(var(--i)*90ms)}.js .anim.in .hbars .fill{width:var(--w)}
.js .anim .vsbox .bar{height:0;transition:height 1.1s cubic-bezier(.2,.8,.2,1) calc(var(--i)*150ms)}.js .anim.in .vsbox .bar{height:var(--h)}
.js .anim .g1{stroke-dashoffset:314.2;transition:stroke-dashoffset 1.4s ease}.js .anim.in .g1{stroke-dashoffset:calc(314.2*(1 - var(--p)))}
.js .anim .flow li{opacity:0;transform:translateY(10px);transition:all .5s ease calc(var(--i)*220ms)}.js .anim.in .flow li{opacity:1;transform:none}
.js .anim .pop{transform:scale(.6);opacity:0;transition:all .6s cubic-bezier(.3,1.6,.5,1)}.js .anim.in .pop{transform:none;opacity:1}
.js .card.anim{opacity:0;transform:translateY(16px);transition:opacity .6s,transform .6s}.js .card.anim.in{opacity:1;transform:none}
.photo{margin:22px 0}.photo img{width:100%;border-radius:16px;display:block}.photo figcaption{font-size:13px;color:var(--soft);margin-top:6px}
.yt{margin:26px 0}.yt button{position:relative;display:block;width:100%;padding:0;border:0;border-radius:18px;overflow:hidden;cursor:pointer;background:#000;aspect-ratio:16/9}
.yt.short button,.yt.short iframe{max-width:340px;aspect-ratio:9/16;margin:0 auto}.yt img{width:100%;height:100%;object-fit:cover;opacity:.85}
.yt .play{position:absolute;inset:0;margin:auto;width:76px;height:54px;border-radius:14px;background:#ff0033}
.yt .play::after{content:"";position:absolute;left:30px;top:15px;border-left:22px solid #fff;border-top:12px solid transparent;border-bottom:12px solid transparent}
.yt iframe{display:block;width:100%;border:0;border-radius:18px;aspect-ratio:16/9}.yt .cap{text-align:center;color:var(--soft);font-size:14px;margin:6px 0 0}
.quiz{background:var(--card);border:2px solid var(--acc2);border-radius:20px;padding:20px 22px;margin:34px 0}.quiz h2{margin:0}.quiz .sub{color:var(--soft);margin:0 0 6px}
.q{border-top:1px solid var(--line);padding:14px 0}.qq{font-weight:600;margin:0 0 10px}.qq span{background:var(--acc2);color:#fff;border-radius:8px;padding:2px 8px;font-size:13px;margin-right:6px}
.opts{display:grid;gap:8px}.opts button{font:inherit;text-align:left;padding:10px 14px;border-radius:12px;border:1px solid var(--line);background:var(--chip);color:var(--ink);cursor:pointer}
.opts button:hover{border-color:var(--acc2)}.opts button.ok{background:var(--ok);color:#fff;border-color:var(--ok)}.opts button.bad{background:var(--bad);color:#fff;border-color:var(--bad)}
.opts button:disabled{cursor:default}.why{display:none;color:var(--soft);font-size:15px;margin:8px 0 0}.q.done .why{display:block}
.score{font-weight:700;color:var(--acc2);margin:6px 0 0}
.share{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:26px 0}.share span{font-weight:600;color:var(--soft)}
.share a,.share button{font:600 14px Inter,sans-serif;padding:8px 14px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);text-decoration:none;cursor:pointer}
.share a:hover,.share button:hover{border-color:var(--acc);color:var(--acc)}
.sources{font-size:15px}.sources li{margin-bottom:4px;overflow-wrap:anywhere}
footer{background:var(--head);color:#bdb6d8;margin-top:56px;padding:30px 0 44px;font-size:14px}footer a{color:#d8d2f2;margin-right:14px}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""

JS = r"""
document.documentElement.classList.add('js');
(function(){
  var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  function fmt(n,dec){return n.toLocaleString('en-IN',{minimumFractionDigits:dec,maximumFractionDigits:dec});}
  function count(el){var to=parseFloat(el.dataset.to),dec=+el.dataset.dec||0,pre=el.dataset.pre||'',suf=el.dataset.suf||'',t0=null;
    if(reduce||isNaN(to))return;function step(t){if(!t0)t0=t;var p=Math.min(1,(t-t0)/1300),e=1-Math.pow(1-p,3);
    el.textContent=pre+fmt(to*e,dec)+suf;if(p<1)requestAnimationFrame(step);}requestAnimationFrame(step);}
  var io=new IntersectionObserver(function(es){es.forEach(function(x){if(!x.isIntersecting)return;x.target.classList.add('in');
    x.target.querySelectorAll('[data-to]').forEach(count);io.unobserve(x.target);});},{threshold:.25});
  document.querySelectorAll('.anim').forEach(function(el){io.observe(el);});
  document.querySelectorAll('.yt button').forEach(function(b){b.addEventListener('click',function(){var w=b.parentNode,f=document.createElement('iframe');
    f.src='https://www.youtube-nocookie.com/embed/'+w.dataset.id+'?autoplay=1';f.allow='autoplay; encrypted-media; picture-in-picture';f.allowFullscreen=true;
    f.title='YouTube video';b.replaceWith(f);});});
  document.querySelectorAll('.quiz').forEach(function(qz){var qs=qz.querySelectorAll('.q'),right=0,done=0;
    qs.forEach(function(q){q.querySelectorAll('button').forEach(function(b){b.addEventListener('click',function(){
      if(q.classList.contains('done'))return;q.classList.add('done');done++;
      q.querySelectorAll('button').forEach(function(o){o.disabled=true;if(o.dataset.ok==='1')o.classList.add('ok');});
      if(b.dataset.ok==='1')right++;else b.classList.add('bad');
      if(done===qs.length)qz.querySelector('.score').textContent='You got '+right+' of '+qs.length+(right===qs.length?'. Perfect score!':'. Share it and see if a friend can beat you.');});});});});
  document.querySelectorAll('[data-copy]').forEach(function(b){b.addEventListener('click',function(){
    try{navigator.clipboard.writeText(b.dataset.copy);b.textContent='Copied!';}catch(e){}});});
  var bar=document.getElementById('progress'),art=document.querySelector('article');
  if(bar&&art)addEventListener('scroll',function(){var r=art.getBoundingClientRect(),h=r.height-innerHeight;
    bar.style.width=Math.max(0,Math.min(100,-r.top/(h>0?h:1)*100))+'%';},{passive:true});
})();
"""

LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#2a2150"/>'
        '<rect x="7" y="17" width="4" height="8" rx="1.5" fill="#22b8d6"/><rect x="14" y="11" width="4" height="14" rx="1.5" fill="#ffb347"/>'
        '<rect x="21" y="6" width="4" height="19" rx="1.5" fill="#ff7a2f"/></svg>')

VER = hashlib.md5((CSS + JS).encode()).hexdigest()[:8]   # cache-buster: a new stylesheet/script gets a new URL

def page(path, title, desc, body, extra_head='', og_image='', band='', wide=False):
    url = SITE + path; t = title if title == NAME else f'{title} | {NAME}'
    og = f'<meta property="og:image" content="{E(og_image)}">' if og_image else ''
    return f"""<!doctype html>
<html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(t)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{NAME}"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}">{og}<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#17122b"><link rel="icon" href="/favicon.svg" type="image/svg+xml">{FONTS}<link rel="stylesheet" href="/style.css?v={VER}">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">{extra_head}<script src="/site.js?v={VER}" defer></script>
</head><body><div id="progress"></div>
<header class="top"><div class="wrap"><a class="logo" href="/">{LOGO}<span>{NAME}<small>by {AUTHOR}</small></span></a>
<nav><a href="/facts/">Facts</a><a href="/tech/">Tech</a><a href="/exam-pack/">Exam pack</a><a href="{YT}" rel="noopener">YouTube</a></nav></div></header>
{band}<main class="wrap{" wide" if wide else ""}">{body}</main>
<footer><div class="wrap"><p><b style="color:#fff">{NAME}</b> · A vision by {AUTHOR}</p><p>{E(TAGLINE)} Every number links to its source.</p>
<p><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy/">Privacy</a><a href="/feed.xml">RSS</a></p>
<p>© {dt.date.today().year} {NAME} · {AUTHOR}</p></div></footer>
</body></html>"""

def nice_date(s):
    try: return dt.date.fromisoformat(s).strftime('%-d %b %Y')
    except Exception: return s

def tile(e):
    cat = CAT_LABEL.get(e['cat'], '')
    s = e['summary']; s = s[:140] + ('…' if len(s) > 140 else '')
    return (f'<a class="tile" href="{e["url"]}">{hero_art(e, small=True)}<div class="body">'
            f'<span class="meta">{E(cat + " · " if cat else "")}{nice_date(e["date"])}</span><h3>{E(e["q"])}</h3><p>{E(s)}</p></div></a>')

EXAM_BOX = ('<div class="box"><span class="kicker">For aspirants</span><h2>Preparing for an exam?</h2><p>Every month we collect the most '
            'useful India numbers (economy, transport, environment, science, records) into one sourced fact pack for UPSC, SSC, '
            'banking and state exams.</p><a class="btn" href="/exam-pack/">See the exam fact pack</a></div>')

# ------------------------------------------------------------------ pages
def article_page(e, others):
    md = markdown.markdown(e['body'], extensions=['tables']).replace('<p>', '<p class="lead">', 1)
    # the first chart goes right after the lead paragraph; the rest in "The key numbers"
    hb = (e.get('hero') or {}).get('big')
    vis = [V for V in e['vis'] if not (V.get('type') == 'bigstat' and hb == fmt(V['value'], V))]   # don't repeat the hero number
    cards = [c for c in (visual(V) for V in vis) if c]
    parts = md.split('</p>', 1)
    md = parts[0] + '</p>' + image_block(e.get('image')) + (cards[0] if cards else '') + (parts[1] if len(parts) > 1 else '')
    rest = cards[1:]
    vids = ''
    if e['vid']: vids += yt_block(e['vid'], ('Watch: ' if e['long'] else 'Watch the 60-second Short: ') + e['title'], not e['long'])
    for v in e.get('videos', []): vids += yt_block(v['id'], v.get('title', ''), False)
    src = ''.join(f'<li><a href="{E(s["url"])}" rel="noopener nofollow">{E(s["name"])}</a></li>' for s in e['sources'])
    rel = [o for o in others if o['slug'] != e['slug']][:4]
    related = (f'<h2 class="sec">More {"Tech in Numbers" if e["sect"] == "tech" else "India numbers"}</h2>'
               f'<div class="grid2">{"".join(tile(o) for o in rel)}</div>') if rel else ''
    cat = CAT_LABEL.get(e['cat'], '')
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': e['q'], 'description': e['summary'][:300],
          'datePublished': e['date'], 'dateModified': e['date'], 'mainEntityOfPage': SITE + e['url'],
          'author': {'@type': 'Person', 'name': AUTHOR, 'url': SITE + '/about/'}, 'publisher': {'@type': 'Organization', 'name': NAME, 'url': SITE}}
    img = (e.get('image') or {}).get('src') or (f'https://i.ytimg.com/vi/{e["vid"]}/hqdefault.jpg' if e['vid'] else '')
    if img: ld['image'] = img
    sect = 'Tech in Numbers' if e['sect'] == 'tech' else 'Facts'
    body = (f'<article><p class="crumb meta"><a href="/{e["sect"]}/">{sect}</a>{E(" · " + cat if cat and e["sect"] != "tech" else "")} · {nice_date(e["date"])}</p>'
            f'<h1>{E(e["q"])}</h1><p class="byline"><span class="av">AG</span><span>By <b>{AUTHOR}</b> · {NAME}</span></p>{hero_art(e)}{md}'
            + (f'<h2>The key numbers</h2><div class="grid">{"".join(rest)}</div>' if rest else '')
            + vids + quiz_block(e['quiz']) + share_block(e)
            + f'<h2>Sources</h2><ol class="sources">{src}</ol></article>' + EXAM_BOX + related)
    head = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    return page(e['url'], e['q'], e['summary'][:155], body, head, img)

def static_pages():
    P = {}
    P['/about/'] = ('About', f'{NAME} answers questions about India with real, sourced numbers.', f"""
<article><h1 style="margin-top:30px">About {NAME}</h1>
<p class="lead">{NAME} answers one question about India at a time, using real numbers from official and reputable sources.</p>
<p>How many tigers live in India? How many UPI payments happen every second? Is Bengaluru's traffic really the worst? Every article
starts with a question people actually ask, finds solid numbers, and links every one of them to its source: government ministries,
PIB, RBI, NPCI, ISRO, the Census, the World Bank, the UN, research firms, or reputable news outlets quoting them.</p>
<h2>How we work</h2>
<ul><li>Official data first. When sources disagree, we say so, and use the official figure or show both.</li>
<li>We show the year of every figure, and update articles when newer data is released.</li>
<li>We calculate "per day" and "per second" numbers from the official totals and say so.</li>
<li>No opinions on politics or religion. Just the numbers.</li></ul>
<h2>Who's behind it</h2><p>{NAME} is a vision by <b>{AUTHOR}</b>: a project to make India's official data easy, visual and fun to
explore, one question at a time.</p>
<h2>Videos</h2><p>Many articles also have a short video on our <a href="{YT}">YouTube channel</a>, presented by our panel of animated hosts.</p>
<p>Spotted a mistake? Please <a href="/contact/">tell us</a> and we'll fix it.</p></article>""")
    P['/contact/'] = ('Contact', f'How to contact {NAME}.', f"""
<article><h1 style="margin-top:30px">Contact</h1>
<p class="lead">Found a wrong number, have a question you'd like answered, or want to work with us?</p>
<p>Email: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p>You can also leave a comment on any of our <a href="{YT}">YouTube videos</a>. We read them all, and the best questions become future articles.</p></article>""")
    P['/privacy/'] = ('Privacy policy', f'Privacy policy for {NAME}.', f"""
<article><h1 style="margin-top:30px">Privacy policy</h1><p class="meta">Last updated: {nice_date(dt.date.today().isoformat())}</p>
<p>{NAME} ({SITE.replace('https://', '')}) is a free information website. This page explains what data is collected when you use it.</p>
<h2>What we collect</h2><p>We do not ask you to create an account, and we do not use our own cookies or tracking scripts.
Our hosting provider (Cloudflare) processes basic technical data, such as IP addresses, to deliver the site and protect it from abuse.
Fonts are loaded from Google Fonts. Quiz answers stay in your browser and are never sent to us.</p>
<h2>Videos and links</h2><p>Videos are loaded from YouTube (in privacy-enhanced mode) only when you press play. Articles also link to the
sources of our numbers. Those sites have their own privacy policies.</p>
<h2>Advertising</h2><p>We may show advertising in future, for example through Google AdSense. If we do, third-party vendors, including Google,
may use cookies to serve ads based on your visits to this and other websites. You can opt out of personalised advertising in
<a href="https://adssettings.google.com">Google's Ads Settings</a>. We will update this page before any advertising is added.</p>
<h2>Purchases</h2><p>If you buy a fact pack, the payment is handled by the payment platform shown at checkout. We never see your card or bank details.</p>
<h2>Contact</h2><p>Questions about privacy: <a href="mailto:{EMAIL}">{EMAIL}</a>.</p></article>""")
    P['/exam-pack/'] = ('Exam fact pack', 'A monthly pack of sourced India numbers for UPSC, SSC, banking and state exams.', f"""
<article><p class="crumb"><span class="kicker">Coming soon</span></p><h1>The monthly India in Numbers exam pack</h1>
<p class="lead">The most exam-worthy India numbers of the month, in one clean, printable PDF. Every figure sourced.</p>
<ul><li>Economy and digital payments: UPI, GDP, inflation, trade</li><li>Transport and infrastructure: railways, flights, roads</li>
<li>Environment and wildlife: forests, tigers, energy</li><li>Science, tech and space: ISRO, phones, 5G, records</li>
<li>Each number with its year and official source, so you can quote it with confidence</li><li>A practice quiz at the end of every pack</li></ul>
<p>Built for UPSC, SSC, banking, railway and state PSC aspirants. The first pack is being prepared now.</p>
<p>Want it when it's ready? Email <a href="mailto:{EMAIL}?subject=Exam%20pack">{EMAIL}</a> with the subject "Exam pack",
or follow us on <a href="{YT}">YouTube</a>.</p></article>""")
    return P

def band(kicker, h1, p, extra=''):
    return f'<section class="band"><div class="wrap" style="max-width:1100px"><span class="kicker">{kicker}</span><h1>{h1}</h1><p>{p}</p>{extra}</div></section>'

def build(include_all=False):
    eps = load(include_all); tech = load_tech(); allp = sorted(eps + tech, key=lambda x: x['date'], reverse=True)
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    def write(path, text):
        f = os.path.join(OUT, path.strip('/'), 'index.html') if path.endswith('/') else os.path.join(OUT, path.lstrip('/'))
        os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w', encoding='utf-8').write(text)
    open(os.path.join(OUT, 'style.css'), 'w').write(CSS.strip())
    open(os.path.join(OUT, 'site.js'), 'w').write(JS.strip())
    open(os.path.join(OUT, '_headers'), 'w').write('/*.html\n  Cache-Control: public, max-age=0, must-revalidate\n/\n  Cache-Control: public, max-age=0, must-revalidate\n')
    open(os.path.join(OUT, 'favicon.svg'), 'w').write(LOGO.replace('aria-hidden="true"', 'xmlns="http://www.w3.org/2000/svg"'))
    for e in eps: write(e['url'], article_page(e, eps))
    for t in tech: write(t['url'], article_page(t, tech))
    wide = 'max-width:1100px'
    tick = ''.join(f'<a href="{x["url"]}"><b>{E(x["hero"]["big"])}</b><span>{E(x["q"])}</span></a>' for x in allp[:4] if x.get('hero'))
    home = ('<div>'
            f'<h2 class="sec">Latest facts <a href="/facts/">All facts →</a></h2><div class="grid2">{"".join(tile(e) for e in eps[:9])}</div>'
            + (f'<h2 class="sec">Tech in Numbers <a href="/tech/">All tech →</a></h2><div class="grid2">{"".join(tile(t) for t in tech[:6])}</div>' if tech else '')
            + EXAM_BOX + '</div>')
    write('/', page('/', NAME, TAGLINE + ' New facts every day: transport, money, nature, space, tech and more.', home,
                    band=band('New facts every day', 'India, explained in numbers', E(TAGLINE) + ' Every figure links to its source.',
                              f'<p class="vision">A vision by {AUTHOR}</p><div class="tickers">{tick}</div>'), wide=True))
    write('/facts/', page('/facts/', 'All facts', f'Every {NAME} article: sourced answers to questions about India.',
                          f'<div class="grid2" style="margin-top:28px">{"".join(tile(e) for e in eps)}</div>',
                          band=band('Facts', 'All facts', f'{len(eps)} questions about India, answered with sourced numbers.'), wide=True))
    write('/tech/', page('/tech/', 'Tech in Numbers', 'Research articles on the hottest tech topics, told through Indian data: phones, AI, 5G, startups, chips and more.',
                         f'<div class="grid2" style="margin-top:28px">{"".join(tile(t) for t in tech)}</div>',
                         band=band('Tech in Numbers', 'Tech, explained with Indian data', 'Research articles on the biggest tech stories, with every number sourced.'), wide=True))
    for path, (t, desc, body) in static_pages().items(): write(path, page(path, t, desc, body))
    write('/404.html', page('/404.html', 'Page not found', 'Page not found.', '<p style="margin:30px 0"><a href="/">Go to the latest facts →</a></p>',
                            band=band('404', 'That page isn\'t here', 'It may have moved.')))
    today = dt.date.today().isoformat()
    urls = [('/', allp[0]['date'] if allp else today), ('/facts/', eps[0]['date'] if eps else today), ('/tech/', tech[0]['date'] if tech else today)] + \
           [(x['url'], x['date']) for x in allp] + [(p, today) for p in static_pages()]
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + ''.join(f'<url><loc>{SITE}{u}</loc><lastmod>{m}</lastmod></url>' for u, m in urls) + '</urlset>\n')
    open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    def rfc(s): return dt.datetime.fromisoformat(s).strftime('%a, %d %b %Y 06:00:00 +0530')
    open(os.path.join(OUT, 'feed.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{NAME}</title><link>{SITE}/</link><description>{E(TAGLINE)}</description>'
        + ''.join(f'<item><title>{E(e["q"])}</title><link>{SITE}{e["url"]}</link><guid>{SITE}{e["url"]}</guid>'
                  f'<pubDate>{rfc(e["date"])}</pubDate><description>{E(e["summary"])}</description></item>' for e in allp[:30])
        + '</channel></rss>\n')
    print(f'site: {len(eps)} fact articles, {len(tech)} tech articles -> {OUT}')

if __name__ == '__main__':
    build('--all' in sys.argv)
