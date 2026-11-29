# Website setup (indiainnumbers.org)

The site is built from the episodes by `engine/build_site.py` and deployed by `.github/workflows/site.yml` to Cloudflare Pages.
Each public episode with an `article.md` becomes a page at `/facts/<slug>/`. One-time setup:

1. **Cloudflare API token**: Cloudflare dashboard → profile icon (top right) → *My Profile* → *API Tokens* → *Create Token* →
   *Create Custom Token*. Name it `github-pages-deploy`. Permissions: **Account · Cloudflare Pages · Edit**. Account resources:
   your account. *Continue to summary* → *Create Token*. Copy the token (it's shown once).
2. **Account ID**: Cloudflare dashboard → *Account home* → the three-dot menu next to your account → *Copy account ID*
   (it's also the long code in the dashboard address bar).
3. **GitHub secrets**: this repo → *Settings* → *Secrets and variables* → *Actions* → *New repository secret*, twice:
   `CLOUDFLARE_API_TOKEN` (step 1) and `CLOUDFLARE_ACCOUNT_ID` (step 2).
4. **First deploy**: this repo → *Actions* → *Website* → *Run workflow*. When it's green, the site is live at `indiainnumbers.pages.dev`.
5. **Connect the domain**: Cloudflare → *Workers & Pages* → `indiainnumbers` → *Custom domains* → *Set up a custom domain* →
   `indiainnumbers.org` → *Activate*. Repeat for `www.indiainnumbers.org`.
6. **Contact email** (free): Cloudflare → `indiainnumbers.org` → *Email* → *Email Routing* → enable → create the address
   `hello@indiainnumbers.org` forwarding to the channel's Gmail, and confirm the verification email.
7. **Google Search Console**: search.google.com/search-console → *Add property* → *Domain* → `indiainnumbers.org` → verify
   (Cloudflare can add the DNS record for you) → *Sitemaps* → submit `https://indiainnumbers.org/sitemap.xml`.

After that nothing is manual: every daily run writes the article, and the site updates within 4 hours of the video going public.
