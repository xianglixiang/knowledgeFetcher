import requests
from playwright.sync_api import sync_playwright

_SPA_MARKERS = ["id='root'", 'id="root"', "id='app'", 'id="app"', "__NEXT_DATA__", "ng-version"]
_MIN_CONTENT_LENGTH = 500


def _needs_playwright(html: str) -> bool:
    """Return True if html looks like an SPA shell with little real content."""
    if len(html) < _MIN_CONTENT_LENGTH:
        return True
    return any(marker in html for marker in _SPA_MARKERS)


def fetch_static(url: str, timeout: int = 10) -> tuple[str, str]:
    """Fetch URL with requests. Returns (html, final_url)."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; KnowledgeFetcher/0.1; "
            "+https://github.com/user/knowledgeFetcher)"
        )
    }
    resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
    resp.raise_for_status()
    return resp.text, resp.url


def fetch_playwright(url: str, timeout: int = 10) -> tuple[str, str]:
    """Fetch URL using Playwright headless Chromium. Returns (html, final_url)."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.goto(url, timeout=timeout * 1000, wait_until="networkidle")
            html = page.content()
            final_url = page.url
        finally:
            browser.close()
    return html, final_url


def fetch(url: str, timeout: int = 10) -> tuple[str, str, str]:
    """Fetch URL, falling back to Playwright if static fetch yields sparse content.
    Returns (html, final_url, method) where method is 'static' or 'playwright'.
    """
    html, final_url = fetch_static(url, timeout=timeout)
    if _needs_playwright(html):
        html, final_url = fetch_playwright(url, timeout=timeout)
        return html, final_url, "playwright"
    return html, final_url, "static"
