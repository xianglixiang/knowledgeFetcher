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


def test_make_filename_unique_per_call():
    dt = datetime(2026, 4, 8, 14, 30, 0)
    name1 = _make_filename(dt, "https://example.com/article")
    name2 = _make_filename(dt, "https://example.com/article")
    assert name1 != name2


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
