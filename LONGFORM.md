# LONGFORM — make the weekly long-form video (16:9, 5–8 minutes)

The long-form "deep dive" answers one bigger question in 4–6 chapters. It builds watch hours (a second route into YouTube's Partner Program,
since Shorts-feed watch time doesn't count toward it) and shows the depth that YouTube's reviewers look for. Same cast, same rules
(RUNBOOK.md: cast, off-limits, sourcing, anonymity of SIGMA). Follow RUNBOOK step 1 (setup, voice bank), then step 0 below, RUNBOOK step 4 (research standards) and the rest of the steps below.

0. **Research before anything else (required, every long-form video).** A deep dive takes hours to make; make sure people want it first.
   - Read `research/scout/latest.md`, section **"Long-form in our niche"** (the top 4–30 min videos in our niche from the last 30 days:
     views per day, like and comment rates, length, channel size, top comments). If the file isn't from today, start the scout
     (`gh workflow run scout.yml -R ketu98/claude-indiainnumbers --ref main`), wait ~2 minutes, `git pull`, read it again.
   - Read `research/performance/latest.md`: the **Long-form** table (our past deep dives: kept at 30 s, average % watched, the
     biggest drop and its chapter, where views came from) and the Shorts groups marked 🟢 (subjects our audience already stays for).
   - WebSearch the planned question's wording: what people actually type (YouTube/Google autocomplete phrasing, "why…", "how much…").
   - Write it down in `episode.json` → `"research"`: `"refs"` (3 long-form videos you learn from: title, link, views/day, length,
     what made people click: the title words and the thumbnail promise, how the first 30 s open), `"search_phrase"` (the exact phrase
     people type, which goes in the first 40 chars of the title), `"from_shorts"` (which 🟢 Shorts subject or matchup this expands,
     with its stayed %), and `"ours"` (what our last deep dive's numbers say to fix: e.g. "lost 40% by 0:30: open on the answer's
     stakes, not an intro"; "0% search views: title wasn't a typed question").
   - **Rules from it:** the topic must expand a 🟢 Shorts subject or a breakout long-form angle from the scout (never a compilation of
     unrelated numbers: Ep 05 "One Day in India in Numbers" got 0 views in 48 h). The first 30 s must restate the title's question
     and show its most surprising number as a teaser within 10 s (no slow intro). If our last deep dive's biggest drop was in a
     particular kind of chapter (a list of numbers, a slow history part), don't build one like it again.

   - **Long videos come from winning Shorts** (owner's go-ahead, 15 Dec 2026): expand the Short with the best stayed % and views that has no deep
     dive yet, on the same question, so the Short can send people to it. In your message, remind the owner to set it as the Short's
     "Related video" in YouTube Studio (the uploader can't), with both links.
   - **Thumbnail**: our first deep dives got about 1.5% clicks. Promise one surprising thing in 3 words or fewer next to one huge number, and
     don't repeat the title.

1. **Topic**: first an open Issue labelled `idea` marked "Long-form" (oldest, or one dated this week; then comment the episode Issue link
   on it and close it), else this week's planned long-form question (the `L` line in `channel/sigma_script.json` dated today, or the newest one not yet in the
   LOG `Q` column; use its clip if it's in the bank),
   else (also before the planned `L` line whenever SIGMA is paused) a request marked `long:` in `topics/requests.md` (delete it once made), else your own broad question. Prefer subjects the recent Shorts did well on
   (TRACKER.md "Views 48h" column) and expand them.
   **Search first**: a new channel's long-form views come mostly from YouTube search, not the home feed. The question must be one
   people actually type: a specific "how / why / how much" about one thing ("How does India feed 140 crore people every day?",
   "Why are Indian train tickets so cheap?", "How much does ISRO spend on a launch?"), never a broad compilation ("One day in India
   in numbers"). If the planned question is too broad, keep its subject and sharpen it into a searchable question (say so in your message).
   Check with WebSearch / YouTube autocomplete phrasing that people search it.

2. **Research**: 12–20 solid, sourced numbers (same standards as RUNBOOK step 4) across 4–6 angles. Compute derived numbers in Python.
   Every chapter needs at least 2 numbers, and the video needs a real narrative: what, how big, how it changed, why, what it means for an ordinary person.

3. **Write `episodes/epNN_<slug>/episode.json`** (`SCHEMA.md`, long-form section; example: `episodes/_examples/longform.json`):
   - `"kind": "long"`, `"format": "long"`, `"hook": {"text": "<clip text>", "clip": "L0N"}`, `"sigma_intro": "x01"` (or `x02`).
   - `chapters`: 4–6, each `{"title": "...", "lines": [...]}` with 6–12 lines. Add `"bridge": "x03"` (or `x04`) to one or two chapters
     where the story turns. Chapter titles ≤ 40 chars, curiosity-driven ("The trains nobody sees", not "Freight").
   - Lines: same rules as Shorts (≤ 25 words `say`, ≤ 20 words `cap`, a visual for every number, no two identical visuals in a row),
     rotating speakers naturally, with the hosts reacting to each other between numbers. Target **5–8 minutes** in total (about 45–70 lines).
   - **Ask for support, warmly** (vary the wording every week; grateful and friendly, never pushy, never guilt-trippy):
     - **Mid-video nudge**: at the end of chapter 1 or 2, one host line (≤ 18 words), e.g. TARA: "If you're enjoying this, a quick like
       really helps a small channel like ours. Thank you!"
       with `{"type": "cta", "title": "Enjoying it?", "chips": ["Tap LIKE"], "button": "LIKE"}`.
     - **Closing**: top-level `lines` = (1) a host asks the comment question (`cta` visual with answer chips), then (2) a warm
       like / share / subscribe line from a different host, e.g. VEDA: "Thank you for spending these minutes with us. If you learned
       something, like it, share it with a friend who'd love these numbers, and subscribe so you don't miss next week's deep dive."
       with `{"type": "cta", "title": "Thank you!", "chips": ["LIKE", "SHARE", "SUBSCRIBE"], "button": "SUBSCRIBE"}`.
       SIGMA's Last Word comes after that. `"last_word": {"react": "rNN", "close": "x05"}` (or `x06`).
   - Title ≤ 70 chars: the searchable question or its answer, with the exact search words in the first 40 chars
     ("How India Feeds 140 Crore People Every Day"), at most 1 emoji, no "in Numbers" filler. `description`: 3 short paragraphs (what the video answers, the 3 most striking numbers,
     a question for comments). Chapters are added automatically. `hashtags` 3–5 (no #Shorts), `youtube.tags` 12–15.

4. **Preview**: `python3 engine/make_episode.py episodes/<folder> --dry` prints the length and chapter times. Then
   `--preview` with ~9 times (hook, each chapter card, a few numbers, last word). Check `work/preview.jpg` (16:9 tiles).

5. **Render**: `python3 engine/make_episode.py episodes/<folder>` takes about 2 minutes per minute of video. It also writes a
   thumbnail (set `"thumb_number"`: the one most striking number, ≤ 10 chars, e.g. "2 CRORE", and `"thumb_text"`: at most 3–4 words under it, e.g. "people a day"; it must read at phone size, never repeat the whole title) (`*_thumb.jpg`) and chapter times (`*_chapters.json`) into `out/`.

   **Website article**: also write `episodes/<folder>/article.md` as in RUNBOOK step 5, but 400–700 words with one `## ` section per chapter.

6. **Deliver**: SendUserFile the thumbnail (not the mp4, it's large) plus a short SendUserMessage: question, chapter list, length,
   the most striking numbers, and the Issue link once published.

7. **Publish**: as RUNBOOK step 9 (LOG line with `long` in the kind column), with `--slot Weekly`. The uploader posts it as a normal
   video (not a Short), adds the chapters to the description and sets the custom thumbnail.
