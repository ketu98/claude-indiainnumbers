# RUNBOOK — make one India in Numbers Short

You are making ONE new episode of **India in Numbers** (YouTube @IndiaInNumbersPanel): an 18–24 second vertical Short where three
animated hosts answer one question about India with real, sourced data, opened and closed by **SIGMA (Σ)**, the channel's anonymous narrator.
Three Shorts are made per day, one per run. For the weekly long-form video, follow **LONGFORM.md** instead.
After you publish to GitHub (step 9), the YouTube uploader workflow posts the episode automatically: it checks it, uploads it as private and
schedules it to go public at the next free Shorts slot, 8:30 AM, 1:30 PM or 7:30 PM IST, at least 3 hours after the push (`short_slots` in `channel/youtube.json`). There are **3 Shorts a day** (runs at about 3:47, 9:47 and 15:47 IST), so "the last 2 episodes" and "never 3 map in a row" count across all of them. **You (Claude) never upload or post anything yourself.** Your title, description and hashtags go straight to YouTube.

## The cast (keep them in character)
- **SIGMA (Σ)**: the narrator. A recorded human voice (pre-recorded clips from the private voice bank), never TTS. SIGMA asks the hook and has
  **The Last Word**. SIGMA is a mystery handle: never name, describe, hint at or speculate about the person behind it, anywhere (scripts,
  captions, titles, descriptions, Issues, messages). Never write the owner's name in this repo (only exception: the website credit `AUTHOR` in `engine/build_site.py`, which you leave as it is).
- **VEDA** (cyan, calm American female): precise, warm, the "here's what the data says" voice.
- **REGINALD** (gold, posh British butler): dry wit, verdicts and roasts. "I'm afraid", "old chap", "splendid". Never mean about people or places.
- **TARA** (pink, bright American female): excited reactions, relatable comparisons (web series, chai, traffic), usually the closing question.
Rotate who leads. No host gets more than 2 lines after the welcome. Vary who gives the big verdict. Never call the hosts AIs, never claim they are real people.

## Why variety matters (read once)
YouTube refuses to pay channels whose videos look template-made with little variation. Every episode must feel different: a new subject, a rotating
**format** (step 3), a different lead host, varied visuals, and a real insight (a comparison, a surprise, a "so what") rather than a list of numbers.

## Steps

1. **Setup**
   - Clone without the big `videos/` folder:
     `git clone --depth 1 --filter=blob:none --sparse https://github.com/ketu98/claude-indiainnumbers ~/claude-indiainnumbers && cd ~/claude-indiainnumbers && git sparse-checkout set --no-cone '/*' '!/videos/'`
   - `git config user.name "India in Numbers bot"` and `git config user.email "iin-bot@users.noreply.github.com"`.
   - `bash setup.sh`, then run the `export IIN_FONTS=...` line it prints.
   - **SIGMA paused?** If `channel/SIGMA_PAUSED` exists, skip the voice bank entirely (don't attach or clone it): VEDA says the hook,
     leave out `clip`, `intro` and `last_word`, and don't mention SIGMA in your message. Today's planned `q` question is still the topic.
   - **Voice bank** (private): attach `ketu98/iin-voice-bank` with the add_repo tool (access "push") and clone it to `~/iin-voice-bank`
     (`git clone --depth 1 https://github.com/ketu98/iin-voice-bank ~/iin-voice-bank`), then `export IIN_VOICE_BANK=~/iin-voice-bank`.
     - If `~/iin-voice-bank/inbox/` has new recordings: `python3 engine/voice_bank.py inbox`. It matches each file to its script by name
       (`Script_01.m4a` …), cuts it into clips and renames the finished script in `sigma-scripts/` to `Completed_…`. For every `PROBLEM:`
       line, tell the owner exactly which recording and what to redo. Then commit and push both repos:
       `cd ~/iin-voice-bank && git add -A && git commit -m "Process recordings" && git push`, and in this repo
       `git add -A sigma-scripts && git commit -m "SIGMA: recordings processed" && git push`.
     - `python3 engine/voice_bank.py status` shows which clips exist. Weekly scripts are written by the Friday "SIGMA weekly script" task
       (see WEEKLY_SCRIPT.md).
     - If the bank repo can't be attached or is empty, carry on without SIGMA (VEDA asks the hook, no Last Word) and mention it in your message.
     - Clips are private: never copy them into this repo, never send them anywhere.

1b. **Study what's working right now (every video, before picking the topic).**
   - Read `research/scout/latest.md` (the niche scout: the top Shorts in our niche from the last 10 days with views per day, like and
     comment rates, length, channel size, their top comments, and our own latest uploads' numbers). Its first line has the date. If it
     isn't today's (GitHub sometimes skips scheduled runs), start it yourself: `gh workflow run scout.yml -R ketu98/claude-indiainnumbers --ref main`,
     wait ~2 minutes, `git pull`, and read it again; only if that fails, say so in your message and carry on with WebSearch only.
   - Read `research/performance/latest.md` (our own results from YouTube Analytics, refreshed every 6 hours by the uploader workflow:
     every Short's **stayed %** (engaged views ÷ views; it reads about 10 points below Studio's "Stayed to watch"; videos marked ⏳ are still waiting for data and are not judged yet), plus views, average % watched, subscribers gained, and the
     groups by format and category marked 🟢 repeat / 🟡 / 🔴 avoid). This is the channel's own verdict and it beats any rule of thumb
     in this file when they disagree. If its top says "Public numbers only", go by views and say so in your message.
   - **Pick by lane (required; owner's go-ahead 15 Dec 2026).** Every Short belongs to one lane, written in `research.lane`:
     | lane | what it is | how often | our results so far (15 Dec) |
     |---|---|---|---|
     | `rivalry` | Indian side vs Indian side: states, cities, languages, cuisines, teams, airports. People have a side and defend it | **2 of every 3** | 45.8% stayed, 1,336 median views; holds the record (Ep 24, 8.9K) |
     | `size-distance` | how big / how many fit / how far | up to 1 in 3 | 43.9%, 1,121 |
     | `surprise` | any other everyday India fact with a wrong common guess | at most 1 in 6 | 35.8%, 951 |
     These are small samples. When "By lane" in `research/performance/latest.md` has 8+ videos per lane and says otherwise, tell the owner.
   - **Compare 3 ideas before choosing.** Take at least 3 from `topics/plan.md` (or your own), check each one's real answer, and write
     `research.candidates`: one line each with the guess, the real answer and why it won or lost. Choose the one where (1) the common guess is most
     clearly wrong, (2) the most viewers have a side in it, and (3) the finish is closest or most unexpected. Never repeat the angle of a "Worst 5" Short.
   - If the subscribers line says more than 1,000 views per subscriber, the closing line should name the next matchup when it fits in the words.
   - Write down, in `episode.json` under `"research"`: `"refs"`, 2–3 of today's top Shorts you learn from (title, link, views, likes %,
     comments %, length, what made it work: the first-second visual, the question, the twist, the ending), `"comment_bait"` (what
     people argue about in their top comments, e.g. "which state is bigger", "you forgot X") and `"ours"` (from
     research/performance/latest.md: the 🟢 group or Best-5 Short this episode builds on, with its stayed % and views, and the 🔴
     pattern you are avoiding). Keep it short: one line each.
   - Use it: pick a topic/angle in the same family as what's pulling views (but our own, with our own data), match the length of the
     winners, copy the hook mechanics (motion in the first second, a question people want answered), and write the last line so
     people want to comment (a choice between two named things, or "which one did I miss?"). Never copy a video, its title word for
     word, or its script. Never make a topic just because it's viral if it breaks the off-limits list.

2. **Pick the topic** (go wide: space, nature, sports, food, energy, money facts, culture, cities, transport, digital, tourism, education, geography, records…)
   - **Pick what people feel in daily life.** Prefer topics a viewer touches themselves (prices, chai, trains, traffic, phones, cricket,
     cities, food, weather, jobs) over institutional counts (how many X an agency has done). If the topic is institutional, find the
     everyday angle ("your phone's maps run on these satellites") and lead with that.
   - **The wrong-guess test (required, every Short; learned 9 Dec 2026).** Ep 20 "Which metro gets the most rain?" (answer: Mumbai,
     what everyone guesses) and Ep 21 "Where does India grow its coffee?" (Karnataka, what most people know) both kept **under 40%**
     of viewers, against 51% for Ep 17. If a viewer guesses right in the first second, there is nothing to wait for, so they swipe.
     Before writing anything, write in `episode.json` → `"research"` → `"guess_test"`:
     `{"most_people_guess": "...", "real_answer": "...", "why_they_are_wrong": "..."}`. Pass only if the common guess is clearly
     wrong or way off (wrong place, wrong order, off by 2x+), or if nobody can confidently guess at all (a true-size "which is bigger?" race).
     If it fails: **turn the surprise into the question** (rain → "One Indian village gets 5x Mumbai's rain. Which one?";
     coffee → "Where does most of India's coffee end up?") or pick another topic. An owner idea or a planned `q` question also has to pass;
     if it doesn't, keep its subject and re-angle the question onto its most surprising number, and say so in your message.
   - **The best fact is the question, never the last line.** Find the single most surprising number in the research. If it would
     have been the "twist" in line 3, the episode is built the wrong way round: make it the hook.
   - **Owner's ideas first**: open Issues labelled `idea` (`gh api "repos/ketu98/claude-indiainnumbers/issues?labels=idea&state=open"`).
     Skip ones marked "Long-form" (those are for LONGFORM.md) and ones whose "Make it on" date is in the future; if one is dated today, do that one,
     else the oldest. Follow its question, format and angle: the owner's angle and lines are the heart of the episode (keep the facts sourced;
     if a number they gave can't be verified, use the verified figure and say so in your message). Then comment on the idea Issue with the
     episode Issue link and close it.
   - Then `topics/requests.md`: if the owner left a request, do the top one and delete it from the list. **Skip lines starting `long:`** (they belong to LONGFORM.md; leave them there).
     For an owner idea or request, set `"owner_request": true` in `research`: it skips the lane mix in the gate, nothing else.
   - Otherwise **`topics/plan.md`**: the list of matchups, best lanes first. Every guess and answer in it is unverified until you research it.
     Delete the ones you use or rule out, and add any good new matchup you come across, so it always holds at least 10.
   - The `q` lines in `channel/sigma_script.json` are only used when SIGMA is not paused, and they must pass the same lane, guess and gate rules.
   - Then `topics/backlog.md`, or a timely angle (fresh official data this week).
   - Never repeat a topic in `episodes/LOG.md`, and don't use the same category as either of the last 2 episodes.
   - **Off-limits**: religion, caste, communities, politics, elections, parties or politicians, crime by group, health or medical advice,
     personal finance or investment advice, disasters or death tolls, anything that ranks people or states as "worse" in a demeaning way.
     Factual brand and company mentions are fine.

3. **Pick the format**. **Every Short is `map`** (owner's decision, 12 Dec 2026). Variety comes from the **map shape**, not from
   leaving the map: never the same shape three times in a row. Write `"shape"` in episode.json → `"research"` as exactly one of
   `fit`, `true-size`, `people`, `distance`, `where`, `ranking`.
   **Why (learned 12 Dec 2026):** Ep 32 "Is Mumbai one of the world's 10 biggest cities?" was made non-map only to follow the old
   "never 3 maps in a row" rule: it opened on a still text card and kept **22%** of viewers. Every non-map format so far sits at
   23–33% stayed, the map Shorts at 45–58%. A non-map format (`versus`, `ranking`, `guess` …) is allowed only if the owner asks for
   it, and even then its first frame must move (a map, a race, shapes appearing), never a text card. Set `"format"` in episode.json.

   **Why maps (research, 8 Dec 2026):** the channel's own Shorts lost ~71% of viewers in the first seconds (dark text cards, no picture of
   the subject). The breakout facts channels in this niche are map-first: Geoventra (434 subscribers, 29 Shorts) gets 24K–150K views
   a Short with "How Many Countries Can Fit Inside India?", "Can You Walk from India to Vietnam?"; Loud Atlas, Map Mover, Geo Space and
   BorderByte do the same. Size and distance on a map need no sound and no context, so people stop scrolling.
   Copy the **formula**, never their videos, titles word for word or their angles in a row: every map episode is our own data question.

   **`map` episode shapes** (each line's visual is `"type": "map"`, see SCHEMA.md; the map fills the whole screen from frame 0):
   | shape | example question | visual |
   |---|---|---|
   | fit inside | "How many European countries fit inside India?", "How many Keralas fit inside Rajasthan?" | `fit` (true-size shapes drop in, with a count) |
   | true size | "Is Rajasthan bigger than Germany?", "Which country is the size of Uttar Pradesh?" | `overlay` (one shape slides onto another at true size) |
   | people vs places | "Which Indian state has more people than Brazil?" | `highlight` + `card` with the population numbers |
   | distance | "How far is Kanyakumari from Leh?", "Could you drive from Delhi to London?" | `route` with a km counter |
   | where in India | "Where does India grow its tea?", "Where are India's 58 tiger reserves?" | `highlight` states / `pins` |
   | map ranking | "India's 5 biggest states, ranked" | `highlight` one by one with value labels |
   Every map episode still needs **real sourced numbers** (areas, populations, distances, production) and one surprise. Areas in the
   map data (`engine/geo/*.json`, `"area"` km²) are for drawing; say official figures from a source (Census, Survey of India, World Bank).
   Never show or describe India's borders differently from the official map (the engine's data already uses India's official boundary),
   never make claims about disputed areas, and never do "what if India swapped places / annexed / merged with" style episodes.
   | format | header label | shape |
   |---|---|---|
   | `classic` | THE PANEL | question → 3 numbers → verdict |
   | `myth` | MYTH OR FACT? | a popular belief as the question; the data reveals MYTH or FACT (big `fact` card) |
   | `versus` | INDIA VS THE WORLD | India against other countries (`bars` or `vs`) |
   | `then-now` | THEN VS NOW | 10–25 years ago vs today (`vs`), and what changed |
   | `ranking` | THE RANKING | a top-5 of cities/states/things, never a "worst" ranking of people |
   | `guess` | GUESS THE NUMBER | the hook dares a guess ("Guess before it lands."); line 1 gives a hint, line 2 reveals. Never spend a whole line only asking for a guess |
   | `viewer` | YOU ASKED | answers a viewer question from `topics/requests.md` (say "a viewer asked", never their name) |
   | `tracker` | THE TRACKER | this month's official figure vs last month/last year (UPI, car sales, flights…) |
   | `map` | INDIA ON THE MAP | the shapes above: fit inside, true size, people vs places, distance, where in India, map ranking |

4. **Research** (WebSearch / WebFetch)
   - Need **at least 3 solid numbers**, each from a named, linkable source: official first (PIB, ministries, NPCI, RBI, IMD, MoSPI, ISRO,
     data.gov.in, World Bank, UN), else reputable media quoting them. Use the latest figures and say the year on screen.
   - Cross-check key numbers with a second source where possible. If sources disagree, use the official one or drop the number.
   - Compute derived numbers (per day, per second, % change, ratios) **in Python** and present them as "about …".
   - **Rupees first**: prefer ₹ figures (lakh/crore). If a source gives US$, add the ₹ equivalent ("about ₹…") at the latest rate.
   - Never invent or round misleadingly. If you can't find 3 solid numbers, pick another topic.
   - Find one genuine insight: a surprising comparison or a "so what does that mean for daily life".

5. **Write `episodes/epNN_<slug>/episode.json`** following `SCHEMA.md` (copy the newest episode as a template).
   - NN = highest existing episode number + 1 (pull main first).
   - **The first 2 seconds decide everything — QUESTION FIRST, ANSWER LATER.** On Shorts, YouTube only pushes a video to more
     people when most viewers "stay to watch" instead of swiping (aim for 50%+, then 60–70%). What the channel's own data says
     (Dec 2026): Shorts that showed the answer in the title and on the first frame (ep04–ep14) kept only **~20%** of viewers;
     the one Short that opened on a plain question ("Is Bangalore traffic REALLY the worst in India?") kept **50%**. Once the
     number is on screen there is nothing left to wait for. Also ~80% of feed views came from the US: the first frame must say
     **India** so the right people stop and YouTube learns who the channel is for. So:
     - **`hook.text`**: a short question (≤ 10 words, spoken in under 2.5 s) that names **India / Indians / an Indian city** and
       that a viewer can guess at: "How many cups of chai does India drink a day?", "Which Indian city has the worst traffic?",
       "Has India won more Olympic medals than Jamaica?". With a SIGMA clip, use the clip's exact text as usual
       (`"clip": "qNN"`; no `intro` on Shorts); if the planned `q` text doesn't name India, VEDA asks your India version instead.
     - **`hook.tease` (required)**: the mystery number shown full size from the very first frame, ≤ 14 chars, with `?` in
       place of the digits and the unit kept: `"?? crore cups"`, `"?,??? tigers"`, `"₹?? per GB"`. Never the real digits.
     - **`hook.stat` (required, never shown in the video's hook)**: the real number, ≤ 14 chars (`"1,411 → 3,682"`); the website
       uses it. **`hook.stat_label`** (≤ 40 chars): what the number counts, in viewer words, with India and the year
       (`"cups of chai India drinks · per day"`). Tease + label + question must make sense with the sound off in 1 second.
     - **No intro beat**: set `"welcome": false`.
   - **Map episodes (`"format": "map"`)**: add `"map"` to the hook (e.g. `{"view": "india"}` or a view showing both places in the
     question) so the first frame is the map with the question on top; `tease` is optional there (leave it out when the map itself is
     the mystery, e.g. "how many fit"). Then 3 host lines with `"type": "map"` visuals that build one story: line 1 starts the action
     and knocks out the obvious guess (first shapes drop in / the route starts), line 2 keeps building, line 3 is the reveal (the count
     lands, `card` with the number) and ends with the comment question. The camera flies between views by itself. Check the preview: shapes must sit inside the frame and
     above the speech bubble; if the fit looks messy, use fewer, more different-sized items.
     **Retention rules for map episodes (learned from Ep 17, 8 Dec: 51% stayed, ~1,160 views, then the feed stopped testing it):**
     - **Something moves in the first second**: put the first 1–2 `fit` items (or the route start / first highlight) in the hook's
       map with numeric `at` in seconds (e.g. `"at": 0.4, "gap": 0.7`; the first one must start by 0.6 s, and `"count": false` so the counter doesn't cover the question);
       then line 1 continues with `"from": 2`. Never 3 seconds of a still map.
     - **3 host lines, 15–18 s total. No `cta` card** (this replaces the `cta` and 18–24 s rules below, which are for non-map formats): the last host line stays on the map and ends with the comment question (a choice between two
       named things: "Which state is next: UP or Maharashtra?"). A dark card at the end makes people swipe before the end.
     - **Watch it happen, not labels appearing.** The visual must build up over time towards the answer: shapes dropping in with a
       count (`fit`), one shape sliding onto another (`overlay`), a route with a km counter (`route`), or places lighting up **one at a
       time, smallest first, biggest last**. Never show all the labels/values in one go: once every number is on screen, people swipe.
       A `highlight`/`pins` "where in India" map that only labels states is the weakest shape: use it only with a count-up or one-by-one order.
     - **Hold the answer.** Line 1 rules out the wrong guess on screen (the obvious answer lights up, then gets beaten / crossed out),
       line 2 builds towards the answer, and the answer itself lands at about 9–12 s, close to the end, followed only by the comment question.
       No separate "twist" fact after the reveal: the surprise *is* the reveal.
     - The reveal (`card`) lands before ~12 s.
  **The Ep 24 recipe (our record: 8.9K views, 70% "Stayed to watch" in Studio; use it for every `rivalry`):** the obvious favourite lights up
     first → line 1 knocks it out at once with its number ("Bollywood? Only 226. Fourth place!") → line 2 raises a stronger rival, with
     places lighting up one by one → line 3 lands the winner by a small margin and asks people to pick between the top two ("Tamil or Telugu?").
     Keep it friendly: celebrate the winner, never mock the loser.
        **What has worked so far (update as results come in):** Ep 17, true-size countries dropping INTO India (`fit`): 1,163 views,
     51% stayed, viewers watched ~77% of it on average, 9 likes. Ep 18, a Europe-only map with an area race in bars (`tally`): 1,083 views
     but 47.5% stayed and only ~7 s of 17 s watched on average. Ep 19, India vs Africa population (non-map): 1,037 views, 37% stayed.
     Ep 20 (metro rain, `pins`) and Ep 21 (coffee states, `highlight`), 9 Dec: **under 40% stayed**: the answers were easy to guess and
     the map just showed labels, with the best fact (Mawsynram, coffee exports) saved for the last line.
     The scout's biggest winners (Inspector Monkey 3.5M, "X vs every country in Y: which is bigger?") are races nobody can call in
     advance, with shapes piling up until the end.
     So: keep India big on screen and move real shapes onto or into it (`fit`, `overlay`); use `tally` bars only as a small extra, never
     as the main visual. ~30% of viewers are in the US and only ~17% in India: keep English, and explain any Indian unit on screen
     (lakh km² → also say "million km²" in the caption or card).
     **Titles for map episodes** are plain curiosity questions with the place names first: "How Many European Countries Fit Inside India? 🗺️",
     "Is Rajasthan Bigger Than Germany? 🇮🇳", "How Far Is Leh From Kanyakumari? 🛣️". Hashtags: a place tag, then `#Geography` / `#Maps`, then `#India`.
   - Then **3 host lines + the `cta`** (4 lines total). Each `say` about 14 words max (the `cta` about 12), each `cap` about 12 words max.
     - **Line 1 (build-up, no answer yet)**: a clue or a dare that makes the viewer commit to a guess: "Most people guess under
       ten crore. Not even close.", "Hint: it's more than all of Europe combined." Visual: a `fact` or `bars` with the
       comparison, never the answer number.
     - **Line 2 (THE REVEAL, about 7–10 s in)**: the answer, with a `bigstat` counting up to it (`count_at` = the number word).
       Big, loud, a pop.
     - **Line 3 (twist / so what)**: the surprise behind the number: a comparison, a "but…", what it means in daily life.
     - Every line adds something new. Cut any line that only repeats.
   - **The `cta` line is a guessing prompt** that gets comments: "Did you guess right? Drop your guess below!",
     "Be honest, what did you guess? Comment it!", "Tag the friend who'd guess too low!". Change the wording every day,
     one sentence, never pushy. (LIKE · SHARE · SUBSCRIBE pills appear on
     screen automatically on the closing card and the Last Word.) Optional `"follow_line"` changes the small text under SIGMA's Last Word
     (default "A new question every day. Follow along!").
   - **The Last Word**: `"last_word": {"react": "rNN", "close": "sNN"}`, using clips that exist in the bank (`voice_bank.py status`;
     each clip's tone is in `bank.json`). Pick the reaction whose tone fits the result (`wow` surprising · `ouch` a bad number ·
     `proud` India does well · `fun` only if it truly matches what happened in this script · `calm` neutral). Avoid the react/close
     used in the last 2 episodes when there's a choice (see LOG). Total length target: 18–24 s including the Last Word (map episodes: 15–18 s, no `cta` card), never over 26 s (shorter Shorts are watched to the end and replayed more).
   - Use a different visual type on consecutive lines. Give every number a visual.
   - Spell out years and big numbers in `say` ("twenty twenty-six", "seven hundred and forty one crore"); use digits in `cap`.
   - **Title = the question, never the answer.** ≤ 70 chars, at most 1 emoji, India and the main search words (e.g. "UPI",
     "Indian Railways", "tigers") in the first 40 chars. Questions and open loops, no answer digits:
     ✅ "How Many Cups of Chai Does India Drink Every Day? ☕", "India Has More Tigers Than You Think 🐅",
     "Is Bangalore Traffic REALLY the Worst in India? 🚗" · ❌ "India drinks 100 CRORE cups of tea every day ☕".
     Description: start with a tease sentence that doesn't give the answer ("Most people guess way too low."), then
     2–3 sentences with the key numbers (search needs them), ending with a question for comments. Fill `sources` with every source used.
   - **YouTube discoverability** (goes straight to YouTube, so it must be accurate and on-topic):
     - `hashtags`: 3–5, most important first. The first 3 show above the title: 2 specific topic tags people actually search
       (`#IndianRailways`, `#ISRO`, `#Bengaluru`), then a broad one (`#India`, `#IndiaFacts`). `#Shorts` and `#IndiaInNumbers` are added
       automatically. WebSearch which hashtags are in use for the topic this week; pick only ones directly about the episode.
     - `youtube.tags`: 8–12 search phrases a viewer would type.

   - **Website article**: write `episodes/<folder>/article.md` (it becomes the page `indiainnumbers.org/facts/<slug>/` once the video
     is public). 150–300 words, plain neutral writing (no host voices, jokes or emojis). The **first paragraph answers the question
     directly in 1–2 sentences** with the main number and its year (Google shows it as the summary). Then 2–4 `## ` sections with the
     other numbers, context and the "so what". Every number must come from the episode's `sources`; a small markdown table is fine.
     Charts, the video link and the sources list are added automatically.
   - **Quiz and extras** (same folder as `article.md`): `quiz.json` with **10** multiple-choice questions on the article's numbers and context (each answerable from the article),
     `[{"q": "...", "options": ["a", "b", "c", "d"], "answer": <index of the right option>, "why": "<one sentence with the number>"}]`
     (plausible wrong options; spread the right answers evenly across A–D). Optional `extras.json`:
     `{"flow": {"title": "...", "steps": ["3–6 short steps"]}}` for a cause → effect or "how it works" chain (animated flowchart),
     `"hero": {"big": "<≤ 12 chars>", "label": "..."}` to choose the headline number card, `"videos": [{"id": "<YouTube id>", "title": "..."}]`
     only for an official video (ministry, ISRO, the company itself), and `"image": {"src", "alt", "credit", "link"}` only for a
     Wikimedia Commons photo whose licence (CC0, public domain, CC BY, CC BY-SA) you checked on its file page; credit as the page says.
     **Topic photos (always)**: add `"photos": ["<3 short Wikimedia Commons search queries for the subject>"]` (e.g.
     `["Bengal tiger Bandhavgarh", "Bengal tiger Ranthambore", "Tadoba tiger"]`: concrete things that photograph well, no
     people's names). The "Topic photos" workflow finds freely licensed photos for them, credits them and rebuilds the site.
     About 2 minutes after your push, `git pull` and **look at** `site/photos/<slug>/*.jpg` (Read the files). If one is off-topic
     (wrong place, wrong subject, odd), delete it, remove its entry from `credits.json`, add its `title` to
     `site/photos/blocklist.json`, replace its query with a better one, and push again.
     Never use images from news sites or Google Images. See `engine/build_site.py` (top) for the format.

6. **Preview and check**: `python3 engine/make_episode.py episodes/<folder> --preview <times>`, using times about 2 s into each line
   (it prints line start times) plus `0` (the very first frame: the question and the `tease` must be big and readable there, and the real number must NOT appear before line 2), one in the hook and one in the Last Word.
   Open `work/preview.jpg`: text fits, nothing overlaps, the total (`T_END`) is 18–24 s (trim words if not),
   numbers are right, the header shows the format. If it printed "note: ... not in the voice bank", fix the clip id or drop it.

6b. **The quality gate (required, every Short).** Run `python3 engine/quality_gate.py episodes/<folder>` before rendering, and again after.
   It checks the lane mix, the wrong-guess test, 3 compared ideas, motion by 0.6 s, hook length, the hidden answer, 3 short lines, a closing
   question and the final length. `publish_github.py` refuses to publish an episode that fails. **Fix the episode, never the gate**: don't edit
   `engine/quality_gate.py`, `channel/lanes.json` or an older episode to get through, and never write a field that isn't true.
   Then judge what a script can't. Look at the preview at 0, 0.6, 1 and 2 s and answer honestly in `research.self_check` (one line each):
   (a) with the sound off, is the question clear within 1 second? (b) does a viewer already have a side or a guess? (c) is the answer still
   unknown at 8 s? (d) would someone from the losing side comment? Any "no" means rewrite. If it still isn't good after 2 rewrites, switch to
   another idea from `topics/plan.md`. Three good Shorts a day is the target, so start again with a better idea rather than publish a weak one.

7. **Render**: `python3 engine/make_episode.py episodes/<folder>`. The file ends in `_sigma.mp4` when SIGMA's voice was used.

8. **Deliver to the owner** (status "proactive"; the owner may be away):
   - SendUserFile: the mp4 from `out/`, caption "Ep NN · <date, time IST> · <format> · <title>".
   - SendUserMessage, short: the topic, the 3 key numbers with sources, which SIGMA clips were used (or why none),
     and "It will be posted to YouTube automatically (the Issue will say when; label it `skipped` to stop it)."

9. **Publish to GitHub** (commits and pushes everything):
   - Copy the `*_upload.txt` from `out/` next to `episode.json` as `upload.txt`, and append to `episodes/LOG.md`:
     `| NN | YYYY-MM-DD | <category> | <format> | short | <hook clip or -> | <react>+<close or -> | <topic> | <title> |`.
   - `git add episodes topics && git commit -m "Ep NN: <topic> (script)"` (skip if nothing changed).
   - `python3 engine/publish_github.py episodes/<folder> --slot Daily`
     It copies the video into `videos/YYYY-MM/`, opens the episode's Issue, rebuilds `TRACKER.md` / `TRACKER.csv`, commits and pushes.
     Put the Issue link it prints in your message. Safe to re-run if it fails.

10. **YouTube**: nothing to do. The uploader workflow picks it up after your push and comments on the Issue with the link and go-live time.

11. **If the owner sends a one-off recording** for an episode: save it as `episodes/<folder>/hook.<ext>` (never commit it), re-render
   (it is cleaned and disguised automatically), send the new mp4, then re-run `publish_github.py`. If the old version isn't live yet,
   the uploader keeps it private and posts the new one.
