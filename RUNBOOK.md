# RUNBOOK — make one India in Numbers Short

You are making ONE new episode of **India in Numbers** (YouTube @IndiaInNumbersPanel): an 18–24 second vertical Short where three
animated hosts answer one question about India with real, sourced data, opened and closed by **SIGMA (Σ)**, the channel's anonymous narrator.
One Short is made per day. For the weekly long-form video, follow **LONGFORM.md** instead.
After you publish to GitHub (step 9), the YouTube uploader workflow posts the episode automatically: it checks it, uploads it as private and
schedules it to go public at 8:30 AM IST (`short_slots` in `channel/youtube.json`; it must be pushed by about 5:30 AM IST to make the same day's slot). **You (Claude) never upload or post anything yourself.** Your title, description and hashtags go straight to YouTube.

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

2. **Pick the topic** (go wide: space, nature, sports, food, energy, money facts, culture, cities, transport, digital, tourism, education, geography, records…)
   - **Pick what people feel in daily life.** Prefer topics a viewer touches themselves (prices, chai, trains, traffic, phones, cricket,
     cities, food, weather, jobs) over institutional counts (how many X an agency has done). If the topic is institutional, find the
     everyday angle ("your phone's maps run on these satellites") and lead with that.
   - **Owner's ideas first**: open Issues labelled `idea` (`gh api "repos/ketu98/claude-indiainnumbers/issues?labels=idea&state=open"`).
     Skip ones marked "Long-form" (those are for LONGFORM.md) and ones whose "Make it on" date is in the future; if one is dated today, do that one,
     else the oldest. Follow its question, format and angle: the owner's angle and lines are the heart of the episode (keep the facts sourced;
     if a number they gave can't be verified, use the verified figure and say so in your message). Then comment on the idea Issue with the
     episode Issue link and close it.
   - Then `topics/requests.md`: if the owner left a request, do the top one and delete it from the list.
   - Otherwise **today's planned question**: the `q` line in `channel/sigma_script.json` whose date is today (IST). That question is the
     hook, word for word, with its clip id (`"clip": "qNN"`) if it's in the voice bank; if not recorded yet (or SIGMA is paused), it is the topic, but VEDA opens with a tension statement (step 5), not the question.
     If the research can't find 3 solid numbers for it, pick another topic and say so in your message.
   - No plan for today? An older planned `q` question not yet in the LOG `Q` column (recorded ones first).
   - Else pick from `topics/backlog.md`, or a timely angle (fresh official data this week).
   - Never repeat a topic in `episodes/LOG.md`, and don't use the same category as either of the last 2 episodes.
   - **Off-limits**: religion, caste, communities, politics, elections, parties or politicians, crime by group, health or medical advice,
     personal finance or investment advice, disasters or death tolls, anything that ranks people or states as "worse" in a demeaning way.
     Factual brand and company mentions are fine.

3. **Pick the format**: not the same as either of the last 2 episodes (`Format` column in `episodes/LOG.md`). Set `"format"` in episode.json.
   | format | header label | shape |
   |---|---|---|
   | `classic` | THE PANEL | question → 3 numbers → verdict |
   | `myth` | MYTH OR FACT? | a popular belief as the question; the data reveals MYTH or FACT (big `fact` card) |
   | `versus` | INDIA VS THE WORLD | India against other countries (`bars` or `vs`) |
   | `then-now` | THEN VS NOW | 10–25 years ago vs today (`vs`), and what changed |
   | `ranking` | THE RANKING | a top-5 of cities/states/things, never a "worst" ranking of people |
   | `guess` | GUESS THE NUMBER | the hook itself invites the guess ("Guess before it lands."), the next line reveals it. Never spend a whole line asking for a guess |
   | `viewer` | YOU ASKED | answers a viewer question from `topics/requests.md` (say "a viewer asked", never their name) |
   | `tracker` | THE TRACKER | this month's official figure vs last month/last year (UPI, car sales, flights…) |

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
   - **The first 2 seconds decide everything.** On Shorts, YouTube only pushes a video to more people when most viewers
     "stay to watch" instead of swiping (aim for 60–70%+; our first 7 Shorts sat at ~40%: a first frame that didn't say what the
     number was, a hook that just repeated it, and 30+ s length). So:
     - **`hook.stat` (required)**: the episode's most surprising number, ≤ 14 characters (`"1,411 → 3,682"`, `"9,500/sec"`,
       `"₹1 lakh cr/day"`), plus `hook.stat_label` (≤ 40 chars). It is on screen, full size, from the
       very first frame. **The frame must make sense with the sound off in 1 second**: the stat carries its unit
       (`"104 satellites"`, not `"104 at once"`) and the label says plainly what it is, in viewer words, with the year
       (`"on ONE Indian rocket · 2017"`). A stranger must know what the number counts without hearing anything.
     - **Hook line**: with a SIGMA question: `"hook": {"text": "<the clip's exact text>", "clip": "qNN", "stat": ..., "stat_label": ...}`.
       No `intro` clip on Shorts (it delays the question by ~2 s). Without a SIGMA clip, VEDA says a **tension statement**
       of 8 words or fewer, not a plain question: a surprise, a contradiction or an open loop
       ("India's tigers almost tripled. Here's the catch.", "This number beats every country on Earth.").
       **The hook must not just read out the stat on screen**: it adds tension the screen doesn't (a contradiction, a
       "but", a dare to guess), and it is spoken in under 2.5 s.
     - **No intro beat**: set `"welcome": false` (the engine skips it on Shorts anyway). The first host line comes straight after
       the hook and pays it off at once.
   - Then **3 host lines + the `cta`** (4 lines total). Each `say` about 14 words max (the `cta` about 12), each `cap` about 12 words max.
     The first host line lands the answer within 4 s of the start.
     Every line adds something new: a twist ("but…"), a comparison, a "so what". Cut any line that only repeats.
   - **The `cta` line asks for support in one quick, warm beat**: the comment question, then 3–7 words of nudge, different every day
     and matching the topic, e.g. "…Tell us below, and follow for tomorrow's number!", "…Like it if that surprised you!",
     "…Share this with your chai buddy!". Never pushy, never more than one sentence of it. (LIKE · SHARE · SUBSCRIBE pills appear on
     screen automatically on the closing card and the Last Word.) Optional `"follow_line"` changes the small text under SIGMA's Last Word
     (default "A new question every day. Follow along!").
   - **The Last Word**: `"last_word": {"react": "rNN", "close": "sNN"}`, using clips that exist in the bank (`voice_bank.py status`;
     each clip's tone is in `bank.json`). Pick the reaction whose tone fits the result (`wow` surprising · `ouch` a bad number ·
     `proud` India does well · `fun` only if it truly matches what happened in this script · `calm` neutral). Avoid the react/close
     used in the last 2 episodes when there's a choice (see LOG). Total length target: 18–24 s including the Last Word, never over 26 s (shorter Shorts are watched to the end and replayed more).
   - Use a different visual type on consecutive lines. Give every number a visual.
   - Spell out years and big numbers in `say` ("twenty twenty-six", "seven hundred and forty one crore"); use digits in `cap`.
   - Title: ≤ 70 chars, punchy, at most 1 emoji, with the main search words (e.g. "UPI", "Indian Railways", "tigers") in the first 40 chars.
     Description: 2–3 sentences with the key numbers, ending with a question for comments. Fill `sources` with every source used.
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
   (it prints line start times) plus `0` (the very first frame: the `stat` must be big and readable there), one in the hook and one in the Last Word.
   Open `work/preview.jpg`: text fits, nothing overlaps, the total (`T_END`) is 18–24 s (trim words if not),
   numbers are right, the header shows the format. If it printed "note: ... not in the voice bank", fix the clip id or drop it.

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
