# KnowledgeFetcher

A CLI tool that discovers and saves internet knowledge (web pages, blogs, GitHub pages, wikis) as local Markdown files.

## Features

- **Manual fetch**: Add any URL to the queue with `kf add <url>`
- **Auto-discovery**: Follow links from fetched pages (configurable depth)
- **Keyword search**: Automatically discover URLs via DuckDuckGo
- **Markdown output**: Saves content with plain-text metadata header
- **Background daemon**: Scheduled fetching every 30 minutes

## Installation

```bash
cd knowledgeFetcher
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
playwright install chromium
```

## Quick Start

```bash
# Add a URL to fetch
kf add https://en.wikipedia.org/wiki/Python_(programming_language)

# Add a keyword for auto-discovery
kf add-keyword "python async programming"

# Check queue status
kf status

# Process the queue
kf run

# List saved files
kf list

# Run keyword discovery now
kf discover

# Start background daemon (fetches every 30 min, discovers every 6 hours)
kf daemon start

# Stop daemon
kf daemon stop
```

## Saved File Format

Files are saved to `data/knowledge/` with timestamped names (`YYYYMMDD_HHMMSS_<slug>_<uid>.md`):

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

Edit `config.toml` to customize behavior:

```toml
[fetch]
interval_minutes = 30      # Daemon fetch interval
max_depth = 1              # How many link-hops to follow
request_delay_seconds = 2  # Polite delay between requests
timeout_seconds = 10       # HTTP request timeout

[discovery]
search_interval_hours = 6  # How often to run keyword search
max_results_per_keyword = 10

[storage]
output_dir = "data/knowledge"
db_path = "data/kf.db"
```

## Architecture

- `kf/db.py` — SQLite queue (URLs and keywords)
- `kf/fetcher.py` — HTTP fetch with Playwright fallback for JS-heavy pages
- `kf/extractor.py` — readability-lxml + markdownify for content extraction
- `kf/storage.py` — writes Markdown files with metadata header
- `kf/discovery.py` — link extraction + DuckDuckGo keyword search
- `kf/scheduler.py` — APScheduler background daemon
- `kf/cli.py` — Click CLI
