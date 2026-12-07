"""HTTP client for downloading Advent of Code puzzle inputs and examples."""

import os
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from aoc import ROOT_DIR, YEAR
from aoc.io import day_slug, example_path, input_path, load_dotenv

DEFAULT_USER_AGENT = "github.com/local/advent-of-code-2026 (set AOC_USER_AGENT in .env)"


class ExampleNotFoundError(RuntimeError):
    """Raised when a puzzle page has no extractable example code block."""


class _ExampleHTMLParser(HTMLParser):
    """Extract `<pre><code>` blocks from `<article class="day-desc">` sections."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._article_depth = 0
        self._pre_depth = 0
        self._code_depth = 0
        self._current_chunks: list[str] = []
        self.examples: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "article":
            if self._article_depth > 0:
                self._article_depth += 1
            else:
                attr_map = dict(attrs)
                classes = (attr_map.get("class") or "").split()
                if "day-desc" in classes:
                    self._article_depth = 1
        elif self._article_depth > 0:
            if tag == "pre":
                self._pre_depth += 1
            elif tag == "code" and self._pre_depth > 0:
                if self._code_depth == 0:
                    self._current_chunks = []
                self._code_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "code" and self._code_depth > 0:
            self._code_depth -= 1
            if self._code_depth == 0:
                text = "".join(self._current_chunks)
                self._current_chunks = []
                if text.strip():
                    if not text.endswith("\n"):
                        text += "\n"
                    self.examples.append(text)
        elif tag == "pre" and self._pre_depth > 0:
            self._pre_depth -= 1
        elif tag == "article" and self._article_depth > 0:
            self._article_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._code_depth > 0:
            self._current_chunks.append(data)


def extract_examples(html: str) -> list[str]:
    """Extract example blocks from an Advent of Code day HTML page."""
    parser = _ExampleHTMLParser()
    parser.feed(html)
    parser.close()
    return parser.examples


def _fetch_url(url: str, *, require_session: bool, root: Path) -> str:
    load_dotenv(root / ".env")
    session = os.environ.get("AOC_SESSION", "").strip()
    if require_session and not session:
        raise RuntimeError(
            "AOC_SESSION is not set. Copy .env.example to .env and add your session cookie."
        )

    # AoC automation guidelines require a descriptive User-Agent header.
    user_agent = os.environ.get("AOC_USER_AGENT", "").strip() or DEFAULT_USER_AGENT
    headers = {"User-Agent": user_agent}
    if session:
        headers["Cookie"] = f"session={session}"

    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"Failed to fetch {url}: HTTP {exc.code} {exc.reason}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error fetching {url}: {exc.reason}") from exc


def fetch_input(
    day: int,
    *,
    year: int = YEAR,
    force: bool = False,
    root: Path = ROOT_DIR,
) -> Path:
    """Download and cache a day's puzzle input if not already present locally."""
    day_slug(day)
    dest = input_path(day, root)
    # AoC automation guidelines ask clients to cache inputs locally and avoid repeat fetches.
    if dest.exists() and not force:
        return dest

    url = f"https://adventofcode.com/{year}/day/{day}/input"
    text = _fetch_url(url, require_session=True, root=root)

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    return dest


def fetch_example(
    day: int,
    *,
    year: int = YEAR,
    force: bool = False,
    block: int = 1,
    root: Path = ROOT_DIR,
) -> Path:
    """Download and cache a day's example input from its puzzle page."""
    day_slug(day)
    if block < 1:
        raise ValueError(f"Example block must be >= 1, got {block}")

    dest = example_path(day, root)
    # `scaffold_day` creates an empty example.txt, so only treat non-empty files as cached.
    if not force and dest.is_file() and dest.read_text(encoding="utf-8").strip():
        return dest

    url = f"https://adventofcode.com/{year}/day/{day}"
    html = _fetch_url(url, require_session=False, root=root)
    examples = extract_examples(html)
    if not examples:
        raise ExampleNotFoundError(
            f"No example code block found on {url}; populate {dest} manually."
        )
    if block > len(examples):
        raise ValueError(
            f"Requested example block {block}, but only {len(examples)} found for day {day}"
        )

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(examples[block - 1], encoding="utf-8")
    return dest
