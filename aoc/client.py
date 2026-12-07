"""HTTP client for downloading Advent of Code puzzle inputs."""

import os
import urllib.error
import urllib.request
from pathlib import Path

from aoc import ROOT_DIR, YEAR
from aoc.io import day_slug, input_path, load_dotenv

DEFAULT_USER_AGENT = "github.com/local/advent-of-code-2026 (set AOC_USER_AGENT in .env)"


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

    load_dotenv(root / ".env")
    session = os.environ.get("AOC_SESSION", "").strip()
    if not session:
        raise RuntimeError(
            "AOC_SESSION is not set. Copy .env.example to .env and add your session cookie."
        )

    # AoC automation guidelines require a descriptive User-Agent header.
    user_agent = os.environ.get("AOC_USER_AGENT", "").strip() or DEFAULT_USER_AGENT
    url = f"https://adventofcode.com/{year}/day/{day}/input"
    request = urllib.request.Request(
        url,
        headers={
            "Cookie": f"session={session}",
            "User-Agent": user_agent,
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            text = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"Failed to fetch {url}: HTTP {exc.code} {exc.reason}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error fetching {url}: {exc.reason}") from exc

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    return dest
