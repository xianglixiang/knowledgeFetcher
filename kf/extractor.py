import re
from urllib.parse import urlparse
from readability import Document
from markdownify import markdownify as md


def _is_github_repo_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.netloc != "github.com":
        return False
    parts = parsed.path.strip("/").split("/")
    if len(parts) < 2:
        return False
    # Only repo root or tree/blob/raw paths, not issues/pulls/actions
    excluded = {"issues", "pull", "pulls", "actions", "discussions", "releases", "commit", "compare"}
    if len(parts) == 2:
        return True
    return parts[2] not in excluded


def _is_wikipedia_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.netloc.endswith("wikipedia.org") and "/wiki/" in parsed.path


def _clean_markdown(text: str) -> str:
    # Collapse 3+ blank lines to 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract(html: str, url: str) -> tuple[str, str]:
    """Extract main content from HTML. Returns (title, markdown).
    Raises ValueError if html is empty or readability finds no content.
    """
    if not html or not html.strip():
        raise ValueError(f"Empty HTML for URL: {url}")
    doc = Document(html)
    title = doc.title() or ""
    # readability gives us cleaned HTML of the main content
    content_html = doc.summary(html_partial=True)
    if not content_html or not content_html.strip():
        raise ValueError(f"readability produced no content for URL: {url}")
    markdown = md(content_html, heading_style="ATX", bullets="-", code_language="")
    markdown = _clean_markdown(markdown)
    return title, markdown
