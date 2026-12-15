# episode.json — format

One folder per episode: `episodes/epNN_<slug>/episode.json`. See ep01–ep03 for complete working examples.

```jsonc
{
  "ep": 4,                         // episode number (next after the highest in episodes/)
  "slug": "chai-vs-coffee",        // lowercase, hyphens
  "topic": "One-line question the episode answers",
  "hook": {
    "text": "Is Bangalore traffic really the worst in India?",   // the opening question (shown on screen, spoken by VEDA or the narrator)
    "lines": ["Is Bangalore", "traffic really", "the worst", "in India?"],  // optional manual line breaks (≤ 5 lines)
    "clip": "q25",                 // optional: SIGMA asks it with this voice-bank clip (text must match the clip exactly)
    "intro": "i01",                // optional: SIGMA's opener before the question (long-form only; not on Shorts)
    "tease": "?,??? tigers",       // Shorts (required): the MYSTERY number shown full size from the first frame (? for digits, unit kept)
    "stat": "1,411 → 3,682",       // Shorts (required): the real number, ≤ 14 chars. NOT shown in the hook when "tease" is set (website uses it); revealed by line 2
    "stat_label": "wild tigers in India · 2006 → 2022"   // Shorts: ≤ 40 chars under the tease
  },
  "research": {                    // RUNBOOK steps 1b, 2, 6b (not shown in the video; checked by engine/quality_gate.py)
    "lane": "rivalry",             // rivalry | size-distance | surprise
    "shape": "ranking",            // fit | true-size | people | distance | where | ranking
    "sides": ["Tamil", "Telugu", "Hindi"],   // rivalry: the sides people defend; the last line names at least one
    "candidates": ["idea · guess · real answer · why it won or lost", "…", "…"],   // at least 3
    "guess_test": {"most_people_guess": "…", "real_answer": "…", "why_they_are_wrong": "…"},
    "refs": ["…", "…"], "comment_bait": "…", "ours": "…", "self_check": ["a …", "b …", "c …", "d …"]
  },
 "format": "myth",                // map | classic | myth | versus | then-now | ranking | guess | viewer | tracker (RUNBOOK step 3); "long" for long-form
  "welcome": false,                // Shorts: false (no intro beat; the engine skips it on Shorts unless "beat"). Long-form: true = full VEDA / REGINALD / TARA intros.
  "lines": [ LINE, LINE, ... ],    // Shorts: 3 lines + the cta (18–24 s total): clue → REVEAL (bigstat) → twist → guess-prompt cta; long-form: see LONGFORM.md
  "last_word": {"react": "r08", "close": "s03"},   // SIGMA's closing card "THE LAST WORD" (voice-bank clips; skipped if missing)
  "title": "YouTube title, ≤ 70 chars, 1 emoji max",
  "description": "2–3 sentences + a question for comments",
  "hashtags": ["#IndianRailways", "#VandeBharat", "#India"],   // 3–5, most important first; #Shorts + #IndiaInNumbers are added automatically
  "youtube": {                     // optional extras for YouTube (see RUNBOOK step 4)
    "tags": ["indian railways daily passengers", "india train facts"]   // 8–12 search phrases
    // "title": "...", "description": "..."  (optional: override title/description on YouTube only)
  },
  "sources": [{"name": "Publisher / dataset (date)", "url": "https://..."}]
}
```

`github` (written by publish_github.py) and `upload` (written by the YouTube uploader: video id, slot, go-live time, 48-hour views)
are filled in automatically. Never edit them by hand.

## Long-form (16:9) — see LONGFORM.md and episodes/_examples/longform.json
```jsonc
{
  "kind": "long", "format": "long",
  "hook": {"text": "How does Indian Railways keep the whole country moving?", "clip": "L04"},
  "sigma_intro": "x01",                       // SIGMA: "Grab a chai. This one's the long version."
  "chapters": [
    {"title": "Two crore people a day", "lines": [ LINE, ... ]},
    {"title": "The fastest trains", "bridge": "x03", "host": "TARA", "lines": [ ... ]}   // bridge = SIGMA clip before the chapter card; host = who announces it
  ],
  "lines": [ CTA LINE ],                       // after the chapters
  "last_word": {"react": "r04", "close": "x05"},
  "thumb_number": "2 CRORE",                   // thumbnail: one huge number (≤ 10 chars)
  "thumb_text": "people a day",                // thumbnail: ≤ 4 words under it
  "title": "...", "description": "...", "hashtags": [...], "youtube": {"tags": [...]}, "sources": [...]
}
```
A SIGMA line can also go anywhere in `lines`: `{"spk": "SIGMA", "clips": ["r02"], "visual": {"type": "sigma", "kicker": "WAIT FOR IT"}}`
(no `say`; the caption is the clip text). Visual types `sigma` and `chapter` are used by SIGMA lines and chapter cards.

## LINE
```jsonc
{
  "spk": "VEDA" | "REGINALD" | "TARA" | "SIGMA",   // SIGMA uses "clips" instead of "say"
  "say": "What the voice speaks. Spell out years and tricky numbers: 'twenty twenty-five', 'seven hundred and forty one crore'.",
  "cap": "On-screen caption, same meaning, with digits: '741 CRORE passengers'. CAPS for 1–2 punch words.",
  "visual": VISUAL
}
```
Keyword timing: fields called `at` are a word from `cap` (e.g. "WORLD", "3.5x", "FULL"). The pop/ding happens when that word is spoken. If missing, a sensible default time is used.

## VISUAL types

**bars** — ranking / trend, 2–6 rows
```json
{"type": "bars", "title": "Traffic congestion · 2025", "subtitle": "Source: TomTom Traffic Index",
 "items": [["Bengaluru", 74.4], ["Pune", 71.1]], "unit": "%", "decimals": 1, "highlight": 0,
 "badges": [{"text": "#1 in India", "at": "India,"}, {"text": "#2 in the World", "at": "WORLD"}]}
```
`highlight` = row index (or list). `badges` ≤ 2. Optional `prefix` ("₹"), `indian`: true for Indian digit grouping, `max`.

**bigstat** — one huge counting number
```json
{"type": "bigstat", "value": 168, "label": "hours a year, stuck in rush hour", "count_at": "168",
 "then": {"text": "= 7 full days", "at": "FULL"},
 "tiles": {"n": 7, "label": "DAY", "icon": "note", "at": "FULL"}}
```
Optional `prefix`, `suffix` (" crore"), `decimals`, `indian`, `title`. `tiles` (≤ 8, icon "note" or a short text like "₹") is optional.

**vs** — two values side by side (A vs B, then vs now)
```json
{"type": "vs", "title": "UPI payments in October", "subtitle": "billions per month",
 "a": ["Oct 2022", 7.3], "b": ["Oct 2026", 25.47], "unit": " bn", "decimals": 1, "highlight": "b",
 "pill": {"text": "3.5x in 4 years", "at": "3.5x"}}
```

**gauge** — ring that fills while a number counts up
```json
{"type": "gauge", "title": "10 km drive", "value": 36.15, "max": 60, "format": "mm:ss", "unit_label": "minutes",
 "sub": {"text": "Evening rush: 45 min 27 sec", "at": "episode"}}
```
`format`: "mm:ss" or omit for a normal number (then `unit`/`decimals`/`prefix` apply).

**fact** — big headline figure + up to 3 supporting lines
```json
{"type": "fact", "kicker": "Average UPI value, every day (Oct 2026)", "big": "₹1,01,707 cr",
 "lines": [{"text": "First time above ₹1 lakh crore a day", "at": "DAY."}]}
```

**cta** — closing question (always the last line)
```json
{"type": "cta", "title": "Your city?", "chips": ["Pune", "Mumbai", "Delhi"], "button": "COMMENT"}
```

**map** — full-screen map (the globe flies from the previous map view to this one). Places: country code `"DEU"`, `"state:Rajasthan"`, or `[lon, lat]`.
```jsonc
{"type": "map",
 "view": "india",            // india | north-india | south-india | northeast | south-asia | asia | europe | africa | india-europe | world,
                             // or a place / list of places to frame (["DEU", "state:Rajasthan"]), or {"lon": 50, "lat": 35, "km": 9000}
 "zoom": 1.0,                // optional: >1 zooms out, <1 in
 "states": false,            // optional: draw Indian state borders
 "fit": {"into": "IND", "items": ["FRA", "ESP", "DEU"], "at": "FRANCE", "gap": 0.42, "counter": "countries",   // true-size shapes drop in one by one
         "from": 0, "count": true},  // from: items already shown (in the hook / last line) appear instantly; count: false hides the counter
 "overlay": {"shape": "state:Rajasthan", "onto": "DEU", "at": "RAJASTHAN", "label": "Rajasthan 3.4 lakh km² · Germany 3.6"},  // slides onto it at true size
 "route": {"from": "state:Ladakh", "to": [77.54, 8.08], "at": "Leh", "km": 3800, "label": "3,800 km by road", "from_label": "Leh", "to_label": "Kanyakumari"},
 "highlight": [{"id": "state:Uttar Pradesh", "label": "24 crore people", "at": "UTTAR"}, {"id": "BRA", "label": "21 crore"}],
 "pins": [{"ll": [77.59, 12.97], "text": "Bengaluru", "at": "Bengaluru", "dy": 46}],   // dx/dy: optional label offset (default dy -46, above)
 "card": {"kicker": "Uttar Pradesh vs Brazil", "big": "24 cr vs 21 cr", "sub": "UP has more people", "at": "MORE"}}
```
All parts are optional; use 1–2 per line. `fit` places the items itself (biggest first); keep it to 2–8 items. `route` without `km` uses the
straight-line (great-circle) distance; give `km` and `label` when you mean road/rail distance from a source. Map data:
Natural Earth (India's official boundary) and DataMeet (CC BY 4.0), credited on screen. In the hook: `"hook": {"text": ..., "map": {<map visual>}}`.

Any visual can add `"boing": true` on a REGINALD line for a comedy sound.

## Render
```
python3 engine/make_episode.py episodes/epNN_slug --preview 2,12,18,25,31,37   # contact sheet → work/preview.jpg
python3 engine/make_episode.py episodes/epNN_slug                               # full render → out/
```
Put a narrator recording in the folder as `hook.mp3|m4a|wav|ogg` to use it instead of VEDA's voice (it is denoised and enhanced automatically). `IIN_HOOK=veda` forces VEDA.
