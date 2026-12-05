#!/usr/bin/env python3
"""Build the indiainnumbers.org website from the episodes and the Tech in Numbers posts.

    python3 engine/build_site.py            # -> _site/  (only episodes already public on YouTube)
    python3 engine/build_site.py --all      # also unpublished ones (local preview only, never deploy this)

Pages
  /facts/<slug>/  every public episode with episodes/<folder>/article.md
  /facts/<slug>/  also every standalone facts/<date>_<slug>/post.json + article.md whose date has arrived (daily article, no video)
  /tech/<slug>/   every tech/<date>_<slug>/post.json + article.md whose date has arrived
Per article, optional files next to article.md:
  quiz.json   [{"q": "...", "options": ["a", "b", "c", "d"], "answer": 1, "why": "..."}]   (10 questions, answer = index)
  extras.json {"hero": {"big": "3,682", "label": "..."},                                   (headline number card)
               "image": {"src": "https://upload.wikimedia.org/...", "alt": "...", "credit": "Photo: X / Wikimedia Commons, CC BY-SA 4.0", "link": "https://commons.wikimedia.org/wiki/File:..."},
               "flow": {"title": "...", "steps": ["...", "..."]},                         (animated flowchart)
               "videos": [{"id": "<YouTube id>", "title": "..."}]}                         (extra embeds, official channels only)
  Tech and standalone facts posts may put the same keys straight into post.json.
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
    cj = os.path.join(ROOT, 'site', 'photos', kw['slug'], 'credits.json')
    photos = [dict(c, src=f"/photos/{kw['slug']}/{c['file']}") for c in jload(cj, [])
              if os.path.exists(os.path.join(ROOT, 'site', 'photos', kw['slug'], c['file']))]
    return dict(d=d, body=body, summary=first_para(body), photos=photos, quiz=jload(os.path.join(folder, 'quiz.json'), []),
                vis=vis[:9], hero=ex.get('hero') or auto_hero(d, vis), image=ex.get('image'), videos=ex.get('videos', []),
                sources=d.get('sources', []), **kw)

def load(include_all=False):
    cats = log_categories(); eps = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'episodes', 'ep*', 'episode.json'))):
        folder = os.path.dirname(p); art = os.path.join(folder, 'article.md')
        if not os.path.exists(art): continue
        d = json.load(open(p, encoding='utf-8')); u = d.get('upload') or {}
        now = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime('%Y-%m-%dT%H:%M')
        live = u.get('published') or (u.get('video_id') and not u.get('error') and (u.get('publish_at') or '9')[:16] <= now)
        if not (live or include_all): continue
        when = (u.get('published') or (u.get('publish_at') or '')[:10] or (d.get('github') or {}).get('made') or '2026-01-01')[:10]
        eps.append(entry(d, folder, open(art, encoding='utf-8').read().strip(), ep=int(d['ep']), slug=d['slug'], q=d['topic'],
                         title=clean_title(d['title']), date=when, cat=cats.get(int(d['ep']), ''), vid=u.get('video_id'),
                         long=d.get('kind') == 'long', url=f"/facts/{d['slug']}/", sect='facts', vis=visuals_of(d)))
    return sorted(eps, key=lambda e: (e['date'], e['ep']), reverse=True)

def load_posts(section):
    """Standalone posts: tech/<date>_<slug>/ (Tech in Numbers) or facts/<date>_<slug>/ (daily India facts, no video)."""
    posts, today = [], dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()
    for p in sorted(glob.glob(os.path.join(ROOT, section, '*', 'post.json'))):
        folder = os.path.dirname(p); art = os.path.join(folder, 'article.md')
        if not os.path.exists(art): continue
        d = json.load(open(p, encoding='utf-8'))
        if d['date'] > today: continue
        cat = 'tech' if section == 'tech' else d.get('category', '')
        posts.append(entry(d, folder, open(art, encoding='utf-8').read().strip(), ep=0, slug=d['slug'], q=d['title'],
                           title=d['title'], date=d['date'], cat=cat, vid=None, long=False, url=f"/{section}/{d['slug']}/",
                           sect=section, vis=[V for V in d.get('charts', []) if V.get('type')]))
    return sorted(posts, key=lambda e: (e['date'], e['slug']), reverse=True)

def load_tech(): return load_posts('tech')

def load_facts(include_all=False):
    """Fact articles from the videos plus the standalone daily facts posts, newest first (a video article wins a slug clash)."""
    eps = load(include_all); seen = {e['slug'] for e in eps}
    return sorted(eps + [f for f in load_posts('facts') if f['slug'] not in seen], key=lambda e: (e['date'], e['ep']), reverse=True)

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
    return f'<figure class="card anim reveal {t}">{head}{inner}</figure>'

# ------------------------------------------------------------------ blocks
def hero_art(e, small=False):
    a, b = CAT_COL.get(e['cat'], ('#5b3fd6', '#ff7a2f')); h = e.get('hero') or {}
    if small and e.get('photos'):
        return (f'<div class="thumb photo-thumb" style="--a:{a};--b:{b}"><img src="{E(e["photos"][0]["src"])}" alt="{E(e["photos"][0].get("desc") or e["q"])}" loading="lazy">'
                f'<b>{E(h.get("big", ""))}</b></div>')
    bars = ''.join(f'<rect x="{20 + i * 34}" y="{120 - hgt}" width="22" height="{hgt}" rx="4" style="--i:{i}"/>'
                   for i, hgt in enumerate((30, 52, 40, 70, 58, 88, 76, 104)))
    deco = f'<svg class="deco" viewBox="0 0 300 130" aria-hidden="true">{bars}</svg>'
    if small:
        return f'<div class="thumb" style="--a:{a};--b:{b}">{deco}<b>{E(h.get("big", ""))}</b></div>'
    return (f'<div class="heroart anim" style="--a:{a};--b:{b}">{deco}<div class="hnum">{E(h.get("big", ""))}</div>'
            f'<div class="hlab">{E(h.get("label", ""))}</div></div>') if h else ''

def yt_block(vid, title, short):
    return (f'<div class="yt{" short" if short else ""}" data-id="{E(vid)}"><button type="button" aria-label="Play video: {E(title)}">'
            f'<img src="https://i.ytimg.com/vi/{E(vid)}/hqdefault.jpg" alt="Video thumbnail: {E(title)}" loading="lazy"><span class="play"></span></button>'
            f'<noscript><a href="https://www.youtube.com/watch?v={E(vid)}">Watch on YouTube</a></noscript>'
            f'<p class="cap">{E(title)}</p></div>')

def quiz_block(quiz, label='Quick quiz', title='Test yourself', qid=''):
    if not quiz: return ''
    qs = []
    for n, q in enumerate(quiz):
        opts = ''.join(f'<button type="button" data-k="{"ABCD"[i]}" data-ok="{1 if i == q["answer"] else 0}">{E(o)}</button>' for i, o in enumerate(q['options'][:4]))
        nxt = 'Next question →' if n < len(quiz) - 1 else 'See my score →'
        qs.append(f'<div class="q"><p class="qq">{E(q["q"])}</p><div class="opts">{opts}</div>'
                  f'<p class="why">{E(q.get("why", ""))}</p><button type="button" class="btn qnext">{nxt}</button>'
                  f'<noscript><p>Answer: {E(q["options"][q["answer"]])}. {E(q.get("why", ""))}</p></noscript></div>')
    return (f'<section class="quiz reveal"{f' id="{qid}"' if qid else ''}><div class="in2"><div class="qhead"><div><span class="label">{E(label)}</span><h2>{E(title)}</h2></div>'
            f'<span class="qcount">1 / {len(quiz)}</span></div><div class="qbar"><i></i></div>{"".join(qs)}'
            f'<div class="result" aria-live="polite"><span class="label">Your score</span><div class="scorebig"></div><p class="msg"></p>'
            f'<div class="cta"><a class="btn wa" href="#" rel="noopener">Challenge a friend on WhatsApp</a><button type="button" class="btn ghost retry">Try again</button></div></div>'
            f'</div></section>')

ICONS = {
 'wa': '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#25D366" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2z"/>'
       '<path fill="#fff" d="M17.2 14.4c-.3-.1-1.7-.8-1.9-.9-.3-.1-.5-.1-.7.1l-.9 1.1c-.2.2-.3.2-.6.1a7 7 0 0 1-3.5-3c-.3-.4.3-.4.8-1.4.1-.2 0-.3 0-.5l-.9-2.1c-.2-.5-.5-.5-.7-.5h-.6c-.2 0-.5.1-.8.4-.3.3-1 1-1 2.4s1 2.8 1.2 3c.1.2 2 3.1 5 4.3 1.8.8 2.6.8 3.5.7.6-.1 1.7-.7 2-1.4.2-.7.2-1.3.2-1.4-.1-.2-.3-.3-.6-.4z"/></svg>',
 'x': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="5" fill="#000"/>'
      '<path fill="#fff" d="M13.6 10.8 19 4.5h-1.3l-4.7 5.5-3.8-5.5H4.9l5.7 8.3-5.7 6.7h1.3l5-5.8 4 5.8h4.3l-5.9-8.7zm-1.8 2-.6-.8-4.6-6.6h2l3.7 5.3.6.8 4.8 6.9h-2l-3.9-5.6z"/></svg>',
 'li': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="5" fill="#0A66C2"/>'
       '<path fill="#fff" d="M7.1 9.5h2.4V18H7.1zM8.3 5.6a1.4 1.4 0 1 1 0 2.8 1.4 1.4 0 0 1 0-2.8zM11 9.5h2.3v1.2c.3-.6 1.1-1.4 2.4-1.4 2.5 0 3 1.7 3 3.8V18h-2.4v-4.3c0-1 0-2.3-1.4-2.3s-1.6 1.1-1.6 2.2V18H11z"/></svg>',
 'tg': '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12" fill="#229ED9"/>'
       '<path fill="#fff" d="m5.4 11.7 11.6-4.5c.5-.2 1 .1.8.9l-2 9.3c-.1.7-.5.8-1.1.5l-3-2.2-1.5 1.4c-.2.2-.3.3-.6.3l.2-3.1 5.6-5c.2-.2 0-.3-.4-.1l-6.9 4.3-3-.9c-.6-.2-.7-.6.3-1z"/></svg>',
 'link': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="5" fill="#2a2343"/><path fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" '
         'd="M10.5 13.5a3.5 3.5 0 0 0 5 0l2.5-2.5a3.5 3.5 0 0 0-5-5l-1 1M13.5 10.5a3.5 3.5 0 0 0-5 0L6 13a3.5 3.5 0 0 0 5 5l1-1"/></svg>',
}

def share_block(e):
    from urllib.parse import quote
    u = SITE + e['url']; t = e['q']
    links = [('wa', 'WhatsApp', f'https://wa.me/?text={quote(t + " " + u)}'),
             ('x', 'X', f'https://twitter.com/intent/tweet?text={quote(t)}&url={quote(u)}'),
             ('li', 'LinkedIn', f'https://www.linkedin.com/sharing/share-offsite/?url={quote(u)}'),
             ('tg', 'Telegram', f'https://t.me/share/url?url={quote(u)}&text={quote(t)}')]
    out = ''.join(f'<a class="ico" href="{h}" rel="noopener" title="Share on {n}" aria-label="Share on {n}">{ICONS[k]}</a>' for k, n, h in links)
    return (f'<div class="share"><span>Share</span>{out}<button type="button" class="ico" data-copy="{E(u)}" title="Copy link" aria-label="Copy link">'
            f'{ICONS["link"]}</button><em class="copied" aria-live="polite"></em></div>')

def commons_fig(ph, cls='photo'):
    lic = f'<a href="{E(ph["license_url"])}" rel="noopener nofollow">{E(ph["license"])}</a>' if ph.get('license_url') else E(ph['license'])
    return (f'<figure class="{cls} reveal"><img src="{E(ph["src"])}" alt="{E(ph.get("desc") or ph.get("query", ""))}" loading="lazy">'
            f'<figcaption>Photo: {E(ph["artist"])} / <a href="{E(ph["page"])}" rel="noopener nofollow">Wikimedia Commons</a>, {lic}</figcaption></figure>')

def image_block(im):
    if not im: return ''
    link = f' <a href="{E(im["link"])}" rel="noopener nofollow">source</a>' if im.get('link') else ''
    return (f'<figure class="photo"><img src="{E(im["src"])}" alt="{E(im.get("alt", ""))}" loading="lazy">'
            f'<figcaption>{E(im.get("credit", ""))}{link}</figcaption></figure>')

# ------------------------------------------------------------------ page shell
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">')

ASSETS = os.path.join(ROOT, 'site', 'assets')
CSS = open(os.path.join(ASSETS, 'style.css'), encoding='utf-8').read()
JS = open(os.path.join(ASSETS, 'site.js'), encoding='utf-8').read()
PORTFOLIO = 'https://aniketghosh98.netlify.app/'
def photo(name, alt, cls=''):
    """The creator's photo (downloaded into _site/img/ by the workflow); hides itself if missing."""
    return f'<img src="/img/{name}" alt="{E(alt)}" class="{cls}" loading="lazy" onerror="this.style.display=\'none\'">'

LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#2a2150"/>'
        '<rect x="7" y="17" width="4" height="8" rx="1.5" fill="#22b8d6"/><rect x="14" y="11" width="4" height="14" rx="1.5" fill="#ffb347"/>'
        '<rect x="21" y="6" width="4" height="19" rx="1.5" fill="#ff7a2f"/></svg>')

VER = hashlib.md5((CSS + JS).encode()).hexdigest()[:8]   # cache-buster: a new stylesheet/script gets a new URL

SPLASH_HEAD = ("<script>(function(){try{var n=(performance.getEntriesByType('navigation')[0]||{}).type,r=document.referrer,i=false;"
               "try{i=!!r&&new URL(r).origin===location.origin}catch(e){}"
               "if(n==='reload'||(!i&&n!=='back_forward'))document.documentElement.classList.add('splash')}catch(e){}})();</script>")

SPLASH_NUMS = []   # filled in build(): the site's real headline numbers

def splash_html():
    """Cinematic opener: columns of real India numbers flash and race up and down, then the title slams in."""
    import random
    rnd = random.Random(7)
    pool = [n for n in SPLASH_NUMS if n] + ['741 crore', '25.47 bn', '1.4 bn', '₹1 lakh cr', '270.8 GW', '11,098 km', '3,682',
            '69,000', '2 crore', '9,500/sec', '357.7 MT', '−23%', '28 states', '22 languages', '1,46,000 km', '58 reserves']
    cols = []
    for c in range(12):
        items = ''.join(f'<span style="--d:{rnd.random() * 0.5:.2f}s" class="c{rnd.randrange(4)}">{E(rnd.choice(pool))}</span>' for _ in range(14))
        cols.append(f'<div class="col {"up" if c % 2 else "down"}" style="--sp:{rnd.uniform(1.6, 2.6):.2f}s;--o:{rnd.uniform(.35, 1):.2f}">{items}</div>')
    def letters(word, start, cls=''):
        return ''.join(f'<span class="{cls}" style="--i:{start + k}">{E(ch)}</span>' for k, ch in enumerate(word))
    t = letters('India', 0) + ' ' + letters('in', 5) + ' ' + letters('Numbers', 7, 'accent')
    return (f'<div id="splash" role="presentation"><div class="rain">{"".join(cols)}</div><div class="flash"></div>'
            f'<div class="sp"><div class="bars"><i></i><i></i><i></i><i></i><i></i></div>'
            f'<div class="sp-title" aria-hidden="true">{t}</div><p class="by">A vision by <b>{AUTHOR}</b></p><div class="load"><i></i></div></div></div>')

TABS = [('/', 'Home', '<path d="M3 11 12 4l9 7v9h-6v-6H9v6H3z"/>'),
        ('/facts/', 'Facts', '<path d="M5 20V10M10 20V4M15 20v-8M20 20V7"/>'),
        ('/tech/', 'Tech', '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>'),
        ('/exam-pack/', 'Prep', '<path d="M4 6h11v14H4zM8 2h12v14"/><path d="M7 11h5M7 15h5"/>'),
        ('/saved/', 'Saved', '<path d="M12 21s-7-4.5-9-9a5 5 0 0 1 9-3 5 5 0 0 1 9 3c-2 4.5-9 9-9 9z"/>')]

def tabbar(path):
    out = []
    for href, label, icon in TABS:
        on = (path == href) or (href != '/' and path.startswith(href))
        out.append(f'<a href="{href}"{" class=on" if on else ""}><svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg><span>{label}</span></a>')
    return ''.join(out)

def page(path, title, desc, body, extra_head='', og_image='', band='', wide=False, splash=False, canonical=True):
    url = SITE + path; t = title if title == NAME else f'{title} | {NAME}'
    if len(t) > 60 and title != NAME: t = title   # Google shows ~60 characters: keep the question visible
    og = f'<meta property="og:image" content="{E(og_image)}">' if og_image else ''
    return f"""<!doctype html>
<html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(t)}</title><meta name="description" content="{E(desc)}">{f'<link rel="canonical" href="{url}">' if canonical else ''}
<meta property="og:type" content="website"><meta property="og:site_name" content="{NAME}"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}">{og}<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#05060f"><link rel="icon" href="/favicon.svg" type="image/svg+xml">{FONTS}<link rel="stylesheet" href="/style.css?v={VER}">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">{SPLASH_HEAD if splash else ''}{extra_head}<script src="/site.js?v={VER}" defer></script>
</head><body class="{'home' if path == '/' else 'inner'}">{splash_html() if splash else ''}<canvas id="stars" aria-hidden="true"></canvas><div id="progress"></div>
<header class="top"><div class="wrap"><a class="logo" href="/">{LOGO}<span>{NAME}<small>by {AUTHOR}</small></span></a>
<nav><a href="/facts/">Facts</a><a href="/tech/">Tech</a><a href="/exam-pack/">Free prep</a><a href="/saved/">♡ Saved</a><a href="/faceify/">Faceify</a><a href="{YT}" rel="noopener">YouTube</a></nav></div></header>
{band}<main class="wrap{" wide" if wide else ""}">{body}</main>
<nav class="tabbar" aria-label="Main">{tabbar(path)}</nav>
<footer><div class="wrap"><p class="sig">{NAME}</p><p>A vision by <a href="/about/">{AUTHOR}</a></p><p>{E(TAGLINE)} Every number links to its source.</p>
<p><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy/">Privacy</a><a href="/faceify/">Faceify: free ASCII portrait maker</a><a href="/feed.xml">RSS</a></p>
<p>© {dt.date.today().year} {NAME} · {AUTHOR}</p></div></footer>
</body></html>"""

def nice_date(s):
    try: return dt.date.fromisoformat(s).strftime('%-d %b %Y')
    except Exception: return s

def tile(e):
    cat = CAT_LABEL.get(e['cat'], '')
    s = e['summary']; s = s[:140] + ('…' if len(s) > 140 else '')
    return (f'<a class="tile reveal" href="{e["url"]}">{hero_art(e, small=True)}<div class="body">'
            f'<span class="meta">{E(cat + " · " if cat else "")}{nice_date(e["date"])}</span><h3>{E(e["q"])}</h3><p>{E(s)}</p></div></a>')

EXAM_BOX = ('<div class="box reveal"><span class="kicker">For aspirants · free</span><h2>Preparing for an exam?</h2><p>Free practice sets: '
            '10 exam-style questions for each topic (economy, geography, environment, transport, science and tech), every answer '
            'sourced and explained. Great for UPSC, SSC, banking and state exams.</p><a class="btn" href="/exam-pack/">Start practising free ↗</a></div>')

# ------------------------------------------------------------------ pages
def article_page(e, others):
    md = markdown.markdown(e['body'], extensions=['tables']).replace('<p>', '<p class="lead">', 1)
    # the first chart goes right after the lead paragraph; the rest in "The key numbers"
    hb = (e.get('hero') or {}).get('big')
    vis = [V for V in e['vis'] if not (V.get('type') == 'bigstat' and hb == fmt(V['value'], V))]   # don't repeat the hero number
    cards = [c for c in (visual(V) for V in vis) if c]
    parts = md.split('</p>', 1)
    rest_md = parts[1] if len(parts) > 1 else ''
    ph = e.get('photos', [])
    if len(ph) > 1:   # put the other photos before the 2nd and 4th sections
        secs = rest_md.split('<h2>')
        for k, extra in zip((2, 4), ph[1:3]):
            if k < len(secs): secs[k] = commons_fig(extra) + secs[k]
        rest_md = '<h2>'.join(secs)
    md = parts[0] + '</p>' + image_block(e.get('image')) + (cards[0] if cards else '') + rest_md
    rest = cards[1:]
    vids = ''
    if e['vid']: vids += yt_block(e['vid'], ('Watch: ' if e['long'] else 'Watch the 60-second Short: ') + e['title'], not e['long'])
    for v in e.get('videos', []): vids += yt_block(v['id'], v.get('title', ''), False)
    src = ''.join(f'<li><a href="{E(s["url"])}" rel="noopener nofollow">{E(s["name"])}</a></li>' for s in e['sources'])
    pool = [o for o in others if o['slug'] != e['slug']]
    rel = ([o for o in pool if o['cat'] and o['cat'] == e['cat']] + [o for o in pool if not (o['cat'] and o['cat'] == e['cat'])])[:6]
    related = (f'<div class="sec"><span class="label">Keep exploring</span><h2>More {"Tech in Numbers" if e["sect"] == "tech" else "India numbers"}</h2></div>'
               f'<div class="grid2">{"".join(tile(o) for o in rel)}</div>') if rel else ''
    cat = CAT_LABEL.get(e['cat'], '')
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': e['q'], 'description': e['summary'][:300],
          'datePublished': e['date'], 'dateModified': e['date'], 'mainEntityOfPage': SITE + e['url'],
          'author': {'@type': 'Person', 'name': AUTHOR, 'url': SITE + '/about/'}, 'publisher': {'@type': 'Organization', 'name': NAME, 'url': SITE}}
    img = (SITE + e['photos'][0]['src'] if e.get('photos') else '') or (e.get('image') or {}).get('src') or (f'https://i.ytimg.com/vi/{e["vid"]}/hqdefault.jpg' if e['vid'] else '')
    if img: ld['image'] = img
    sect = 'Tech in Numbers' if e['sect'] == 'tech' else 'Facts'
    crumbs = [('Home', SITE + '/'), (sect, f'{SITE}/{e["sect"]}/')]
    if e['sect'] == 'facts' and e['cat'] in HUBS: crumbs.append((CAT_LABEL.get(e['cat'], e['cat']), SITE + hub_url(e['cat'])))
    crumbs.append((e['q'], SITE + e['url']))
    graph = [ld, {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': n, 'item': u} for i, (n, u) in enumerate(crumbs, 1)]}]
    vlist = ([{'id': e['vid'], 'title': e['title']}] if e['vid'] else []) + [{'id': v['id'], 'title': v.get('title') or e['q']} for v in e.get('videos', [])]
    for v in vlist:   # lets Google list the page in video results
        graph.append({'@context': 'https://schema.org', '@type': 'VideoObject', 'name': v['title'] or e['q'],
                      'description': e['summary'][:300] or e['q'], 'thumbnailUrl': f'https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg',
                      'uploadDate': e.get('video_date') or e['date'], 'embedUrl': f'https://www.youtube.com/embed/{v["id"]}',
                      'contentUrl': f'https://www.youtube.com/watch?v={v["id"]}'})
    catlink = (f' · <a href="{hub_url(e["cat"])}">{E(cat)}</a>' if e['cat'] in HUBS else E(" · " + cat)) if cat and e["sect"] != "tech" else ''
    body = (f'<article><p class="crumb label"><a href="/{e["sect"]}/">{sect}</a>{catlink} · {nice_date(e["date"])}</p>'
            f'<h1>{E(e["q"])}</h1><p class="byline">{photo("me.webp", AUTHOR, "av")}<span>By <a href="/about/"><b>{AUTHOR}</b></a> · {NAME}</span>'
            f'<button type="button" class="fav" data-url="{E(e["url"])}" data-title="{E(e["q"])}" data-big="{E((e.get("hero") or {}).get("big", ""))}" '
            f'data-img="{E(e["photos"][0]["src"] if e.get("photos") else "")}" aria-pressed="false"><span class="h">♡</span> <span class="t">Save</span></button></p>'
            f'{commons_fig(e["photos"][0], "photo lead-photo") if e.get("photos") else ""}{hero_art(e)}{md}'
            + (f'<p class="label" style="margin-top:44px">The key numbers</p><div class="grid">{"".join(rest)}</div>' if rest else '')
            + vids + quiz_block(e['quiz']) + share_block(e)
            + f'<h2>Sources</h2><ol class="sources">{src}</ol></article>' + EXAM_BOX + related)
    head = ''.join(f'<script type="application/ld+json">{json.dumps(g, ensure_ascii=False)}</script>' for g in graph)
    return page(e['url'], e['q'], e['summary'][:155], body, head, img)


# ------------------------------------------------------------------ topic hubs, merges, structured data
HUBS: set = set()   # categories with enough fact articles to get their own landing page (filled in build)

def hub_url(cat): return f'/facts/topic/{cat}/'

def ld_script(obj): return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'

def item_list(items, name):
    return ld_script({'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': name, 'mainEntity': {
        '@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i, 'url': SITE + x['url'], 'name': x['q']}
                                                 for i, x in enumerate(items, 1)]}})

def apply_merges(eps):
    """A post.json may say "supersedes": "<old slug>" when it replaces an older article on the same question.
    The old article is dropped, its YouTube video moves to the new page, and the old URL redirects (301)."""
    by = {e['slug']: e for e in eps}; redirects = []
    for e in list(eps):
        old = e['d'].get('supersedes')
        if not old or old not in by or old == e['slug']: continue
        o = by[old]
        if o.get('vid') and not e.get('vid'):
            e['videos'] = [{'id': o['vid'], 'title': 'Watch the 60-second Short: ' + o['title']}] + e.get('videos', [])
            e['video_date'] = o['date']
        redirects.append((o['url'], e['url'])); eps.remove(o)
    return eps, redirects

def static_pages():
    P = {}
    P['/about/'] = ('About', f'{NAME} answers questions about India with real, sourced numbers.', f"""
<article><p class="crumb label">00 / About</p><h1>About {NAME}</h1>
<p class="lead">{NAME} answers one question about India at a time, using real numbers from official and reputable sources.</p>
<p>How many tigers live in India? How many UPI payments happen every second? Is Bengaluru's traffic really the worst? Every article
starts with a question people actually ask, finds solid numbers, and links every one of them to its source: government ministries,
PIB, RBI, NPCI, ISRO, the Census, the World Bank, the UN, research firms, or reputable news outlets quoting them.</p>
<h2>How we work</h2>
<ul><li>Official data first. When sources disagree, we say so, and use the official figure or show both.</li>
<li>We show the year of every figure, and update articles when newer data is released.</li>
<li>We calculate "per day" and "per second" numbers from the official totals and say so.</li>
<li>No opinions on politics or religion. Just the numbers.</li></ul>
<h2>Who's behind it</h2>
<div class="creator">{photo("me.webp", AUTHOR)}<div><p style="margin:0">{NAME} is a vision by <b>{AUTHOR}</b>, a software engineer from India who
builds AI systems by day and is an author and explorer by instinct. {NAME} makes India's official data easy, visual
and fun to explore, one question at a time.</p><p style="margin:10px 0 0"><a href="{PORTFOLIO}" rel="noopener">See more of {AUTHOR.split()[0]}'s work ↗</a></p></div></div>
<div class="gallery">{photo("explorer.webp", AUTHOR + " at a scenic mountain overlook")}{photo("author.webp", AUTHOR + " writing, with books and a telescope")}{photo("mountain.webp", AUTHOR + " at a scenic lookout")}</div>
<h2>Videos</h2><p>Many articles also have a short video on our <a href="{YT}">YouTube channel</a>, presented by our panel of animated hosts.</p>
<p>Spotted a mistake? Please <a href="/contact/">tell us</a> and we'll fix it.</p></article>""")
    P['/contact/'] = ('Contact', f'How to contact {NAME}.', f"""
<article><p class="crumb label">Contact</p><h1>Contact</h1>
<p class="lead">Found a wrong number, have a question you'd like answered, or want to work with us?</p>
<p>Email: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p>You can also leave a comment on any of our <a href="{YT}">YouTube videos</a>. We read them all, and the best questions become future articles.</p></article>""")
    P['/privacy/'] = ('Privacy policy', f'Privacy policy for {NAME}.', f"""
<article><p class="crumb label">Privacy policy</p><h1>Privacy policy</h1><p class="meta">Last updated: {nice_date(dt.date.today().isoformat())}</p>
<p>{NAME} ({SITE.replace('https://', '')}) is a free information website. This page explains what data is collected when you use it.</p>
<h2>What we collect</h2><p>We do not ask you to create an account, and we do not use our own cookies or tracking scripts.
Our hosting provider (Cloudflare) processes basic technical data, such as IP addresses, to deliver the site and protect it from abuse.
Fonts are loaded from Google Fonts. Quiz answers and your ♡ saved articles are stored only in your own browser and are never sent to us.</p>
<h2>Videos and links</h2><p>Videos are loaded from YouTube (in privacy-enhanced mode) only when you press play. Articles also link to the
sources of our numbers. Those sites have their own privacy policies.</p>
<h2>Advertising</h2><p>We may show advertising in future, for example through Google AdSense. If we do, third-party vendors, including Google,
may use cookies to serve ads based on your visits to this and other websites. You can opt out of personalised advertising in
<a href="https://adssettings.google.com">Google's Ads Settings</a>. We will update this page before any advertising is added.</p>
<h2>Purchases</h2><p>If you buy a fact pack, the payment is handled by the payment platform shown at checkout. We never see your card or bank details.</p>
<h2>Contact</h2><p>Questions about privacy: <a href="mailto:{EMAIL}">{EMAIL}</a>.</p></article>""")
    return P

def band(kicker, h1, p, extra=''):
    return f'<section class="pagehead"><div class="wrap wide"><span class="label">{kicker}</span><h1>{h1}</h1><p>{p}</p>{extra}</div></section>'

def sec(n, label, title, link=''):
    return f'<div class="sec reveal"><div class="row"><div><span class="label"><b>{n}</b> / {label}</span><h2>{title}</h2></div>{link}</div></div>'

PREP_TOPICS = [  # (anchor, title, categories of fact articles; 'tech' = all Tech in Numbers posts)
    ('economy', 'Economy & Digital India', ('digital', 'prices', 'manufacturing')),
    ('geography', 'Geography', ('geography',)),
    ('environment', 'Environment & Wildlife', ('nature', 'energy')),
    ('transport', 'Transport & Infrastructure', ('transport', 'cities')),
    ('scitech', 'Science & Technology', ('tech', 'space', 'science')),
    ('glance', 'India at a Glance', ('everyday', 'world', 'food', 'culture', 'sports', 'tourism', 'education', 'records')),
]

def prep_page(allp):
    """Free exam prep: 10 questions per topic, picked round-robin from the newest articles' quizzes."""
    chips, secs, total = [], [], 0
    for n, (aid, title, cats) in enumerate(PREP_TOPICS, 1):
        arts = [x for x in allp if x['cat'] in cats and x['quiz']]
        if not arts: continue
        pools = [list(x['quiz']) for x in arts]; picked = []
        while len(picked) < 10 and any(pools):
            for pool, x in zip(pools, arts):
                if pool and len(picked) < 10:
                    q = dict(pool.pop(0)); q['why'] = (q.get('why', '') + f' (From: {x["q"]})').strip(); picked.append(q)
        total += len(picked)
        chips.append(f'<a href="#{aid}">{E(title)}</a>')
        based = ' · '.join(f'<a href="{x["url"]}">{E(x["q"])}</a>' for x in arts[:5])
        secs.append(f'{sec(f"{n:02d}", "Practice set", title)}' + quiz_block(picked, f'{title} · {len(picked)} questions', 'Practice set', aid)
                    + f'<p class="meta" style="margin-top:-24px">Based on: {based}</p>')
    body = (f'<section class="pagehead"><span class="label">Free prep · {total} questions</span><h1>Free exam practice, topic by topic</h1>'
            f'<p>10 exam-style questions per topic for UPSC, SSC, banking, railway and state exams. Every answer is explained and comes '
            f'from an article with official sources. New questions are added as new articles are published.</p>'
            f'<div class="chips">{"".join(chips)}</div></section>' + ''.join(secs)
            + '<div class="box reveal"><span class="kicker">Coming soon</span><h2>The full monthly fact pack</h2><p>A printable PDF of the '
              'month\'s most exam-worthy India numbers, with sources and a longer practice test. Want it when it\'s ready? Email '
              f'<a href="mailto:{EMAIL}?subject=Exam%20pack">{EMAIL}</a> with the subject "Exam pack".</p></div>')
    return page('/exam-pack/', 'Free exam prep', 'Free exam practice questions on India: economy, geography, environment, transport, '
                'science and tech. 10 questions per topic, every answer sourced and explained.', body)

def saved_page():
    body = ('<section class="pagehead"><span class="label">♡ Saved</span><h1>Your saved articles</h1><p>Tap ♡ Save on any article to keep it here. '
            'Saved articles stay on this device and browser; no account needed.</p></section>'
            '<div class="grid2" id="saved-list"></div><p id="saved-empty" class="meta" style="display:none">Nothing saved yet. '
            '<a href="/facts/">Browse the facts →</a></p>')
    return page('/saved/', 'Saved articles', 'Your saved India in Numbers articles.', body, extra_head='<meta name="robots" content="noindex">')

def build(include_all=False):
    eps = load_facts(include_all); tech = load_tech()
    eps, redirects = apply_merges(eps)
    allp = sorted(eps + tech, key=lambda x: x['date'], reverse=True)
    from collections import Counter
    HUBS.clear(); HUBS.update(c for c, n in Counter(e['cat'] for e in eps if e['cat']).items() if n >= 2)
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    def write(path, text):
        f = os.path.join(OUT, path.strip('/'), 'index.html') if path.endswith('/') else os.path.join(OUT, path.lstrip('/'))
        os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w', encoding='utf-8').write(text)
    open(os.path.join(OUT, 'style.css'), 'w').write(CSS.strip())
    open(os.path.join(OUT, 'site.js'), 'w').write(JS.strip())
    open(os.path.join(OUT, '_headers'), 'w').write('/*.html\n  Cache-Control: public, max-age=0, must-revalidate\n/\n  Cache-Control: public, max-age=0, must-revalidate\n')
    open(os.path.join(OUT, 'favicon.svg'), 'w').write(LOGO.replace('aria-hidden="true"', 'xmlns="http://www.w3.org/2000/svg"'))
    if os.path.isdir(os.path.join(ROOT, 'site', 'photos')):
        shutil.copytree(os.path.join(ROOT, 'site', 'photos'), os.path.join(OUT, 'photos'), ignore=shutil.ignore_patterns('*.json'))
    for e in eps: write(e['url'], article_page(e, eps))
    for c in sorted(HUBS):
        items = [e for e in eps if e['cat'] == c]; lab = CAT_LABEL.get(c, c.title())
        write(hub_url(c), page(hub_url(c), f'{lab} facts about India', f'{len(items)} sourced articles about {lab.lower()} in India: '
                               + '; '.join(x['q'] for x in items[:3])[:110], f'<div class="grid2" style="margin-top:28px">{"".join(tile(x) for x in items)}</div>',
                               extra_head=item_list(items, f'{lab} facts about India'),
                               band=band(f'Facts · {lab}', f'{lab} in numbers', f'{len(items)} questions about {lab.lower()} in India, answered with sourced numbers.'), wide=True))
    topics_nav = ''.join(f'<a class="btn ghost" href="{hub_url(c)}">{E(CAT_LABEL.get(c, c.title()))}</a>' for c in sorted(HUBS))
    for t in tech: write(t['url'], article_page(t, tech))
    SPLASH_NUMS[:] = [x['hero']['big'] for x in allp if x.get('hero')]
    nums = ''.join(f'<a href="{x["url"]}"><b>{E(x["hero"]["big"])}</b><span>{E(x["q"])}</span></a>' for x in allp if x.get('hero'))
    marquee = f'<div class="marquee" aria-label="Latest numbers"><div class="track">{nums}{nums}</div></div>' if nums else ''
    hero = (f'<section class="hero"><div><span class="label">India in Numbers / {dt.date.today().year}</span>'
            f'<h1>India, explained in numbers.</h1><p class="sub">{E(TAGLINE)} Every figure links to its source.</p>'
            f'<p class="roles">Facts <span>•</span> Tech <span>•</span> Quizzes <span>•</span> Exam prep</p>'
            f'<div class="cta"><a class="btn" href="/facts/">Explore the facts ↗</a><a class="btn ghost" href="/tech/">Tech in Numbers</a></div>'
            f'<p class="roles" style="margin-top:26px">A vision by <a href="/about/">{AUTHOR}</a></p></div>'
            f'<div class="orbit" aria-hidden="true"><div class="ring"></div><div class="ring r2"></div><div class="ph">AG</div>'
            f'{photo("universe.webp", "")}<span class="tag t1">{len(allp)} STORIES</span><span class="tag t2">EVERY NUMBER SOURCED</span>'
            f'<span class="tag t3">NEW EVERY DAY</span></div></section>')
    creator = (f'{sec("04", "The creator", "Made by " + AUTHOR)}<div class="box reveal"><div class="creator">{photo("me.webp", AUTHOR)}<div>'
               f'<p style="margin:0">Software engineer, AI builder, author and explorer. {NAME} is {AUTHOR.split()[0]}\'s way of making India\'s data '
               f'easy, visual and fun, one question at a time.</p><div class="cta"><a class="btn ghost" href="/about/">About India in Numbers</a>'
               f'<a class="btn ghost" href="{PORTFOLIO}" rel="noopener">Portfolio ↗</a></div></div></div></div>')
    home = (hero + marquee
            + sec('01', 'Latest facts', 'Questions about India, answered', '<a href="/facts/">All facts →</a>')
            + f'<div class="grid2 home-list">{"".join(tile(e) for e in eps[:9])}</div>'
            + (sec('02', 'Tech in Numbers', 'Tech, told through Indian data', '<a href="/tech/">All tech →</a>')
               + f'<div class="grid2 home-list">{"".join(tile(t) for t in tech[:6])}</div>' if tech else '')
            + sec('03', 'For aspirants', 'Exam prep, the smart way') + EXAM_BOX + f'<div class="creator-wrap">{creator}</div>')
    site_ld = ld_script({'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebSite', 'name': NAME, 'url': SITE + '/', 'description': TAGLINE, 'inLanguage': 'en-IN'},
        {'@type': 'Organization', 'name': NAME, 'url': SITE + '/', 'sameAs': [YT], 'founder': {'@type': 'Person', 'name': AUTHOR}}]})
    write('/', page('/', NAME, TAGLINE + ' New facts every day: transport, money, nature, space, tech and more.', home,
                    extra_head=site_ld, wide=True, splash=True))
    write('/facts/', page('/facts/', 'All facts', f'Every {NAME} article: sourced answers to questions about India.',
                          (f'<div class="cta" style="margin-top:22px;flex-wrap:wrap">{topics_nav}</div>' if topics_nav else '')
                          + f'<div class="grid2" style="margin-top:28px">{"".join(tile(e) for e in eps)}</div>',
                          extra_head=item_list(eps, 'All facts about India'),
                          band=band('Facts', 'All facts', f'{len(eps)} questions about India, answered with sourced numbers.'), wide=True))
    write('/tech/', page('/tech/', 'Tech in Numbers', 'Research articles on the hottest tech topics, told through Indian data: phones, AI, 5G, startups, chips and more.',
                         f'<div class="grid2" style="margin-top:28px">{"".join(tile(t) for t in tech)}</div>',
                         extra_head=item_list(tech, 'Tech in Numbers'),
                         band=band('Tech in Numbers', 'Tech, explained with Indian data', 'Research articles on the biggest tech stories, with every number sourced.'), wide=True))
    for path, (t, desc, body) in static_pages().items(): write(path, page(path, t, desc, body))
    write('/exam-pack/', prep_page(allp)); write('/saved/', saved_page())
    write('/404.html', page('/404.html', 'Page not found', 'Page not found.', '<p style="margin:30px 0"><a href="/">Go to the latest facts →</a></p>',
                            extra_head='<meta name="robots" content="noindex">', canonical=False,
                            band=band('404', 'That page isn\'t here', 'It may have moved.')))
    if redirects:   # Cloudflare Pages: permanent redirects for merged articles
        open(os.path.join(OUT, '_redirects'), 'w').write(''.join(f'{a} {b} 301\n{a.rstrip("/")} {b} 301\n' for a, b in redirects))
    today = dt.date.today().isoformat()
    urls = [('/', allp[0]['date'] if allp else today), ('/facts/', eps[0]['date'] if eps else today), ('/tech/', tech[0]['date'] if tech else today)] + \
           [(x['url'], x['date']) for x in allp] + [(hub_url(c), max(e['date'] for e in eps if e['cat'] == c)) for c in sorted(HUBS)] + \
           [(p, today) for p in list(static_pages()) + ['/exam-pack/', '/faceify/']]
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
