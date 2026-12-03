# FACTS — write one daily "India in Numbers" facts article for indiainnumbers.org

One research article a day answering a question about **India** with real, sourced numbers. No video. It is published at
`indiainnumbers.org/facts/<slug>/` (next to the articles that come with the YouTube videos) within minutes of your push
(`.github/workflows/site.yml`). Tech topics belong to TECH.md, not here.

1. **Setup**: clone this repo as RUNBOOK step 1 says (no voice bank needed), set the git identity, `pip install markdown`.
2. **Pick the topic** (first: if `facts/` already has a folder dated today in IST, stop here, change nothing and send no message)
   - Go wide, like the channel: transport, money and prices, nature and wildlife, space and science, energy, food, tourism, sports,
     cities, geography, culture, education, records, India vs the world, everyday India. Fresh official data this week
     (PIB, ministries, RBI, MoSPI, IMD, ISRO, NPCI, data.gov.in, Census/SRS, World Bank, UN) makes the best article.
   - Exam-friendly is a plus: numbers an aspirant for UPSC, SSC, banking or railway exams would want to know.
   - It must have at least **5 solid numbers** from named, linkable sources (official first, else reputable media quoting them).
   - Phrase it as a **question people search**: "How much milk does India produce?", "How many airports does India have in 2026?".
   - Never repeat a slug or question already in `facts/`, in `episodes/LOG.md` (the video topics) or in `topics/` plans for this
     week. Use a different category from the last 3 posts in `facts/` and from today's Short in `episodes/LOG.md`.
   - Check the meaning, not just the wording: run `ls facts episodes` and `grep -ril "<main keyword>" facts episodes` (for
     example "tourist", "forest", "railway"). If an existing article already answers the same question, pick another topic.
     Two pages answering one question compete with each other on Google. If a new article deliberately replaces an older one,
     add `"supersedes": "<old slug>"` to post.json: the site then drops the old page, moves its video to the new one and
     redirects the old address (301).
   - Off-limits as in RUNBOOK step 2. No investment or health advice.
3. **Research** as RUNBOOK step 4: cross-check key numbers, use the latest figures and say the year; when sources disagree, say so
   and show both. Compute derived numbers in Python and label them as calculated.
   **Rupees first**, as TECH.md step 3 says (₹ with lakh/crore; a US$ figure gets its ₹ equivalent in brackets and one italic line at
   the end naming the rate). Metric units.
4. **Write** `facts/YYYY-MM-DD_<slug>/` (today's IST date):
   - `article.md`: 400–700 words, plain neutral writing (no host voices, jokes, emojis or hype words). First paragraph answers the
     question directly in 2–3 sentences with the headline number and its year (Google shows it as the summary). Then 3–5 `## `
     sections: how big, how it changed over time, how India compares (states or other countries), why, and what it means for an
     ordinary Indian. Name the source next to each number in the text; a small markdown table is fine.
   - `post.json`: `{"slug": "<lowercase-hyphens, unique across facts/, tech/ and episodes/>", "title": "<the question>",
     "date": "YYYY-MM-DD", "category": "<one of: transport digital geography everyday nature space energy food tourism sports
     cities prices culture world education records>", "topic": "<one word>", "charts": [3–5 visuals],
     "sources": [{"name": "...", "url": "..."}], "photos": [...]}`. Charts use the SCHEMA.md visual types `bars` (positive values
     only), `vs`, `bigstat`, `fact`; give each a `title` and a `subtitle` naming the source.
     Use `tech/2026-11-29_india-smartphone-slump/` as the template for the shape (with `category` added).
     The category decides which free exam-prep set the quiz feeds (`PREP_TOPICS` in engine/build_site.py).
   - **Quiz, extras and topic photos**: exactly as TECH.md step 4 (10 questions in `quiz.json`, answers spread evenly across A–D;
     optional `flow`, `hero`, `videos`, `image`; always 3 `photos` queries, then about 2 minutes after your push `git pull`,
     **look at** `site/photos/<slug>/*.jpg` and fix any off-topic photo as TECH.md says).
5. **Check**: `python3 engine/build_site.py` must count the post among the fact articles; open `_site/facts/<slug>/index.html`
   and read it once for wrong numbers.
6. **Publish**: `git add facts && git commit -m "Facts: <title>" && git push` (pull --rebase first if the push is refused).
7. **Tell the owner** (SendUserMessage, status proactive), short: the title, the link `https://indiainnumbers.org/facts/<slug>/`,
   and the 3 headline numbers. If blocked (no solid data, failed push), send a short message saying what happened.
   Never write the owner's name in this repo; never post anywhere else.
