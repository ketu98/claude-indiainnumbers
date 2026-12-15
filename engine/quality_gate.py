"""Quality gate for Shorts: an episode that fails is NOT published (publish_github.py runs this first).

usage: python3 engine/quality_gate.py episodes/<folder>        # run before rendering, and again after
Prints PASS, or every problem to fix. Rules and reasons: RUNBOOK.md, "The quality gate".
"""
import json, os, sys, glob, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANES = ('rivalry', 'surprise', 'size-distance')
SHAPES = ('fit', 'true-size', 'people', 'distance', 'where', 'ranking')
words = lambda s: len((s or '').split())
norm = lambda s: re.sub(r'[^a-z0-9]+', ' ', str(s or '').lower()).strip()

def lanes_file():
    p = os.path.join(ROOT, 'channel', 'lanes.json')
    return json.load(open(p)) if os.path.exists(p) else {}

def lane_of(E):
    return (E.get('research') or {}).get('lane') or lanes_file().get(str(E.get('ep')), '')

def is_long(E): return E.get('kind') == 'long' or bool(E.get('chapters'))

def previous(ep):
    out = []
    for f in glob.glob(os.path.join(ROOT, 'episodes', 'ep*', 'episode.json')):
        E = json.load(open(f))
        if int(E['ep']) < ep and not is_long(E): out.append(E)
    return sorted(out, key=lambda e: -int(e['ep']))

def first_move(m):
    """Earliest numeric start time (s) of anything that moves on the hook map."""
    ts = []
    for k in ('fit', 'overlay', 'route', 'tally'):
        if isinstance(m.get(k), dict): ts.append(m[k].get('at'))
    for k in ('highlight', 'pins'):
        ts += [x.get('at') for x in m.get(k) or []]
    ts = [t for t in ts if isinstance(t, (int, float))]
    return min(ts) if ts else None

def check(ep_dir):
    E = json.load(open(os.path.join(ep_dir, 'episode.json'))); bad = []
    if is_long(E): return bad
    R, H, L = E.get('research') or {}, E.get('hook') or {}, E.get('lines') or []
    last = (L[-1].get('say', '') if L else '')
    # "photo" / "3d": the HyperFrames style (real photo or three.js scene first, no robots). Its own layout, so the map-scene checks don't apply.
    # Only for episodes the owner asked for, until he switches the daily Shorts to it. Every other check still applies.
    photo = E.get('format') in ('photo', '3d') and R.get('owner_request') is True

    # --- the topic
    lane = R.get('lane')
    if lane not in LANES: bad.append(f'research.lane must be one of {LANES}')
    prev = previous(int(E['ep'])); pl = [lane_of(e) for e in prev]
    asked = R.get('owner_request') is True
    if not asked and lane in LANES and lane != 'rivalry' and pl[:2] != ['rivalry', 'rivalry']:
        bad.append('2 of every 3 Shorts are rivalries: this one must be a rivalry too')
    if not asked and lane == 'surprise' and 'surprise' in pl[:5]:
        bad.append('a "surprise" Short was made in the last 5: use size-distance for the third one (surprise is 1 in every 6 at most)')
    if lane == 'rivalry':
        sides = R.get('sides') or []
        if len(sides) < 2: bad.append('rivalry needs research.sides: the 2+ named Indian sides people will defend')
        elif not photo and not any(norm(s) in norm(last) for s in sides): bad.append('the last line must name at least one of research.sides')
    g = R.get('guess_test') or {}
    if not all(str(g.get(k, '')).strip() for k in ('most_people_guess', 'real_answer', 'why_they_are_wrong')):
        bad.append('research.guess_test needs most_people_guess, real_answer and why_they_are_wrong')
    if len(R.get('candidates') or []) < 3: bad.append('research.candidates: compare at least 3 topic ideas, say why this one won')
    if len(R.get('refs') or []) < 2: bad.append('research.refs: at least 2 niche Shorts studied')
    shape = R.get('shape')
    if photo: pass
    elif shape not in SHAPES: bad.append(f'research.shape must be one of {SHAPES}')
    elif len(prev) >= 2 and all((e.get('research') or {}).get('shape') == shape for e in prev[:2]):
        bad.append(f'third "{shape}" map in a row: use another shape')

    # --- the first two seconds
    if photo:
        if not H.get('scene' if E.get('format') == '3d' else 'photo'): bad.append('hook.photo (first-frame photo and licence) or, for 3d, hook.scene (what the opening shows) is missing')
    elif E.get('format') != 'map' or not H.get('map'): bad.append('format must be "map" with a map in the hook (first frame)')
    else:
        t = first_move(H['map'])
        if t is None or t > 0.6: bad.append(f'nothing moves by 0.6 s in the hook map (first move: {t}); set a numeric "at" of 0.2-0.6')
    if words(H.get('text')) > 10: bad.append(f'hook is {words(H.get("text"))} words (max 10)')
    if not re.search(r'\b(india|ipl\b)', norm(H.get('text')) + ' ' + norm(E.get('title'))): bad.append('India is not named in the hook or title')
    title = E.get('title', '')
    if '?' not in title or len(title) > 70: bad.append('title must be a question of 70 characters or fewer')
    stat = norm(H.get('stat'))
    if not stat: bad.append('hook.stat (the real answer) is missing')
    elif f' {stat} ' in f' {norm(title)} ' and not any(norm(s) == stat for s in R.get('sides') or []):
        bad.append('the title gives the answer away')

    # --- the script
    if not photo and len(L) != 3: bad.append(f'{len(L)} host lines (need exactly 3, no cta card)')
    for i, x in enumerate(L, 1):
        if words(x.get('say')) > 15: bad.append(f'line {i} is {words(x.get("say"))} words (max 15)')
        if not photo and (x.get('visual') or {}).get('type') != 'map': bad.append(f'line {i} leaves the map')
    if '?' not in last: bad.append('the last line must ask viewers to pick a side')
    if sum(str(s.get('url', '')).startswith('http') for s in E.get('sources') or []) < 2: bad.append('at least 2 linked sources')

    # --- the rendered video
    vids = sorted(glob.glob(os.path.join(ep_dir, 'out', '*.mp4')), key=os.path.getmtime)
    if vids:
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', vids[-1]],
                                 capture_output=True, text=True).stdout or 0)
        if not 15 <= d <= 19.5: bad.append(f'video is {d:.1f} s (must be 15-19.5)')
    return bad

if __name__ == '__main__':
    bad = check(os.path.abspath(sys.argv[1].rstrip('/')))
    print('PASS' if not bad else 'FAIL\n- ' + '\n- '.join(bad)); sys.exit(bool(bad))
