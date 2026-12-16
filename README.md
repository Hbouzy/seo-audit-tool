# SEO Audit Tool

A web application that audits any web page for on-page SEO health and produces a downloadable PDF report. Enter a URL and the tool fetches the page, analyses its SEO signals, calculates an overall score out of 100, extracts the page's top keywords, and — when the Google Lighthouse CLI is available — adds performance, accessibility and best-practices scores.

Built by **Hamza Bouzyane**.

## Live demo

**Try it:** https://seo-audit-tool-qxxg.onrender.com

> Hosted on a free tier, so the first load after a quiet spell can take ~30–50 seconds while the service wakes up. Lighthouse scores are not available on the hosted demo (no Lighthouse CLI there) — run it locally to see those.

![SEO Audit Tool results](docs/screenshot.png)

## Features

- **On-page SEO analysis** — title tag, meta description, H1 structure, body word count, image alt-text coverage and internal-link count, each with a status flag
- **Overall SEO score (0–100)** — weighted scoring across six checks (see the rubric below)
- **Keyword extraction** — top 10 keywords by frequency, with common stop words filtered out
- **Lighthouse metrics (optional)** — performance, accessibility and best-practices scores via the Google Lighthouse CLI; the app degrades gracefully when Lighthouse is not installed
- **PDF report export** — one-click downloadable report (score, analysis table, keywords, Lighthouse metrics) generated with ReportLab
- **JSON API** — the audit endpoint returns structured JSON, so the analyser can be reused by other tools

## How the score is calculated

| Check | Points | Full marks when |
| --- | ---: | --- |
| Title tag | 15 | Present and 30–60 characters |
| Meta description | 15 | Present and 120–160 characters |
| H1 tags | 15 | Exactly one H1 |
| Body content | 15 | More than 300 words |
| Image alt text | 20 | Every image has alt text (scaled by coverage) |
| Internal links | 20 | At least one internal link |

Partial credit is awarded for checks that pass with recommendations (for example, a title that exists but is outside the ideal length).

## Tech stack

- **Backend:** Python, Flask
- **Parsing:** Requests + Beautiful Soup
- **PDF generation:** ReportLab
- **Performance metrics:** Google Lighthouse CLI (optional)
- **Frontend:** HTML, CSS, vanilla JavaScript
- **Tests:** pytest
- **Deployment:** Gunicorn-ready (`Procfile` included)

## Quick start

```bash
git clone https://github.com/Hbouzy/seo-audit-tool.git
cd seo-audit-tool
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000, enter a URL such as `example.com`, and click **Run Audit**. Use **Download PDF Report** to save the results.

### Optional: enable Lighthouse metrics

```bash
npm install -g lighthouse
```

The app finds the `lighthouse` command automatically, or you can point it at a specific binary with the `LIGHTHOUSE_PATH` environment variable. Without Lighthouse, audits still run and the page-speed section simply reports that metrics are unavailable.

## API

### `POST /audit`

```bash
curl -X POST http://127.0.0.1:5000/audit \
  -H 'Content-Type: application/json' \
  -d '{"url": "https://example.com"}'
```

Response (abridged):

```json
{
  "url": "https://example.com",
  "seo_score": 88,
  "seo": {
    "title": {"exists": true, "content": "Example Domain", "length": 14, "status": "Check recommended"},
    "meta_description": {"exists": false, "content": "Missing", "length": 0, "status": "Check recommended"},
    "h1_tags": {"count": 1, "total_words": 2, "status": "OK"},
    "body": {"word_count": 120, "status": "Content is short"},
    "images": {"total": 2, "with_alt": 2, "without_alt": 0, "status": "OK"},
    "internal_links": {"count": 2, "status": "OK"}
  },
  "keywords": [["example", 12], ["domain", 9]],
  "lighthouse": {"performance": null, "accessibility": null, "best_practices": null, "status": "Lighthouse not installed"}
}
```

### `GET /download-pdf`

Downloads a PDF of the most recent audit.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

The suite covers the SEO analyser, scoring, keyword extraction, URL validation, the `/audit` endpoint and PDF generation.

## Project structure

```
seo-audit-tool/
├── app.py                  # Flask app: routes, SEO analysis, scoring, PDF export
├── templates/
│   └── index.html          # Single-page UI
├── static/
│   ├── script.js           # Front-end logic (fetch API, results rendering)
│   └── style.css           # Styling
├── tests/
│   └── test_app.py         # pytest suite
├── docs/
│   └── screenshot.png      # Live demo screenshot used above
├── lighthouse-reports/     # Generated Lighthouse/report data (git-ignored)
├── render.yaml             # Render deployment config (live demo)
├── requirements.txt
├── requirements-dev.txt
├── Procfile                # Gunicorn start command for deployment
└── LICENSE
```

## Deployment

The app reads `HOST`, `PORT` and `FLASK_DEBUG` from the environment and ships with a `Procfile`, so it deploys as-is to platforms such as Render, Railway or Heroku:

```bash
gunicorn app:app
```

## Roadmap

- Multi-page (site-wide) crawling with a sitemap-aware link graph
- Additional checks: canonical tags, Open Graph tags, heading hierarchy, structured data
- Per-user report history instead of a single stored report
- Configurable scoring weights

## Licence

MIT — see [LICENSE](LICENSE).
