from news.extractor import extract_from_html


def test_extract_json_ld_and_paragraphs() -> None:
    html = """
    <html>
      <head>
        <title>Fallback Title</title>
        <script type="application/ld+json">
          {"headline": "JSON-LD Headline", "datePublished": "2026-12-30T09:00:00Z", "publisher": {"name": "Daily News"}}
        </script>
      </head>
      <body>
        <nav>Navigation links</nav>
        <p>This is the first real paragraph of the news article with enough length.</p>
        <p>This is the second real paragraph of the news article with more details.</p>
        <footer>Copyright 2026</footer>
      </body>
    </html>
    """
    res = extract_from_html(html)
    assert res.status == "extracted"
    assert res.headline == "JSON-LD Headline"
    assert res.published_at_raw == "2026-12-30T09:00:00Z"
    assert res.source_name == "Daily News"
    assert "Navigation links" not in (res.full_text or "")
    assert "Copyright 2026" not in (res.full_text or "")


def test_extract_paywall_detected() -> None:
    html = "<html><head><meta property='og:title' content='Paid Story'></head><body><p>Subscribe to continue reading this exclusive article.</p></body></html>"
    res = extract_from_html(html)
    assert res.status == "paywalled"
    assert res.full_text is None
    assert res.headline == "Paid Story"


def test_extract_empty_html() -> None:
    res = extract_from_html("   ")
    assert res.status == "unavailable"
    assert res.full_text is None
