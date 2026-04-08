# KnowledgeFetcher Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a CLI + daemon tool that discovers and saves internet knowledge (web pages, blogs, GitHub pages, wikis) as local Markdown files with metadata headers.

**Architecture:** Single Python package (`kf`) backed by SQLite for URL queue management. CLI handles manual operations; APScheduler daemon handles scheduled fetching and keyword-driven discovery. Static HTTP fetch with Playwright fallback for JS-heavy pages.

**Tech Stack:** Python 3.11+, click, requests, playwright, readability-lxml, markdownify, APScheduler, beautifulsoup4, duckduckgo-search, tomllib (stdlib), sqlite3 (stdlib), pytest

---

## File Map

| File | Responsibility |
|------|---------------|
| `pyproject.toml` | Package definition and dependencies |
| `config.toml` | User-editable runtime configuration |
| `kf/__init__.py` | Package version |
| `kf/db.py` | SQLite schema init + all DB operations |
| `kf/fetcher.py` | HTTP fetch: static (requests) + Playwright fallback |
| `kf/extractor.py` | Content extraction (readability) + HTML→Markdown |
| `kf/storage.py` | Write knowledge files with metadata header |
| `kf/discovery.py` | Link extraction from HTML + DuckDuckGo keyword search |
| `kf/scheduler.py` | APScheduler daemon with PID file |
| `kf/cli.py` | Click CLI wiring all commands |
| `tests/test_db.py` | DB layer unit tests |
| `tests/test_extractor.py` | Extractor unit tests |
| `tests/test_storage.py` | Storage unit tests |
| `tests/test_discovery.py` | Discovery unit tests |
| `tests/test_fetcher.py` | Fetcher unit tests (mocked) |

---

### Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `config.toml`
- Create: `kf/__init__.py`
- Create: `kf/db.py` (stub)
- Create: `kf/fetcher.py` (stub)
- Create: `kf/extractor.py` (stub)
- Create: `kf/storage.py` (stub)
- Create: `kf/discovery.py` (stub)
- Create: `kf/scheduler.py` (stub)
- Create: `kf/cli.py` (stub)
- Create: `tests/__init__.py`

- [ ] **Step 1: Create `pyproject.toml`**

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.backends.legacy:build"

[project]
name = "knowledge-fetcher"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "click>=8.1",
    "requests>=2.31",
    "playwright>=1.40",
    "readability-lxml>=0.8",
    "markdownify>=0.11",
    "apscheduler>=3.10",
    "beautifulsoup4>=4.12",
    "duckduckgo-search>=4.0",
    "lxml>=4.9",
]

[project.optional-dependencies]
dev = ["pytest>=7.4", "pytest-mock>=3.12"]

[project.scripts]
kf = "kf.cli:cli"

[tool.setuptools.packages.find]
where = ["."]
include = ["kf*"]
```

- [ ] **Step 2: Create `config.toml`**

```toml
[fetch]
interval_minutes = 30
max_depth = 1
request_delay_seconds = 2
timeout_seconds = 10

[discovery]
search_interval_hours = 6
max_results_per_keyword = 10

[storage]
output_dir = "data/knowledge"
db_path = "data/kf.db"
```

- [ ] **Step 3: Create `kf/__init__.py`**

```python
__version__ = "0.1.0"
```

- [ ] **Step 4: Create stub files**

`kf/db.py`:
```python
# Database operations
```

`kf/fetcher.py`:
```python
# HTTP fetching
```

`kf/extractor.py`:
```python
# Content extraction
```

`kf/storage.py`:
```python
# File storage
```

`kf/discovery.py`:
```python
# Link + keyword discovery
```

`kf/scheduler.py`:
```python
# Background scheduler
```

`kf/cli.py`:
```python
# CLI entry point
```

`tests/__init__.py`:
```python
```

- [ ] **Step 5: Create data directories**

```bash
mkdir -p data/knowledge
```

- [ ] **Step 6: Initialize git and install**

```bash
cd /Users/lx/secbrain/knowledgeFetcher
git init
git add pyproject.toml config.toml kf/ tests/ data/.gitkeep
git commit -m "chore: initial project scaffold"
pip install -e ".[dev]"
```

- [ ] **Step 7: Install Playwright browsers**

```bash
playwright install chromium
```

---

### Task 2: Database Layer

**Files:**
- Implement: `kf/db.py`
- Create: `tests/test_db.py`

- [ ] **Step 1: Write failing tests**

`tests/test_db.py`:
```python
import pytest
import sqlite3
import tempfile
import os
from kf.db import init_db, add_url, get_pending, mark_status, increment_retry, add_keyword, get_keywords_due


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def test_init_db_creates_tables(db_path):
    conn = sqlite3.connect(db_path)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    conn.close()
    assert "urls" in tables
    assert "keywords" in tables


def test_add_url_inserts_pending(db_path):
    add_url(db_path, "https://example.com/article", source="manual", depth=0)
    rows = get_pending(db_path, limit=10)
    assert len(rows) == 1
    assert rows[0]["url"] == "https://example.com/article"
    assert rows[0]["status"] == "pending"


def test_add_url_deduplicates(db_path):
    add_url(db_path, "https://example.com/article", source="manual", depth=0)
    add_url(db_path, "https://example.com/article", source="manual", depth=0)
    rows = get_pending(db_path, limit=10)
    assert len(rows) == 1


def test_add_url_normalizes_utm(db_path):
    add_url(db_path, "https://example.com/article?utm_source=twitter&utm_medium=social", source="manual", depth=0)
    add_url(db_path, "https://example.com/article", source="manual", depth=0)
    rows = get_pending(db_path, limit=10)
    assert len(rows) == 1


def test_mark_status(db_path):
    add_url(db_path, "https://example.com/page", source="manual", depth=0)
    rows = get_pending(db_path, limit=10)
    url_id = rows[0]["id"]
    mark_status(db_path, url_id, "done")
    pending = get_pending(db_path, limit=10)
    assert len(pending) == 0


def test_increment_retry(db_path):
    add_url(db_path, "https://example.com/page", source="manual", depth=0)
    rows = get_pending(db_path, limit=10)
    url_id = rows[0]["id"]
    increment_retry(db_path, url_id)
    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT retry_count FROM urls WHERE id=?", (url_id,)).fetchone()
    conn.close()
    assert row[0] == 1


def test_add_keyword(db_path):
    add_keyword(db_path, "python async")
    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT keyword FROM keywords").fetchone()
    conn.close()
    assert row[0] == "python async"


def test_get_keywords_due_returns_unsearched(db_path):
    add_keyword(db_path, "python async")
    due = get_keywords_due(db_path, interval_hours=6)
    assert len(due) == 1
    assert due[0]["keyword"] == "python async"


def test_get_keywords_due_excludes_recent(db_path):
    from datetime import datetime, timezone, timedelta
    add_keyword(db_path, "python async")
    # Mark as searched 1 hour ago
    recent = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE keywords SET last_searched_at=?", (recent,))
    conn.commit()
    conn.close()
    due = get_keywords_due(db_path, interval_hours=6)
    assert len(due) == 0
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_db.py -v
```
Expected: ImportError or multiple FAILED

- [ ] **Step 3: Implement `kf/db.py`**

```python
import sqlite3
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse, urlencode, parse_qs, urlunparse
from typing import Any


def _normalize_url(url: str) -> str:
    """Strip UTM params, fragment, and trailing slash."""
    parsed = urlparse(url)
    utm_keys = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"}
    qs = {k: v for k, v in parse_qs(parsed.query).items() if k not in utm_keys}
    clean_query = urlencode({k: v[0] for k, v in qs.items()})
    normalized = urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path.rstrip("/"),
        parsed.params,
        clean_query,
        "",  # strip fragment
    ))
    return normalized


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE NOT NULL,
            url_normalized TEXT UNIQUE NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            source TEXT,
            depth INTEGER DEFAULT 0,
            retry_count INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            fetched_at TEXT
        );
        CREATE TABLE IF NOT EXISTS keywords (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL,
            last_searched_at TEXT
        );
    """)
    conn.commit()
    conn.close()


def add_url(db_path: str, url: str, source: str = "manual", depth: int = 0) -> None:
    normalized = _normalize_url(url)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT OR IGNORE INTO urls (url, url_normalized, source, depth, created_at) VALUES (?,?,?,?,?)",
        (url, normalized, source, depth, _now()),
    )
    conn.commit()
    conn.close()


def get_pending(db_path: str, limit: int = 50) -> list[dict[str, Any]]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM urls WHERE status='pending' ORDER BY created_at LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_status(db_path: str, url_id: int, status: str) -> None:
    conn = sqlite3.connect(db_path)
    fetched_at = _now() if status == "done" else None
    conn.execute(
        "UPDATE urls SET status=?, fetched_at=? WHERE id=?",
        (status, fetched_at, url_id),
    )
    conn.commit()
    conn.close()


def increment_retry(db_path: str, url_id: int) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE urls SET retry_count = retry_count + 1 WHERE id=?", (url_id,))
    conn.commit()
    conn.close()


def add_keyword(db_path: str, keyword: str) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT OR IGNORE INTO keywords (keyword, created_at) VALUES (?,?)",
        (keyword, _now()),
    )
    conn.commit()
    conn.close()


def get_keywords_due(db_path: str, interval_hours: int = 6) -> list[dict[str, Any]]:
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=interval_hours)).isoformat()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM keywords WHERE last_searched_at IS NULL OR last_searched_at < ?",
        (cutoff,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_keyword_searched(db_path: str, keyword_id: int) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE keywords SET last_searched_at=? WHERE id=?", (_now(), keyword_id))
    conn.commit()
    conn.close()


def get_stats(db_path: str) -> dict[str, int]:
    conn = sqlite3.connect(db_path)
    rows = conn.execute("SELECT status, COUNT(*) FROM urls GROUP BY status").fetchall()
    conn.close()
    return {row[0]: row[1] for row in rows}
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_db.py -v
```
Expected: All PASSED

- [ ] **Step 5: Commit**

```bash
git add kf/db.py tests/test_db.py
git commit -m "feat: implement database layer with URL queue and keyword tracking"
```

---

### Task 3: Fetcher

**Files:**
- Implement: `kf/fetcher.py`
- Create: `tests/test_fetcher.py`

- [ ] **Step 1: Write failing tests**

`tests/test_fetcher.py`:
```python
import pytest
from unittest.mock import patch, MagicMock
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
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_fetcher.py -v
```
Expected: ImportError or multiple FAILED

- [ ] **Step 3: Install requests-mock for tests**

```bash
pip install requests-mock pytest-mock
```

- [ ] **Step 4: Implement `kf/fetcher.py`**

```python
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
        page = browser.new_page()
        page.goto(url, timeout=timeout * 1000, wait_until="networkidle")
        html = page.content()
        final_url = page.url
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
```

- [ ] **Step 5: Run tests**

```bash
pytest tests/test_fetcher.py -v
```
Expected: All PASSED

- [ ] **Step 6: Commit**

```bash
git add kf/fetcher.py tests/test_fetcher.py
git commit -m "feat: implement static fetcher with Playwright fallback for JS-heavy pages"
```

---

### Task 4: Extractor

**Files:**
- Implement: `kf/extractor.py`
- Create: `tests/test_extractor.py`

- [ ] **Step 1: Write failing tests**

`tests/test_extractor.py`:
```python
import pytest
from kf.extractor import extract, _is_github_repo_url, _is_wikipedia_url


SAMPLE_HTML = """
<html>
<head><title>Test Article</title></head>
<body>
  <nav>Navigation bar with lots of links</nav>
  <article>
    <h1>Test Article</h1>
    <p>This is the main content of the article. It has multiple sentences
    and enough text to be recognized as the main body. We keep adding more
    content here so readability can detect it properly.</p>
    <p>Second paragraph with more content. This article discusses important
    topics and provides valuable information to the reader.</p>
  </article>
  <footer>Footer content</footer>
</body>
</html>
"""


def test_extract_returns_title_and_markdown():
    title, markdown = extract(SAMPLE_HTML, "https://example.com/article")
    assert "Test Article" in title
    assert "main content" in markdown


def test_extract_markdown_has_no_html_tags():
    _, markdown = extract(SAMPLE_HTML, "https://example.com/article")
    assert "<html>" not in markdown
    assert "<p>" not in markdown
    assert "<nav>" not in markdown


def test_is_github_repo_url():
    assert _is_github_repo_url("https://github.com/user/repo") is True
    assert _is_github_repo_url("https://github.com/user/repo/tree/main") is True
    assert _is_github_repo_url("https://github.com/user/repo/issues/1") is False
    assert _is_github_repo_url("https://example.com") is False


def test_is_wikipedia_url():
    assert _is_wikipedia_url("https://en.wikipedia.org/wiki/Python") is True
    assert _is_wikipedia_url("https://zh.wikipedia.org/wiki/Python") is True
    assert _is_wikipedia_url("https://example.com") is False


def test_extract_with_code_block():
    html_with_code = """
    <html><body><article>
    <h1>Code Example</h1>
    <p>Here is some code:</p>
    <pre><code>def hello():
    print("world")</code></pre>
    <p>That was the code.</p>
    </article></body></html>
    """
    _, markdown = extract(html_with_code, "https://example.com/code")
    assert "```" in markdown or "def hello" in markdown
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_extractor.py -v
```
Expected: ImportError or FAILED

- [ ] **Step 3: Implement `kf/extractor.py`**

```python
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
    excluded = {"issues", "pull", "actions", "discussions", "releases", "commit", "compare"}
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
    """Extract main content from HTML. Returns (title, markdown)."""
    doc = Document(html)
    title = doc.title() or ""
    # readability gives us cleaned HTML of the main content
    content_html = doc.summary(html_partial=True)
    markdown = md(content_html, heading_style="ATX", bullets="-", code_language="")
    markdown = _clean_markdown(markdown)
    return title, markdown
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_extractor.py -v
```
Expected: All PASSED

- [ ] **Step 5: Commit**

```bash
git add kf/extractor.py tests/test_extractor.py
git commit -m "feat: implement content extractor with readability + markdownify conversion"
```

---

### Task 5: Storage

**Files:**
- Implement: `kf/storage.py`
- Create: `tests/test_storage.py`

- [ ] **Step 1: Write failing tests**

`tests/test_storage.py`:
```python
import pytest
import os
from datetime import datetime
from kf.storage import save, _make_filename


def test_make_filename_is_timestamped():
    dt = datetime(2026, 4, 8, 14, 30, 0)
    name = _make_filename(dt, "https://example.com/my-article")
    assert name.startswith("20260408_143000_")
    assert name.endswith(".md")


def test_make_filename_slugifies_url():
    dt = datetime(2026, 4, 8, 14, 30, 0)
    name = _make_filename(dt, "https://example.com/my-article?q=1")
    assert "example-com" in name
    assert "?" not in name
    assert " " not in name


def test_save_creates_file(tmp_path):
    filepath = save(
        title="Test Article",
        url="https://example.com/article",
        markdown="# Test Article\n\nContent here.",
        source="manual",
        depth=0,
        output_dir=str(tmp_path),
    )
    assert os.path.exists(filepath)


def test_save_file_has_metadata_header(tmp_path):
    filepath = save(
        title="Test Article",
        url="https://example.com/article",
        markdown="# Test Article\n\nContent here.",
        source="manual",
        depth=0,
        output_dir=str(tmp_path),
    )
    content = open(filepath).read()
    assert content.startswith("Source: https://example.com/article")
    assert "Title: Test Article" in content
    assert "Fetched:" in content
    assert "---" in content
    assert "# Test Article" in content


def test_save_with_origin_includes_origin(tmp_path):
    filepath = save(
        title="Child Page",
        url="https://example.com/child",
        markdown="# Child\n\nContent.",
        source="https://example.com/parent",
        depth=1,
        output_dir=str(tmp_path),
    )
    content = open(filepath).read()
    assert "Origin: https://example.com/parent" in content
    assert "Depth: 1" in content
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_storage.py -v
```
Expected: ImportError or FAILED

- [ ] **Step 3: Implement `kf/storage.py`**

```python
import os
import re
from datetime import datetime, timezone
from urllib.parse import urlparse


def _make_filename(dt: datetime, url: str) -> str:
    timestamp = dt.strftime("%Y%m%d_%H%M%S")
    parsed = urlparse(url)
    slug_source = (parsed.netloc + parsed.path).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug_source).strip("-")
    slug = slug[:60]  # cap length
    return f"{timestamp}_{slug}.md"


def save(
    title: str,
    url: str,
    markdown: str,
    source: str,
    depth: int,
    output_dir: str,
) -> str:
    """Write knowledge file with metadata header. Returns filepath."""
    os.makedirs(output_dir, exist_ok=True)
    now = datetime.now(timezone.utc)
    filename = _make_filename(now, url)
    filepath = os.path.join(output_dir, filename)

    lines = [
        f"Source: {url}",
        f"Title: {title}",
        f"Fetched: {now.strftime('%Y-%m-%d %H:%M:%S')} UTC",
    ]
    if depth > 0:
        lines.append(f"Depth: {depth}")
    if source and source != "manual":
        lines.append(f"Origin: {source}")
    lines += ["", "---", "", markdown]

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return filepath
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_storage.py -v
```
Expected: All PASSED

- [ ] **Step 5: Commit**

```bash
git add kf/storage.py tests/test_storage.py
git commit -m "feat: implement file storage with metadata header"
```

---

### Task 6: Discovery

**Files:**
- Implement: `kf/discovery.py`
- Create: `tests/test_discovery.py`

- [ ] **Step 1: Write failing tests**

`tests/test_discovery.py`:
```python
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
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
pytest tests/test_discovery.py -v
```
Expected: ImportError or FAILED

- [ ] **Step 3: Implement `kf/discovery.py`**

```python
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
    ext = "." + path.rsplit(".", 1)[-1] if "." in path.split("/")[-1] else ""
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
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_discovery.py -v
```
Expected: All PASSED

- [ ] **Step 5: Commit**

```bash
git add kf/discovery.py tests/test_discovery.py
git commit -m "feat: implement link extraction and DuckDuckGo keyword search"
```

---

### Task 7: CLI

**Files:**
- Implement: `kf/cli.py`

- [ ] **Step 1: Implement `kf/cli.py`**

```python
import os
import sys
import time
import tomllib
import click
from pathlib import Path

from kf.db import (
    init_db, add_url, add_keyword, get_pending, mark_status,
    increment_retry, get_keywords_due, update_keyword_searched,
    get_stats,
)
from kf.fetcher import fetch
from kf.extractor import extract
from kf.storage import save
from kf.discovery import extract_links, search_keyword


def _load_config() -> dict:
    config_path = Path("config.toml")
    if config_path.exists():
        with open(config_path, "rb") as f:
            return tomllib.load(f)
    return {
        "fetch": {"interval_minutes": 30, "max_depth": 1, "request_delay_seconds": 2, "timeout_seconds": 10},
        "discovery": {"search_interval_hours": 6, "max_results_per_keyword": 10},
        "storage": {"output_dir": "data/knowledge", "db_path": "data/kf.db"},
    }


def _ensure_db(cfg: dict) -> str:
    db_path = cfg["storage"]["db_path"]
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    init_db(db_path)
    return db_path


@click.group()
def cli():
    """KnowledgeFetcher — discover and save internet knowledge locally."""


@cli.command()
@click.argument("url")
def add(url):
    """Add a URL to the fetch queue."""
    cfg = _load_config()
    db_path = _ensure_db(cfg)
    add_url(db_path, url, source="manual", depth=0)
    click.echo(f"Added: {url}")


@cli.command(name="add-keyword")
@click.argument("keyword")
def add_keyword_cmd(keyword):
    """Add a keyword for automatic content discovery."""
    cfg = _load_config()
    db_path = _ensure_db(cfg)
    add_keyword(db_path, keyword)
    click.echo(f"Keyword added: {keyword}")


@cli.command()
def status():
    """Show queue statistics."""
    cfg = _load_config()
    db_path = _ensure_db(cfg)
    stats = get_stats(db_path)
    for s in ("pending", "fetching", "done", "failed"):
        click.echo(f"  {s:10s}: {stats.get(s, 0)}")


@cli.command(name="list")
def list_cmd():
    """List saved knowledge files."""
    cfg = _load_config()
    output_dir = cfg["storage"]["output_dir"]
    if not os.path.isdir(output_dir):
        click.echo("No knowledge files saved yet.")
        return
    files = sorted(os.listdir(output_dir), reverse=True)
    for f in files:
        click.echo(f)


@cli.command()
def run():
    """Process all pending URLs in the queue."""
    cfg = _load_config()
    db_path = _ensure_db(cfg)
    timeout = cfg["fetch"]["timeout_seconds"]
    delay = cfg["fetch"]["request_delay_seconds"]
    max_depth = cfg["fetch"]["max_depth"]
    output_dir = cfg["storage"]["output_dir"]

    pending = get_pending(db_path, limit=200)
    if not pending:
        click.echo("No pending URLs.")
        return

    for item in pending:
        url = item["url"]
        url_id = item["id"]
        depth = item["depth"]
        source = item["source"]
        click.echo(f"Fetching [{depth}] {url} ...")
        mark_status(db_path, url_id, "fetching")
        try:
            html, final_url, method = fetch(url, timeout=timeout)
            title, markdown = extract(html, final_url)
            filepath = save(title, final_url, markdown, source, depth, output_dir)
            # Enqueue discovered links
            links = extract_links(html, final_url, current_depth=depth, max_depth=max_depth)
            for link in links:
                add_url(db_path, link, source=final_url, depth=depth + 1)
            mark_status(db_path, url_id, "done")
            click.echo(f"  -> saved: {os.path.basename(filepath)} [{method}]")
        except Exception as e:
            increment_retry(db_path, url_id)
            retry_count = item["retry_count"] + 1
            new_status = "failed" if retry_count >= 3 else "pending"
            mark_status(db_path, url_id, new_status)
            click.echo(f"  -> error: {e}", err=True)
        time.sleep(delay)


@cli.command()
def discover():
    """Run keyword search to discover new content."""
    cfg = _load_config()
    db_path = _ensure_db(cfg)
    interval = cfg["discovery"]["search_interval_hours"]
    max_results = cfg["discovery"]["max_results_per_keyword"]

    keywords = get_keywords_due(db_path, interval_hours=interval)
    if not keywords:
        click.echo("No keywords due for search.")
        return

    for kw in keywords:
        click.echo(f"Searching: {kw['keyword']} ...")
        try:
            urls = search_keyword(kw["keyword"], max_results=max_results)
            for url in urls:
                add_url(db_path, url, source=f"keyword:{kw['keyword']}", depth=0)
            update_keyword_searched(db_path, kw["id"])
            click.echo(f"  -> found {len(urls)} URLs")
        except Exception as e:
            click.echo(f"  -> error: {e}", err=True)


@cli.group()
def daemon():
    """Manage the background scheduler daemon."""


@daemon.command(name="start")
def daemon_start():
    """Start the background scheduler."""
    import subprocess
    from kf.scheduler import PID_FILE
    if os.path.exists(PID_FILE):
        click.echo("Daemon already running (PID file exists).")
        return
    proc = subprocess.Popen(
        [sys.executable, "-m", "kf.scheduler"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    click.echo(f"Daemon started (PID {proc.pid})")


@daemon.command(name="stop")
def daemon_stop():
    """Stop the background scheduler."""
    import signal
    from kf.scheduler import PID_FILE
    if not os.path.exists(PID_FILE):
        click.echo("Daemon not running.")
        return
    pid = int(open(PID_FILE).read().strip())
    try:
        os.kill(pid, signal.SIGTERM)
        os.remove(PID_FILE)
        click.echo(f"Daemon stopped (PID {pid})")
    except ProcessLookupError:
        os.remove(PID_FILE)
        click.echo("Daemon was not running (stale PID file removed).")
```

- [ ] **Step 2: Smoke test CLI**

```bash
kf --help
kf add https://en.wikipedia.org/wiki/Python_(programming_language)
kf status
```
Expected: help output shown, URL added, status shows 1 pending

- [ ] **Step 3: Commit**

```bash
git add kf/cli.py
git commit -m "feat: implement CLI commands (add, add-keyword, run, discover, status, list, daemon)"
```

---

### Task 8: Scheduler Daemon

**Files:**
- Implement: `kf/scheduler.py`

- [ ] **Step 1: Implement `kf/scheduler.py`**

```python
"""Background scheduler daemon. Run as: python -m kf.scheduler"""
import os
import sys
import tomllib
from pathlib import Path
from apscheduler.schedulers.blocking import BlockingScheduler

PID_FILE = "data/kf.pid"


def _load_config() -> dict:
    config_path = Path("config.toml")
    if config_path.exists():
        with open(config_path, "rb") as f:
            return tomllib.load(f)
    return {
        "fetch": {"interval_minutes": 30, "max_depth": 1, "request_delay_seconds": 2, "timeout_seconds": 10},
        "discovery": {"search_interval_hours": 6, "max_results_per_keyword": 10},
        "storage": {"output_dir": "data/knowledge", "db_path": "data/kf.db"},
    }


def run_fetch_job():
    """Job: process pending URL queue."""
    from kf.db import init_db, get_pending, mark_status, increment_retry, add_url
    from kf.fetcher import fetch
    from kf.extractor import extract
    from kf.storage import save
    from kf.discovery import extract_links
    import time

    cfg = _load_config()
    db_path = cfg["storage"]["db_path"]
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    init_db(db_path)
    timeout = cfg["fetch"]["timeout_seconds"]
    delay = cfg["fetch"]["request_delay_seconds"]
    max_depth = cfg["fetch"]["max_depth"]
    output_dir = cfg["storage"]["output_dir"]

    for item in get_pending(db_path, limit=50):
        mark_status(db_path, item["id"], "fetching")
        try:
            html, final_url, _ = fetch(item["url"], timeout=timeout)
            title, markdown = extract(html, final_url)
            save(title, final_url, markdown, item["source"], item["depth"], output_dir)
            links = extract_links(html, final_url, current_depth=item["depth"], max_depth=max_depth)
            for link in links:
                add_url(db_path, link, source=final_url, depth=item["depth"] + 1)
            mark_status(db_path, item["id"], "done")
        except Exception:
            increment_retry(db_path, item["id"])
            retry = item["retry_count"] + 1
            mark_status(db_path, item["id"], "failed" if retry >= 3 else "pending")
        time.sleep(delay)


def run_discovery_job():
    """Job: keyword search discovery."""
    from kf.db import init_db, get_keywords_due, update_keyword_searched, add_url
    from kf.discovery import search_keyword

    cfg = _load_config()
    db_path = cfg["storage"]["db_path"]
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    init_db(db_path)
    interval = cfg["discovery"]["search_interval_hours"]
    max_results = cfg["discovery"]["max_results_per_keyword"]

    for kw in get_keywords_due(db_path, interval_hours=interval):
        try:
            for url in search_keyword(kw["keyword"], max_results=max_results):
                add_url(db_path, url, source=f"keyword:{kw['keyword']}", depth=0)
            update_keyword_searched(db_path, kw["id"])
        except Exception:
            pass


def main():
    cfg = _load_config()
    fetch_interval = cfg["fetch"]["interval_minutes"]
    discovery_interval = cfg["discovery"]["search_interval_hours"]

    os.makedirs("data", exist_ok=True)
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

    scheduler = BlockingScheduler()
    scheduler.add_job(run_fetch_job, "interval", minutes=fetch_interval, id="fetch")
    scheduler.add_job(run_discovery_job, "interval", hours=discovery_interval, id="discover")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        if os.path.exists(PID_FILE):
            os.remove(PID_FILE)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Smoke test daemon**

```bash
kf daemon start
sleep 2
cat data/kf.pid   # should show a PID
kf daemon stop
```
Expected: PID printed, then "Daemon stopped"

- [ ] **Step 3: Commit**

```bash
git add kf/scheduler.py
git commit -m "feat: implement APScheduler background daemon for scheduled fetch and discovery"
```

---

### Task 9: End-to-End Verification + README

**Files:**
- Create: `README.md`

- [ ] **Step 1: Run full test suite**

```bash
pytest tests/ -v
```
Expected: All tests PASSED

- [ ] **Step 2: End-to-end smoke test**

```bash
# Add a URL
kf add https://en.wikipedia.org/wiki/Python_(programming_language)

# Add a keyword
kf add-keyword "python web scraping"

# Check status
kf status
# Expected: pending: 1

# Fetch
kf run
# Expected: file saved in data/knowledge/

# List saved files
kf list
# Expected: one .md file listed

# Check file content
head -8 data/knowledge/*.md
# Expected: Source/Title/Fetched metadata lines followed by ---

# Run discovery
kf discover
# Expected: found N URLs from DuckDuckGo

# Check new pending URLs
kf status
# Expected: pending count increased
```

- [ ] **Step 3: Create README.md**

```markdown
# KnowledgeFetcher

A CLI tool that discovers and saves internet knowledge (web pages, blogs, GitHub pages, wikis) as local Markdown files.

## Installation

```bash
pip install -e ".[dev]"
playwright install chromium
```

## Quick Start

```bash
# Add a URL to fetch
kf add https://en.wikipedia.org/wiki/Python_(programming_language)

# Add a keyword for automatic discovery
kf add-keyword "python async programming"

# Fetch all pending URLs
kf run

# Check status
kf status

# List saved files
kf list

# Start background daemon (fetches every 30 min, searches every 6 hours)
kf daemon start
kf daemon stop
```

## Saved File Format

Each saved file has plain-text metadata at the top:

```
Source: https://example.com/article
Title: Article Title
Fetched: 2026-04-08 14:30:00 UTC
Depth: 1
Origin: https://parent-page.com

---

# Article Title

Markdown content...
```

## Configuration

Edit `config.toml` to adjust fetch intervals, max link depth, and output paths.
```

- [ ] **Step 4: Final commit**

```bash
git add README.md
git commit -m "docs: add README with installation and usage instructions"
```
