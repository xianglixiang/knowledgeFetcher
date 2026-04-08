"""Background scheduler daemon. Run as: python -m kf.scheduler"""
import logging
import os
from apscheduler.schedulers.blocking import BlockingScheduler

from kf.config import load_config

PID_FILE = "data/kf.pid"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def run_fetch_job():
    """Job: process pending URL queue."""
    from kf.db import init_db, get_pending, mark_status, increment_retry, add_url
    from kf.fetcher import fetch
    from kf.extractor import extract
    from kf.storage import save
    from kf.discovery import extract_links
    import time

    cfg = load_config()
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
            logger.exception("Fetch failed for URL %r", item["url"])
            increment_retry(db_path, item["id"])
            retry = item["retry_count"] + 1
            mark_status(db_path, item["id"], "failed" if retry >= 3 else "pending")
        time.sleep(delay)


def run_discovery_job():
    """Job: keyword search discovery."""
    from kf.db import init_db, get_keywords_due, update_keyword_searched, add_url
    from kf.discovery import search_keyword

    cfg = load_config()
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
            logger.exception("Discovery failed for keyword %r", kw["keyword"])


def main():
    cfg = load_config()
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
