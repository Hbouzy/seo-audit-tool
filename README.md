# SEO Audit Tool

A small web app that audits a web page for basic SEO signals. Enter a URL and it reports:

- Page title
- Meta description
- H1 headings
- Word count
- Images missing alt text

Built with Python, Flask, Requests and Beautiful Soup.

## Run it locally

```bash
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser, enter a URL, and run the audit.

## Project structure

- `app.py` — Flask app and audit logic
- `templates/` — HTML pages (index, results, error)
- `static/style.css` — styling
- `requirements.txt` — Python dependencies
