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
    assert _is_github_repo_url("https://github.com/user/repo/pulls") is False
    assert _is_github_repo_url("https://example.com") is False


def test_extract_raises_on_empty_html():
    with pytest.raises(ValueError):
        extract("", "https://example.com")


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
