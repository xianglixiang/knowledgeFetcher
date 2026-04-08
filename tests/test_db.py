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
