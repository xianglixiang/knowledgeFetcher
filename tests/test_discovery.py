import pytest
from kf.discovery import extract_links, _is_content_url


SAMPLE_HTML = """
<html><body>
  <a href="https://blog.example.com/post-1">Blog Post 1</a>
  <a href="https://blog.example.com/post-2">Blog Post 2</a>
  <a href="https://example.com/image.png">Image</a>
  <a href="https://example.com/style.css">CSS</a>
  <a href="https://twitter.com/user">Twitter</a>
  <a href="/relative-page">Relative link</a>
  <a href="mailto:user@example.com">Email</a>
</body></html>
"""


def test_extract_links_returns_absolute_urls():
    links = extract_links(SAMPLE_HTML, base_url="https://example.com", current_depth=0, max_depth=1)
    assert "https://example.com/relative-page" in links


def test_extract_links_filters_images():
    links = extract_links(SAMPLE_HTML, base_url="https://example.com", current_depth=0, max_depth=1)
    assert not any(link.endswith(".png") for link in links)


def test_extract_links_filters_css():
    links = extract_links(SAMPLE_HTML, base_url="https://example.com", current_depth=0, max_depth=1)
    assert not any(link.endswith(".css") for link in links)


def test_extract_links_filters_social():
    links = extract_links(SAMPLE_HTML, base_url="https://example.com", current_depth=0, max_depth=1)
    assert not any("twitter.com" in link for link in links)


def test_extract_links_filters_mailto():
    links = extract_links(SAMPLE_HTML, base_url="https://example.com", current_depth=0, max_depth=1)
    assert not any(link.startswith("mailto:") for link in links)


def test_extract_links_respects_max_depth():
    links = extract_links(SAMPLE_HTML, base_url="https://example.com", current_depth=1, max_depth=1)
    assert links == []


def test_is_content_url_accepts_articles():
    assert _is_content_url("https://blog.example.com/post/my-article") is True


def test_is_content_url_rejects_static_assets():
    assert _is_content_url("https://example.com/image.jpg") is False
    assert _is_content_url("https://example.com/bundle.js") is False
    assert _is_content_url("https://example.com/font.woff2") is False


def test_is_content_url_accepts_versioned_path():
    # URL with version number in intermediate segment should not be filtered
    assert _is_content_url("https://example.com/v2.0/docs/articles") is True
