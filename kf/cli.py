import os
import sys
import time
import click
from pathlib import Path

from kf.config import load_config
from kf.db import (
    init_db, add_url, add_keyword, get_pending, mark_status,
    increment_retry, get_keywords_due, update_keyword_searched,
    get_stats,
)
from kf.fetcher import fetch
from kf.extractor import extract
from kf.storage import save
from kf.discovery import extract_links, search_keyword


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
    cfg = load_config()
    db_path = _ensure_db(cfg)
    add_url(db_path, url, source="manual", depth=0)
    click.echo(f"Added: {url}")


@cli.command(name="add-keyword")
@click.argument("keyword")
def add_keyword_cmd(keyword):
    """Add a keyword for automatic content discovery."""
    cfg = load_config()
    db_path = _ensure_db(cfg)
    add_keyword(db_path, keyword)
    click.echo(f"Keyword added: {keyword}")


@cli.command()
def status():
    """Show queue statistics."""
    cfg = load_config()
    db_path = _ensure_db(cfg)
    stats = get_stats(db_path)
    for s in ("pending", "fetching", "done", "failed"):
        click.echo(f"  {s:10s}: {stats.get(s, 0)}")


@cli.command(name="list")
def list_cmd():
    """List saved knowledge files."""
    cfg = load_config()
    output_dir = cfg["storage"]["output_dir"]
    if not os.path.isdir(output_dir):
        click.echo("No knowledge files saved yet.")
        return
    files = sorted([f for f in os.listdir(output_dir) if f.endswith(".md")], reverse=True)
    for f in files:
        click.echo(f)


@cli.command()
def run():
    """Process all pending URLs in the queue."""
    cfg = load_config()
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
    cfg = load_config()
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
    subprocess.Popen(
        [sys.executable, "-m", "kf.scheduler"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    # Wait for the daemon to write its PID file (confirms successful startup)
    deadline = time.monotonic() + 3.0
    while not os.path.exists(PID_FILE) and time.monotonic() < deadline:
        time.sleep(0.1)
    if not os.path.exists(PID_FILE):
        click.echo("Daemon failed to start (no PID file written).", err=True)
        sys.exit(1)
    pid = int(Path(PID_FILE).read_text().strip())
    click.echo(f"Daemon started (PID {pid})")


@daemon.command(name="stop")
def daemon_stop():
    """Stop the background scheduler."""
    import signal
    from kf.scheduler import PID_FILE
    if not os.path.exists(PID_FILE):
        click.echo("Daemon not running.")
        return
    pid = int(Path(PID_FILE).read_text().strip())
    try:
        os.kill(pid, signal.SIGTERM)
        os.remove(PID_FILE)
        click.echo(f"Daemon stopped (PID {pid})")
    except ProcessLookupError:
        os.remove(PID_FILE)
        click.echo("Daemon was not running (stale PID file removed).")
