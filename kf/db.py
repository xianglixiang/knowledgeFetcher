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
