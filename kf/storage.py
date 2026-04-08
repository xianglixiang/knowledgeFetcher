import os
import re
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse


def _make_filename(dt: datetime, url: str) -> str:
    timestamp = dt.strftime("%Y%m%d_%H%M%S")
    parsed = urlparse(url)
    slug_source = (parsed.netloc + parsed.path).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug_source).strip("-")
    slug = slug[:50]  # cap length, leaving room for uniquifier
    unique = uuid.uuid4().hex[:6]
    return f"{timestamp}_{slug}_{unique}.md"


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
        f.write("\n".join(lines) + "\n")

    return filepath
