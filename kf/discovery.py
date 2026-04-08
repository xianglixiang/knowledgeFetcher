from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

_STATIC_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico",
    ".css", ".js", ".woff", ".woff2", ".ttf", ".eot",
    ".pdf", ".zip", ".tar", ".gz", ".mp4", ".mp3",
}

_SOCIAL_DOMAINS = {
    "twitter.com", "x.com", "facebook.com", "instagram.com",
    "linkedin.com", "youtube.com", "tiktok.com", "pinterest.com",
    "reddit.com",
}


def _is_content_url(url: str) -> bool:
    """Return True if the URL looks like a content page (not a static asset or social)."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    path = parsed.path.lower()
    last_segment = path.split("/")[-1]
    ext = "." + last_segment.rsplit(".", 1)[-1] if "." in last_segment else ""
    if ext in _STATIC_EXTENSIONS:
        return False
    if parsed.netloc in _SOCIAL_DOMAINS:
        return False
    return True


def extract_links(html: str, base_url: str, current_depth: int, max_depth: int) -> list[str]:
    """Extract outbound content links from HTML. Returns empty list if at max_depth."""
    if current_depth >= max_depth:
        return []
    soup = BeautifulSoup(html, "lxml")
    links = []
    seen = set()
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        absolute = urljoin(base_url, href)
        # Strip fragment
        absolute = absolute.split("#")[0]
        if absolute in seen:
            continue
        seen.add(absolute)
        if _is_content_url(absolute):
            links.append(absolute)
    return links


def search_keyword(keyword: str, max_results: int = 10) -> list[str]:
    """Search DuckDuckGo for keyword, return list of result URLs."""
    from duckduckgo_search import DDGS
    urls = []
    with DDGS() as ddgs:
        for result in ddgs.text(keyword, max_results=max_results):
            if "href" in result:
                urls.append(result["href"])
    return urls
