"""Input path resolution, file loading, and minimal .env support."""

import os
from pathlib import Path

from aoc import ROOT_DIR


def load_dotenv(path: Path | None = None) -> dict[str, str]:
    """Load key=value pairs from a .env file into os.environ without overwriting existing keys."""
    env_path = path or (ROOT_DIR / ".env")
    if not env_path.is_file():
        return {}

    loaded: dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)
            loaded[key] = value
    return loaded


def day_slug(day: int) -> str:
    """Validate day number and return its zero-padded directory name."""
    if not 1 <= day <= 25:
        raise ValueError(f"Day must be between 1 and 25, got {day}")
    return f"day{day:02d}"


def input_path(day: int, root: Path = ROOT_DIR) -> Path:
    """Return the cached puzzle input path for a given day."""
    return root / "inputs" / f"{day_slug(day)}.txt"


def example_path(day: int, root: Path = ROOT_DIR) -> Path:
    """Return the example input path for a given day."""
    return root / "days" / day_slug(day) / "example.txt"


def read_input(
    day: int,
    *,
    example: bool = False,
    custom_path: Path | None = None,
    root: Path = ROOT_DIR,
) -> str:
    """Read puzzle input text from a custom path, example file, or cached input file."""
    if custom_path is not None:
        target = custom_path
        hint = f"Check that the input file exists: {target}"
    elif example:
        target = example_path(day, root)
        hint = (
            f"Fetch it with `python3 -m aoc fetch {day} --example-only` "
            f"or add example input to {target}"
        )
    else:
        target = input_path(day, root)
        hint = f"Fetch it with `python3 -m aoc fetch {day}` or save it to {target}"

    if not target.is_file():
        raise FileNotFoundError(f"Input file not found: {target}. {hint}")
    return target.read_text(encoding="utf-8")
