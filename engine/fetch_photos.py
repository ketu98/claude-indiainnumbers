#!/usr/bin/env python3
"""Find and download freely licensed topic photos from Wikimedia Commons for the website articles.

Runs in GitHub Actions (.github/workflows/photos.yml), which has internet access, and commits the results.
For every article that lists search queries under "photos" (in extras.json next to an episode's article.md, or in a
tech or facts post.json) and has fewer than 3 photos (site/photos/<slug>/credits.json), it searches Commons, keeps only files under
CC0 / public domain / CC BY / CC BY-SA, downloads a 1280px JPEG per new query and writes the credits.
Titles in site/photos/blocklist.json (photos a human rejected) are never used.

    python3 engine/fetch_photos.py            # all articles missing photos
    python3 engine/fetch_photos.py --force    # redo all
"""
import glob, html, json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'site', 'photos')
API = 'https://commons.wikimedia.org/w/api.php'
UA = 'IndiaInNumbersBot/1.0 (https://indiainnumbers.org; hello@indiainnumbers.org)'
FREE = re.compile(r'^(cc0|public domain|pd|cc by(-sa)? \d(\.\d)?( [a-z]+)?)$', re.I)
BAD_WORDS = re.compile(r'logo|map|diagram|chart|flag|icon|svg|coat of arms|signature|graph|screenshot|poster', re.I)

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=40) as r: return r.read()

def strip(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', h or ''))).strip()

def search(q, used):
    params = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': 6, 'gsrlimit': 25,
              'gsrsearch': f'{q} filetype:bitmap', 'prop': 'imageinfo', 'iiprop': 'url|extmetadata|size|mime', 'iiurlwidth': 1280}
    data = json.loads(get(API + '?' + urllib.parse.urlencode(params)))
    pages = sorted((data.get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 99))
    for p in pages:
        title = p['title']
        if title in used or BAD_WORDS.search(title): continue
        ii = (p.get('imageinfo') or [{}])[0]; md = ii.get('extmetadata') or {}
        lic = strip((md.get('LicenseShortName') or {}).get('value'))
        if not FREE.match(lic): continue
        if ii.get('mime') not in ('image/jpeg', 'image/png', 'image/webp'): continue
        w, h = ii.get('width', 0), ii.get('height', 0)
        if w < 900 or h < 500 or w < h * 1.15: continue          # big enough, landscape
        artist = strip((md.get('Artist') or {}).get('value'))[:80] or 'Unknown author'
        return dict(title=title, thumb=ii.get('thumburl') or ii['url'], page=ii.get('descriptionurl'), license=lic,
                    license_url=strip((md.get('LicenseUrl') or {}).get('value')), artist=artist,
                    desc=strip((md.get('ImageDescription') or {}).get('value'))[:160])
    return None

def articles():
    for p in glob.glob(os.path.join(ROOT, 'episodes', 'ep*', 'episode.json')):
        folder = os.path.dirname(p)
        ex = os.path.join(folder, 'extras.json')
        if os.path.exists(os.path.join(folder, 'article.md')) and os.path.exists(ex):
            q = json.load(open(ex)).get('photos')
            if q: yield json.load(open(p))['slug'], q
    for p in glob.glob(os.path.join(ROOT, 'tech', '*', 'post.json')) + glob.glob(os.path.join(ROOT, 'facts', '*', 'post.json')):
        d = json.load(open(p))
        if d.get('photos'): yield d['slug'], d['photos']

def main():
    force = '--force' in sys.argv; changed = 0
    block = set(json.load(open(os.path.join(OUT, 'blocklist.json')))) if os.path.exists(os.path.join(OUT, 'blocklist.json')) else set()
    for slug, queries in articles():
        dest = os.path.join(OUT, slug); cj = os.path.join(dest, 'credits.json')
        credits = [] if force or not os.path.exists(cj) else json.load(open(cj))
        have = {c['query'] for c in credits}
        missing = [q for q in queries[:4] if q not in have]
        if not missing or len(credits) >= 3: continue
        os.makedirs(dest, exist_ok=True); used = {c['title'] for c in credits} | block
        for q in missing:
            if len(credits) >= 3: break
            try:
                hit = search(q, used)
                if not hit: print(f'{slug}: no free photo for "{q}"'); continue
                n = 1
                while os.path.exists(os.path.join(dest, f'{n}.jpg')): n += 1
                fn = f'{n}.jpg'; open(os.path.join(dest, fn), 'wb').write(get(hit['thumb']))
                used.add(hit['title']); credits.append(dict(hit, file=fn, query=q))
                print(f'{slug}: "{q}" -> {hit["title"]} ({hit["license"]}, {hit["artist"]})')
                time.sleep(1)
            except Exception as ex:
                print(f'{slug}: error for "{q}": {ex}')
        json.dump(credits, open(cj, 'w'), indent=1, ensure_ascii=False); changed += 1
    print('articles updated:', changed)

if __name__ == '__main__':
    main()
