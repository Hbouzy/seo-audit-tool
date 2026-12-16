"""Smoke tests for the SEO Audit Tool.

Run with:  pytest -q
"""
import app as seo_app

SAMPLE_HTML = """
<html>
  <head>
    <title>A Well Sized Page Title For Testing SEO</title>
    <meta name="description" content="This is a sample meta description written to sit inside the recommended length range for search results pages.">
  </head>
  <body>
    <h1>Main Heading</h1>
    <p>""" + (" ".join(["content"] * 320)) + """</p>
    <img src="/a.png" alt="A described image">
    <img src="/b.png">
    <a href="/about">About</a>
    <a href="https://external.example.com/page">External</a>
  </body>
</html>
"""


def test_analyze_seo_extracts_expected_signals():
    results = seo_app.analyze_seo(SAMPLE_HTML, "https://example.com/")
    assert results["title"]["exists"] is True
    assert results["meta_description"]["exists"] is True
    assert results["h1_tags"]["count"] == 1
    assert results["body"]["word_count"] > 300
    assert results["images"]["total"] == 2
    assert results["images"]["without_alt"] == 1
    assert results["internal_links"]["count"] == 1


def test_seo_score_is_within_range():
    results = seo_app.analyze_seo(SAMPLE_HTML, "https://example.com/")
    score = seo_app.calculate_seo_score(results)
    assert 0 <= score <= 100
    assert score >= 80  # the sample page is deliberately well optimised


def test_extract_keywords_returns_ranked_terms():
    keywords = seo_app.extract_keywords(SAMPLE_HTML)
    assert keywords
    assert keywords[0][0] == "content"


def test_validate_url():
    assert seo_app.validate_url("https://example.com") is True
    assert seo_app.validate_url("ftp://example.com") is False
    assert seo_app.validate_url("not a url") is False


def test_audit_endpoint_with_stubbed_fetch(monkeypatch):
    monkeypatch.setattr(seo_app, "fetch_webpage", lambda url: SAMPLE_HTML)
    monkeypatch.setattr(
        seo_app,
        "run_lighthouse",
        lambda url: {"performance": None, "accessibility": None,
                     "best_practices": None, "status": "Lighthouse not installed"},
    )
    client = seo_app.app.test_client()
    response = client.post("/audit", json={"url": "example.com"})
    assert response.status_code == 200
    data = response.get_json()
    assert data["url"] == "https://example.com"
    assert data["seo_score"] >= 80
    assert data["seo"]["h1_tags"]["count"] == 1


def test_audit_endpoint_rejects_empty_url():
    client = seo_app.app.test_client()
    response = client.post("/audit", json={"url": ""})
    assert response.status_code == 400


def test_pdf_download_after_audit(monkeypatch):
    monkeypatch.setattr(seo_app, "fetch_webpage", lambda url: SAMPLE_HTML)
    monkeypatch.setattr(
        seo_app,
        "run_lighthouse",
        lambda url: {"performance": None, "accessibility": None,
                     "best_practices": None, "status": "Lighthouse not installed"},
    )
    client = seo_app.app.test_client()
    assert client.post("/audit", json={"url": "https://example.com"}).status_code == 200
    pdf = client.get("/download-pdf")
    assert pdf.status_code == 200
    assert pdf.data.startswith(b"%PDF")
