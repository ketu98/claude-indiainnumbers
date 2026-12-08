"""Map scenes for India in Numbers Shorts (the `map` visual and `hook.map`).

Why: the breakout facts Shorts channels in this niche (Dec 2026) are map-first: the subject is on screen from frame 0, India is
highlighted, shapes are dropped in at TRUE size ("how many countries fit inside India"), routes are drawn, places light up.
This module draws those scenes on a slowly moving globe (orthographic projection), full screen behind the hosts.

A map visual (see SCHEMA.md):
  {"type": "map", "view": "india", "highlight": [...], "fit": {...}, "overlay": {...}, "route": {...}, "pins": [...], "card": {...}}
Places are given as a country code ("IND", "DEU"), a state ("state:Rajasthan"), or [lon, lat].
Data: engine/geo/world.json (Natural Earth, India point of view) and engine/geo/india_states.json (DataMeet, CC BY 4.0).
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
R = 6371.0088
M = None            # the make_episode module (helpers: put_text, F, fit_font, eo, back, prog, wt, W, H)
WORLD = STATES = None
OCEAN_TOP, OCEAN_BOT = (8, 24, 52), (18, 12, 44)
LAND, LAND_EDGE = (46, 58, 92), (78, 92, 135)
INDIA = (255, 153, 51)                    # saffron
PALETTE = [(80, 220, 255), (255, 105, 200), (140, 240, 140), (255, 214, 120), (190, 160, 255), (255, 120, 90),
           (90, 200, 170), (255, 186, 70), (120, 160, 255), (240, 240, 240)]
SS = 2                                    # supersampling for smooth coastlines
MAP_CY = 650                              # screen y of the camera centre (above the speech bubble)
VIEWS = {  # name -> (lon, lat, km across the 1000 px wide frame)
    'india': (82.8, 21.5, 4400), 'north-india': (78.5, 28.5, 1900), 'south-india': (78.0, 12.5, 1700), 'northeast': (93.0, 26.0, 1300),
    'south-asia': (80.0, 22.0, 6500), 'asia': (88.0, 28.0, 13000), 'europe': (15.0, 52.0, 5200), 'africa': (20.0, 3.0, 9500),
    'india-europe': (45.0, 35.0, 10500), 'world': (60.0, 20.0, 14500), 'globe': (78.0, 20.0, 14500),
}

def init(mod):
    global M, WORLD, STATES
    M = mod
    if WORLD is None:
        WORLD = json.load(open(os.path.join(HERE, 'geo', 'world.json'), encoding='utf-8'))
        STATES = json.load(open(os.path.join(HERE, 'geo', 'india_states.json'), encoding='utf-8'))
        for d in list(WORLD.values()) + list(STATES.values()):
            d['np'] = [np.radians(np.array(r, float)) for r in d['p']]
            xs = [x for r in d['p'] for x, _ in r]; ys = [y for r in d['p'] for _, y in r]
            d['bb'] = (min(xs), min(ys), max(xs), max(ys))

# ---------------------------------------------------------------- places
def feature(ref):
    if isinstance(ref, str) and ref.startswith('state:'):
        k = ref[6:]
        for name in STATES:
            if name.lower() == k.lower(): return STATES[name]
        raise KeyError(f'unknown state {k!r}; known: {", ".join(sorted(STATES))}')
    if isinstance(ref, str):
        if ref.upper() in WORLD: return WORLD[ref.upper()]
        for d in WORLD.values():
            if d['name'].lower() == ref.lower(): return d
        raise KeyError(f'unknown country {ref!r} (use the 3-letter code, e.g. DEU)')
    return None

def name_of(ref):
    if isinstance(ref, str) and ref.startswith('state:'): return ref[6:]
    f = feature(ref); return f['name'] if f else ''

def lonlat(ref):
    if isinstance(ref, (list, tuple)): return float(ref[0]), float(ref[1])
    return tuple(feature(ref)['c'])

def area_km2(ref): return feature(ref)['area']

def main_center(ref):
    """[lon, lat] of the middle of a place's biggest piece (its label point can sit on an island, e.g. Norway)"""
    f = feature(ref)
    if 'mc' not in f:
        def ar(r): r = np.array(r); return abs(np.dot(r[:, 0], np.roll(r[:, 1], 1)) - np.dot(r[:, 1], np.roll(r[:, 0], 1)))
        big = np.array(max(f['p'], key=ar)); f['mc'] = [float((big[:, 0].min() + big[:, 0].max()) / 2), float((big[:, 1].min() + big[:, 1].max()) / 2)]
    return f['mc']

# ---------------------------------------------------------------- projection
class Cam:
    def __init__(self, lon, lat, km, cy=None):
        self.lon, self.lat, self.km = lon, lat, km; self.cy = MAP_CY if cy is None else cy
        self.s = 1000.0 / km                        # px per km
        self.l0, self.p0 = math.radians(lon), math.radians(lat)
        self.sp0, self.cp0 = math.sin(self.p0), math.cos(self.p0)

    def proj(self, lr, lpr):
        """radian arrays -> screen x, y, visible mask"""
        dl = lr - self.l0; cp = np.cos(lpr); sp = np.sin(lpr)
        x = R * cp * np.sin(dl); y = R * (self.cp0 * sp - self.sp0 * cp * np.cos(dl))
        vis = self.sp0 * sp + self.cp0 * cp * np.cos(dl) >= 0
        if not vis.all():   # push back-side points onto the horizon so shapes close neatly
            n = np.hypot(x, y) + 1e-9; x = np.where(vis, x, x / n * R); y = np.where(vis, y, y / n * R)
        return M.W / 2 + x * self.s, self.cy - y * self.s, vis

    def pt(self, ll):
        x, y, v = self.proj(np.radians([ll[0]]), np.radians([ll[1]])); return float(x[0]), float(y[0]), bool(v[0])

def view_cam(V):
    v = V.get('view', 'india')
    if isinstance(v, str) and v in VIEWS: lon, lat, km = VIEWS[v]
    elif isinstance(v, dict): lon, lat, km = v['lon'], v['lat'], v.get('km', 4000)
    else:
        refs = v if isinstance(v, list) and v and not isinstance(v[0], (int, float)) else [v]
        bbs = []
        for r in refs:
            f = feature(r)
            if f: bbs.append(f['bb'])
            else: x, y = lonlat(r); bbs.append((x, y, x, y))
        x0 = min(b[0] for b in bbs); y0 = min(b[1] for b in bbs); x1 = max(b[2] for b in bbs); y1 = max(b[3] for b in bbs)
        lon, lat = (x0 + x1) / 2, (y0 + y1) / 2
        span = max((x1 - x0) * 111 * math.cos(math.radians(lat)), (y1 - y0) * 111 / 0.62)   # usable map area is ~1000 x 620 px
        km = max(600, span * 1.2)
    return lon, lat, km * V.get('zoom', 1.0)

def lerp_cam(a, b, p):
    dl = ((b[0] - a[0] + 180) % 360) - 180
    return (a[0] + dl * p, a[1] + (b[1] - a[1]) * p, math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * p))

# ---------------------------------------------------------------- shapes at true size (km offsets around their own centre)
_TRUE = {}
def true_shape(ref, main_only=True):
    """polygons of `ref` in km (Lambert azimuthal equal-area around its centre), y up. main_only: drop far-away islands/overseas parts."""
    key = (json.dumps(ref), main_only)
    if key in _TRUE: return _TRUE[key]
    f = feature(ref); lon0, lat0 = f['c']; l0, p0 = math.radians(lon0), math.radians(lat0)
    rings = []
    for r in f['np']:
        l, p = r[:, 0], r[:, 1]
        k = np.sqrt(2 / (1 + math.sin(p0) * np.sin(p) + math.cos(p0) * np.cos(p) * np.cos(l - l0)))
        rings.append(np.stack([R * k * np.cos(p) * np.sin(l - l0), R * k * (math.cos(p0) * np.sin(p) - math.sin(p0) * np.cos(p) * np.cos(l - l0))], 1))
    if main_only and len(rings) > 1:
        def ar(q): return 0.5 * abs(np.dot(q[:, 0], np.roll(q[:, 1], 1)) - np.dot(q[:, 1], np.roll(q[:, 0], 1)))
        big = max(rings, key=ar); bc = big.mean(0); rmax = np.max(np.hypot(*(big - bc).T))
        rings = [q for q in rings if ar(q) > ar(big) * 0.02 and np.min(np.hypot(*(q - bc).T)) < rmax * 1.6]
    allp = np.concatenate(rings); c = (allp.min(0) + allp.max(0)) / 2; rings = [q - c for q in rings]
    _TRUE[key] = rings; _SHIFT[key] = c      # c: km offset of the shape's bbox centre from its label point
    return rings

_SHIFT = {}
def shift(ref, main_only=True):
    true_shape(ref, main_only); return _SHIFT[(json.dumps(ref), main_only)]

def _plan_fit(V):
    """place the `fit` items inside the target (in the target's km frame): greedy, biggest first, least overlap."""
    from shapely.geometry import Polygon, MultiPolygon
    from shapely import affinity
    fit = V['fit']
    tgt = MultiPolygon([Polygon(q) for q in true_shape(fit['into'])]).buffer(0)
    placed, out = [], []
    items = fit['items']
    order = sorted(range(len(items)), key=lambda i: -area_km2(items[i]))
    x0, y0, x1, y1 = tgt.bounds
    cands = [(x, y) for x in np.linspace(x0, x1, 36) for y in np.linspace(y0, y1, 36) if tgt.contains(Polygon([(x, y), (x + 1, y), (x, y + 1)]))]
    res = [None] * len(items)
    for i in order:
        shp = MultiPolygon([Polygon(q) for q in true_shape(items[i])]).buffer(0)
        best = None
        for (cx, cy) in cands:
            s = affinity.translate(shp, cx, cy)
            inside = s.intersection(tgt).area / max(s.area, 1)
            ov = sum(s.intersection(p).area for p in placed) / max(s.area, 1)
            sc = inside - 1.2 * ov
            if best is None or sc > best[0]: best = (sc, cx, cy, s)
        placed.append(best[3]); res[i] = (best[1], best[2])
    return res

# ---------------------------------------------------------------- drawing
_BG = None
def ocean():
    global _BG
    if _BG is None:
        y = np.linspace(0, 1, M.H)[:, None, None]
        arr = np.array(OCEAN_TOP) * (1 - y) + np.array(OCEAN_BOT) * y
        arr = arr * np.ones((1, M.W, 1))
        yy, xx = np.mgrid[0:M.H, 0:M.W]
        g = np.exp(-(((xx - 540) / 650) ** 2 + ((yy - MAP_CY) / 650) ** 2)) * 30
        arr = arr + g[..., None] * np.array([0.3, 0.6, 1.0])
        _BG = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return _BG

def _poly_pts(cam, rad):
    x, y, v = cam.proj(rad[:, 0], rad[:, 1])
    if not v.any(): return None
    return list(zip((x * SS).tolist(), (y * SS).tolist()))

def _in_view(cam, bb):
    # cheap reject: centre of bbox too far round the globe or far off-screen
    lon, lat = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    x, y, v = cam.pt((lon, lat)); half = max(bb[2] - bb[0], bb[3] - bb[1]) * 111 * cam.s + 50
    if not v and cam.km < 15000: return False
    return -half < x < M.W + half and -half < y < M.H + half

_BASE = {}
def base_map(cam, states=False):
    key = (round(cam.lon, 2), round(cam.lat, 2), round(math.log(cam.km), 3), round(cam.cy), states)
    if key in _BASE: return _BASE[key]
    if len(_BASE) > 6: _BASE.clear()
    img = Image.new('RGBA', (M.W * SS, M.H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
    if cam.km > 9000:   # globe disc
        r = R * cam.s * SS; cx, cy = M.W / 2 * SS, cam.cy * SS
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(20, 52, 96, 255), outline=(110, 170, 255, 90), width=3 * SS)
    for code, f in WORLD.items():
        if not _in_view(cam, f['bb']): continue
        col = INDIA if code == 'IND' else LAND
        for rad in f['np']:
            pts = _poly_pts(cam, rad)
            if pts and len(pts) > 2: d.polygon(pts, fill=col + (255,), outline=LAND_EDGE + (255,) if code != 'IND' else (255, 200, 130, 255), width=max(1, SS))
    if states and cam.km < 9000:
        for f in STATES.values():
            for rad in f['np']:
                pts = _poly_pts(cam, rad)
                if pts and len(pts) > 2: d.line(pts + [pts[0]], fill=(120, 60, 0, 120), width=max(1, SS))
    out = img.resize((M.W, M.H), Image.LANCZOS)
    _BASE[key] = out
    return out

def fill_feature(img, cam, ref, col, a, outline=True, near_km=None):
    """near_km: only parts within this distance of the place's label point (drops overseas regions, Svalbard…)"""
    if a <= 0: return
    lay = Image.new('RGBA', (M.W * SS, M.H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    f = feature(ref); cl, cp = map(math.radians, main_center(ref) if near_km else f['c'])
    for rad in f['np']:
        if near_km:
            ml, mp = rad[:, 0].mean(), rad[:, 1].mean()
            dd = math.acos(max(-1, min(1, math.sin(cp) * math.sin(mp) + math.cos(cp) * math.cos(mp) * math.cos(ml - cl)))) * R
            if dd > near_km: continue
        pts = _poly_pts(cam, rad)
        if pts and len(pts) > 2: d.polygon(pts, fill=tuple(col) + (int(235 * a),), outline=(255, 255, 255, int(255 * a)) if outline else None, width=2 * SS)
    img.alpha_composite(lay.resize((M.W, M.H), Image.LANCZOS))

def draw_true(img, rings, cx, cy, s, col, a, scale=1.0):
    """draw km-rings at screen point (cx, cy) with px/km s"""
    if a <= 0: return
    pad = 6; pts_all = [np.column_stack([cx + q[:, 0] * s * scale, cy - q[:, 1] * s * scale]) for q in rings]
    allp = np.concatenate(pts_all); x0, y0 = allp.min(0) - pad; x1, y1 = allp.max(0) + pad
    w, h = int(x1 - x0) + 1, int(y1 - y0) + 1
    if w < 2 or h < 2 or w > 4 * M.W or h > 4 * M.H: return
    lay = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for P in pts_all:
        q = [((x - x0) * SS, (y - y0) * SS) for x, y in P]
        if len(q) > 2: d.polygon(q, fill=tuple(col) + (int(230 * a),), outline=(255, 255, 255, int(255 * a)), width=2 * SS)
    lay = lay.resize((w, h), Image.LANCZOS)
    sh = lay.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.5))
    img.paste((0, 0, 0), (int(x0) + 5, int(y0) + 8), sh); img.alpha_composite(lay, (int(x0), int(y0)))

def pill(img, xy, s, col, a, size=34, sc=1.0, dark_text=True):
    if a <= 0 or not s: return
    f = M.F('Inter-Bold.otf', size); w = (f.getlength(s) + 40) * sc; h = size * 1.7 * sc; x, y = xy
    x = min(max(x, w / 2 + 16), M.W - w / 2 - 16)
    d = ImageDraw.Draw(img, 'RGBA')
    d.rounded_rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), int(h / 2), fill=tuple(col) + (int(240 * a),))
    M.put_text(img, (x, y), s, f, (18, 14, 30) if dark_text else (255, 255, 255), a, 'mm', sc)

def shadow_text(img, xy, s, font, col, a, sc=1.0):
    M.put_text(img, (xy[0] + 3, xy[1] + 4), s, font, (0, 0, 0), a * 0.6, 'mm', sc)
    M.put_text(img, xy, s, font, col, a, 'mm', sc)

def gc_points(a, b, n=90):
    (l1, p1), (l2, p2) = [(math.radians(x), math.radians(y)) for x, y in (a, b)]
    v1 = np.array([math.cos(p1) * math.cos(l1), math.cos(p1) * math.sin(l1), math.sin(p1)])
    v2 = np.array([math.cos(p2) * math.cos(l2), math.cos(p2) * math.sin(l2), math.sin(p2)])
    om = math.acos(max(-1, min(1, float(v1 @ v2))))
    if om < 1e-6: return np.array([a, b]), 0.0
    t = np.linspace(0, 1, n)[:, None]; v = (np.sin((1 - t) * om) * v1 + np.sin(t * om) * v2) / math.sin(om)
    return np.column_stack([np.degrees(np.arctan2(v[:, 1], v[:, 0])), np.degrees(np.arcsin(v[:, 2]))]), om * R

# ---------------------------------------------------------------- scene
HOOK_CY = 900      # the hook's map sits lower so the question at the top doesn't cover it
def render(Lv, u, a, L=None, prev_view=None, cam=None, hook=False):
    """full-frame map for visual Lv at local time u. L: the line (for word timing). Returns an RGBA image W x H."""
    V = Lv
    if cam is None:
        tgt = view_cam(V); p = M.eio(M.prog(u, 0, 0.9))
        c = lerp_cam(prev_view[:3], tgt, p) if prev_view is not None else tgt
        cy0 = prev_view[3] if prev_view is not None and len(prev_view) > 3 else MAP_CY
        cy = V.get('cy', HOOK_CY if hook else (cy0 + (MAP_CY - cy0) * p if prev_view is not None else MAP_CY))
        drift = 1 - 0.035 * min(1.0, max(0.0, u - (0.9 if prev_view else 0)) / 6); cam = Cam(c[0], c[1], c[2] * drift, cy)
    img = ocean().convert('RGBA')
    img.alpha_composite(base_map(cam, V.get('states', False)))
    def at(key, default):
        return M.wt(L, key, default) if L is not None else (default if key is None or isinstance(key, str) else float(key))

    # highlights: places light up one by one (optional value label)
    for k, h in enumerate(V.get('highlight', [])):
        t0 = at(h.get('at'), 0.3 + 0.35 * k); p = M.prog(u, t0, t0 + 0.35)
        if p <= 0: continue
        col = tuple(h.get('color', PALETTE[k % len(PALETTE)]))
        pulse = 1 + 0.25 * math.sin(min(1, (u - t0) / 0.5) * math.pi) if u - t0 < 0.5 else 1
        fill_feature(img, cam, h['id'], col, a * M.eo(p) * min(1, pulse))
        if h.get('label'):
            x, y, v = cam.pt(h.get('label_at', lonlat(h['id'])))
            if v: pill(img, (x, y - 10), h['label'], col, a * M.eo(p), h.get('size', 30), M.back(p) if p < 1 else 1)

    # route: a line drawn from A to B with a moving dot and a km counter
    r = V.get('route')
    if r:
        pts, dist = gc_points(lonlat(r['from']), lonlat(r['to']))
        t0 = at(r.get('at'), 0.4); t1 = t0 + r.get('dur', 2.2); p = M.eio(M.prog(u, t0, t1))
        x, y, vis = cam.proj(np.radians(pts[:, 0]), np.radians(pts[:, 1]))
        n = max(2, int(len(pts) * p)); d = ImageDraw.Draw(img, 'RGBA')
        if p > 0:
            seg = list(zip(x[:n].tolist(), y[:n].tolist()))
            for i in range(0, len(seg) - 1, 2): d.line(seg[i:i + 2], fill=(255, 255, 255, int(240 * a)), width=7)
            hx, hy = seg[-1]; d.ellipse((hx - 14, hy - 14, hx + 14, hy + 14), fill=tuple(r.get('color', (255, 214, 120))) + (int(255 * a),), outline=(255, 255, 255, int(255 * a)), width=4)
            for end in (0,) + ((len(pts) - 1,) if p >= 1 else ()):
                d.ellipse((x[end] - 10, y[end] - 10, x[end] + 10, y[end] + 10), fill=(255, 255, 255, int(255 * a)))
            km = r.get('km', dist)
            lab = r.get('label') if p >= 1 and r.get('label') else f"{int(km * p):,} km"
            pill(img, (hx, hy - 52), lab, r.get('color', (255, 214, 120)), a, 34)
        for key, end in (('from_label', 0), ('to_label', -1)):
            if r.get(key) and (end == 0 or p >= 1): pill(img, (x[end], y[end] + 44), r[key], (255, 255, 255), a, 26)

    # fit: true-size shapes dropped inside a target one by one, with a running count
    fit = V.get('fit')
    if fit:
        if '_plan' not in fit: fit['_plan'] = _plan_fit(V)
        tx, ty, _ = cam.pt(lonlat(fit['into'])); off = -shift(fit['into'])      # plan coords are around the target's bbox centre
        t0 = at(fit.get('at'), 0.5); gap = fit.get('gap', min(0.45, 3.2 / max(1, len(fit['items'])))); shown = 0
        k0 = fit.get('from', 0)      # items before `from` are already in place (shown in the hook or an earlier line)
        for i, code in enumerate(fit['items']):
            ti = t0 + gap * (i - k0); p = 1.0 if i < k0 else M.prog(u, ti, ti + 0.4)
            if p <= 0: continue
            shown += 1; px, py = fit['_plan'][i]; col = PALETTE[i % len(PALETTE)]
            drop = (1 - M.eo(p)) * 160
            sx = tx + (px - off[0]) * cam.s; sy = ty - (py - off[1]) * cam.s - drop
            draw_true(img, true_shape(code), sx, sy, cam.s, col, a * min(1, p * 2), 0.9 + 0.1 * M.back(p))
            if fit.get('names', True) and math.sqrt(area_km2(code)) * cam.s > 70:
                M.put_text(img, (sx, sy), fit.get('labels', {}).get(code, name_of(code)), M.fit_font('Inter-Bold.otf', 24, name_of(code), 220), (18, 14, 30), a * M.eo(p))
        if shown and not V.get('card') and fit.get('count', True):
            word = fit.get('counter', 'countries')
            if shown == 1: word = fit.get('counter_one', word[:-3] + 'y' if word.endswith('ies') else word.rstrip('s'))
            s = f"{shown} {word}"
            M.put_text(img, (M.W / 2 + 3, 304), s, M.fit_font('InterDisplay-Black.otf', 96, s, 980), (0, 0, 0), a * 0.5)
            M.put_text(img, (M.W / 2, 300), s, M.fit_font('InterDisplay-Black.otf', 96, s, 980), (255, 214, 120), a, 'mm', 1 + 0.08 * (1 - M.prog(u, t0 + gap * (shown - 1 - k0), t0 + gap * (shown - 1 - k0) + 0.25)))

    # tally: places light up one by one while a running total races a target ("how many countries to beat India?")
    ta = V.get('tally')
    if ta:
        t0 = at(ta.get('at'), 0.5); gap = ta.get('gap', 0.5); k0 = ta.get('from', 0); total = 0.0; shown = 0; passed_at = None
        target = float(ta['target']); full = sum(float(ta['areas'][c]) for c in ta['items'])
        run = 0.0
        upto = ta.get('to', len(ta['items']))      # items from `to` on are kept for a later line
        for i, code in enumerate(ta['items']):
            ti = t0 + gap * (i - k0); p = 1.0 if i < k0 else M.prog(u, ti, ti + 0.35)
            run += float(ta['areas'][code])
            if passed_at is None and run >= target: passed_at = i
            if p <= 0 or i >= upto: continue
            shown += 1; total += float(ta['areas'][code]) * M.eo(p)
            col = (120, 230, 140) if (passed_at is not None and i >= passed_at) else PALETTE[i % len(PALETTE)]
            fill_feature(img, cam, code, col, a * M.eo(p), near_km=ta.get('near_km', 1500))
            if ta.get('names', True):
                x, y, v = cam.pt(main_center(code) if not isinstance(code, list) else code)
                if v: pill(img, (x, y), ta.get('labels', {}).get(code, name_of(code)), (255, 255, 255), a * M.eo(p), 22, M.back(p) if p < 1 else 1)
        if ta.get('bars', True):   # two labelled bars in a compact box under the header
            d = ImageDraw.Draw(img, 'RGBA'); x0, x1 = 80, M.W - 80; scale = (x1 - x0) / (max(target, full) * 1.03)
            y = ta.get('y', 250); h = 44; f = M.F('Inter-Bold.otf', 29)
            d.rounded_rectangle((x0 - 16, y - 16, x1 + 16, y + 2 * h + 28), 26, fill=(10, 12, 34, int(215 * a)))
            def bar(yy, w, col, text):
                d.rounded_rectangle((x0, yy, x0 + max(h, w), yy + h), h // 2, fill=col + (int(255 * a),))
                tw = f.getlength(text)
                if tw + 40 < w: M.put_text(img, (x0 + 22, yy + h / 2), text, f, (18, 14, 30), a, 'lm')
                else: M.put_text(img, (x0 + max(h, w) + 16, yy + h / 2), text, f, col, a, 'lm')
            bar(y, target * scale, INDIA, f"{ta.get('target_label', 'India')} {target / 1e5:.1f} lakh km²")
            col = (120, 230, 140) if total >= target else (120, 180, 255)
            bar(y + h + 12, total * scale, col, f"{ta.get('label', 'Them')} ({shown}) {total / 1e5:.1f} lakh km²")

    # overlay: a shape slides from its real place onto another at true size ("Rajasthan on top of Germany")
    ov = V.get('overlay')
    if ov:
        t0 = at(ov.get('at'), 0.6); p = M.eio(M.prog(u, t0, t0 + 1.3))
        sx0, sy0, _ = cam.pt(lonlat(ov['shape'])); sx1, sy1, _ = cam.pt(lonlat(ov['onto']))
        if ov.get('highlight_onto', True) and not isinstance(ov['onto'], (list, tuple)):
            fill_feature(img, cam, ov['onto'], ov.get('onto_color', (120, 160, 255)), a * 0.85)
        draw_true(img, true_shape(ov['shape'], False), sx0 + (sx1 - sx0) * p, sy0 + (sy1 - sy0) * p, cam.s, ov.get('color', INDIA), a * 0.92)
        if p >= 1 and ov.get('label'): pill(img, (sx1, sy1 + 0), ov['label'], (255, 255, 255), a * M.eo(M.prog(u, t0 + 1.3, t0 + 1.6)), 32)

    # pins with labels
    for k, pn in enumerate(V.get('pins', [])):
        t0 = at(pn.get('at'), 0.4 + 0.3 * k); p = M.prog(u, t0, t0 + 0.3)
        if p <= 0: continue
        x, y, v = cam.pt(lonlat(pn['ll'] if 'll' in pn else pn['id']))
        if not v: continue
        d = ImageDraw.Draw(img, 'RGBA'); col = tuple(pn.get('color', (255, 70, 90))); sc = M.back(p)
        d.ellipse((x - 13 * sc, y - 13 * sc, x + 13 * sc, y + 13 * sc), fill=col + (int(255 * a),), outline=(255, 255, 255, int(255 * a)), width=4)
        if pn.get('text'): pill(img, (x + pn.get('dx', 0), y + pn.get('dy', -46)), pn['text'], (255, 255, 255), a * M.eo(p), pn.get('size', 28), sc)   # dx/dy: label offset (default above the pin)

    # card: a big number / headline on top of the map
    cd = V.get('card')
    if cd:
        t0 = at(cd.get('at'), 0.2); p = M.prog(u, t0, t0 + 0.35)
        if p > 0:
            y = cd.get('y', 345)
            top = y - (115 if cd.get('kicker') else 80); bot = y + (130 if cd.get('sub') else 75)
            ImageDraw.Draw(img, 'RGBA').rounded_rectangle((70, top, M.W - 70, bot), 36, fill=(10, 12, 34, int(200 * a * M.eo(p))))
            if cd.get('kicker'): shadow_text(img, (540, y - 80), cd['kicker'], M.fit_font('Inter-Bold.otf', 38, cd['kicker'], 960), (230, 232, 250), a * M.eo(p))
            if cd.get('big'): shadow_text(img, (540, y), cd['big'], M.fit_font('InterDisplay-Black.otf', 120, cd['big'], 980), tuple(cd.get('color', (255, 214, 120))), a * M.eo(p), M.back(p) if p < 1 else 1)
            if cd.get('sub'):
                t1 = at(cd.get('sub_at'), t0 + 0.6); q = M.prog(u, t1, t1 + 0.35)
                if q > 0: shadow_text(img, (540, y + 86), cd['sub'], M.fit_font('Inter-Bold.otf', 44, cd['sub'], 960), (255, 255, 255), a * M.eo(q))

    # legibility: darken top (header) and bottom (hosts + bubble)
    img.alpha_composite(_shade())
    if V.get('credit', True):
        M.put_text(img, (M.W - 20, 1180), 'Map: Natural Earth · DataMeet', M.F('Inter-Regular.otf', 18), (170, 176, 210), 0.7, 'rm')
    return img

_SH = None
def _shade():
    global _SH
    if _SH is None:
        y = np.linspace(0, 1, M.H)
        a = np.clip((0.24 - y) / 0.24, 0, 1) ** 1.5 * 170 + np.clip((y - 0.6) / 0.25, 0, 1) ** 1.2 * 235
        arr = np.zeros((M.H, M.W, 4), np.uint8); arr[..., 0] = 10; arr[..., 1] = 10; arr[..., 2] = 30
        arr[..., 3] = np.clip(a, 0, 255).astype(np.uint8)[:, None]
        _SH = Image.fromarray(arr, 'RGBA')
    return _SH
