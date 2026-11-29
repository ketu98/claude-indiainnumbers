# TECH — write one "Tech in Numbers" article for indiainnumbers.org

One research article a day on a hot tech topic, told through **Indian data**. No video. It is published at
`indiainnumbers.org/tech/<slug>/` within minutes of your push (`.github/workflows/site.yml`).

1. **Setup**: clone this repo as RUNBOOK step 1 says (no voice bank needed), set the git identity, `pip install markdown`.
2. **Pick the topic** (first: if `tech/` already has a folder dated today in IST, stop here, change nothing and send no message)
   - What is the tech story in India **this week**? WebSearch for fresh reports and official releases: smartphone and PC
     shipments (IDC, Counterpoint, Omdia), TRAI subscriber and 5G data, AI adoption and launches, startup funding (Tracxn, Inc42
     data), semiconductors and electronics manufacturing (MeitY, PIB), EVs (Vahan, SMEV), data centres, satellite internet,
     cybersecurity incidents (CERT-In), app downloads, gaming, space tech.
   - It must have an **India-data angle** with at least **5 solid numbers** from named, linkable sources (official or a research firm first).
   - Phrase it as a **question people search**: "Why are Indians buying fewer smartphones in 2026?", "How many Indians use AI tools?".
   - Never repeat a slug or question already in `tech/`. Vary the subject from the last 3 posts (`ls tech/`).
   - Off-limits as in RUNBOOK step 2. No stock tips, no "buy this" advice. Company and product names are fine as facts.
3. **Research** as RUNBOOK step 4: cross-check key numbers, and when trackers disagree **say so and show both** (that is useful
   analysis, not a problem). Compute derived numbers in Python and label them as calculated.
   **Rupees first**: readers are Indian. Prefer official ₹ figures when a source gives them; when a source gives US$, show the ₹ equivalent in brackets ("$29.4 billion (about ₹2.7 lakh crore)"), using lakh/crore, at the latest RBI/market rate, and add one italic line at the end saying which rate was used. Dollars alone are fine only for global comparisons.
4. **Write** `tech/YYYY-MM-DD_<slug>/` (today's IST date):
   - `article.md`: 450–800 words, plain neutral writing. First paragraph answers the question directly in 2–3 sentences with the
     headline number and its date. Then 4–6 `## ` sections: how big, why, who is winning/losing, what's next, what it means for an
     ordinary Indian. Name the source next to each number in the text. No emojis, no hype words.
   - `post.json`: `{"slug": "<lowercase-hyphens, unique>", "title": "<the question>", "date": "YYYY-MM-DD", "topic": "<one word>",
     "charts": [3–5 visuals], "sources": [{"name": "...", "url": "..."}]}`. Charts use the SCHEMA.md visual types
     `bars` (positive values only), `vs`, `bigstat`, `fact`; give each a `title` and a `subtitle` naming the source.
     Use `tech/2026-11-29_india-smartphone-slump/` as the template.
   - **Quiz and extras** (same folder; `flow`, `hero`, `videos`, `image` can go straight into post.json): `quiz.json` with **10** multiple-choice questions on the article's numbers and context (each answerable from the article),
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
5. **Check**: `python3 engine/build_site.py` must list the post; open `_site/tech/<slug>/index.html` and read it once for wrong numbers.
6. **Publish**: `git add tech && git commit -m "Tech: <title>" && git push` (pull --rebase first if the push is refused).
7. **Tell the owner** (SendUserMessage, status proactive), short: the title, the link `https://indiainnumbers.org/tech/<slug>/`,
   and the 3 headline numbers. If blocked (no solid data, failed push), send a short message saying what happened.
   Never write the owner's name in this repo; never post anywhere else.
