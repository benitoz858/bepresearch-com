# bepresearch.com

Static site for www.bepresearch.com. Cloudflare Pages.

## Structure

```
public/
├── index.html            ← landing
├── valuation/index.html  ← /valuation — live NVDA vs SOX chart
└── _headers              ← CF Pages headers
wrangler.toml             ← CF Pages config
```

## Deploy — first time

Two options.

### Option 1 — git + Cloudflare Pages dashboard (recommended)

```bash
cd ~/bepresearch-com
git init && git add -A && git commit -m "Initial bepresearch.com static site"
gh repo create bepresearch-com --public --source=. --push
```

Then in Cloudflare dashboard → Workers & Pages → Create → Pages → Connect to Git:
- Repo: `bepresearch-com`
- Build command: (empty)
- Build output: `public`
- Bind custom domain: `www.bepresearch.com` and `bepresearch.com`

### Option 2 — wrangler direct upload

```bash
cd ~/bepresearch-com
npx wrangler pages deploy public --project-name=bepresearch-com
```

## Live data dependency

The `/valuation` page expects two assets on R2 bound to `charts.bepresearch.com`:

- `https://charts.bepresearch.com/charts/nvda_relative_valuation.png`
- `https://charts.bepresearch.com/charts/nvda_relative_valuation.json`

These are produced by the daily GitHub Action in the `bep-research` repo
(`.github/workflows/daily-nvda-chart.yml`) — runs Mon–Fri at 21:30 UTC and
uploads to the R2 bucket. Configure the R2 bucket and bind the custom
domain in Cloudflare → R2 → bucket → Settings → Custom Domains.

## Local preview

```bash
cd ~/bepresearch-com
npx wrangler pages dev public
```
