import pytest
from unittest.mock import patch
from kf.fetcher import fetch_static, fetch, _needs_playwright


def test_fetch_static_returns_html(requests_mock):
    requests_mock.get("https://example.com/page", text="<html><body><p>Hello world content here to read.</p></body></html>")
    html, final_url = fetch_static("https://example.com/page", timeout=10)
    assert "Hello world" in html
    assert final_url == "https://example.com/page"


def test_fetch_static_follows_redirect(requests_mock):
    requests_mock.get(
        "https://example.com/old",
        status_code=301,
        headers={"Location": "https://example.com/new"},
    )
    requests_mock.get("https://example.com/new", text="<html><body><p>New page content here.</p></body></html>")
    html, final_url = fetch_static("https://example.com/old", timeout=10)
    assert final_url == "https://example.com/new"


def test_needs_playwright_detects_spa():
    sparse_html = "<html><body><div id='root'></div></body></html>"
    assert _needs_playwright(sparse_html) is True


def test_needs_playwright_ok_for_rich_html():
    rich_html = "<html><body>" + "<p>content</p>" * 50 + "</body></html>"
    assert _needs_playwright(rich_html) is False


def test_fetch_falls_back_to_playwright_on_spa(requests_mock):
    requests_mock.get("https://spa.example.com", text="<html><body><div id='root'></div></body></html>")
    with patch("kf.fetcher.fetch_playwright") as mock_pw:
        mock_pw.return_value = ("<html><body><p>Full content loaded by JS.</p></body></html>", "https://spa.example.com")
        html, final_url, method = fetch("https://spa.example.com", timeout=10)
    assert method == "playwright"
    assert "Full content" in html


def test_fetch_returns_static_for_rich_page(requests_mock):
    rich = "<html><body>" + "<p>content</p>" * 60 + "</body></html>"
    requests_mock.get("https://example.com/rich", text=rich)
    html, final_url, method = fetch("https://example.com/rich", timeout=10)
    assert method == "static"
    assert final_url == "https://example.com/rich"
