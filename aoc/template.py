"""Templates and scaffolding for new Advent of Code days."""

from pathlib import Path

from aoc import ROOT_DIR
from aoc.io import day_slug

SOLUTION_TEMPLATE = '''"""Advent of Code 2026 — Day {day:02d}."""

from typing import Any

from aoc.runner import run_day_cli

type Data = Any


def parse(raw: str) -> Data:
    """Parse raw puzzle input."""
    return raw.rstrip("\\n")


def part1(data: Data) -> object:
    """Solve part 1."""
    raise NotImplementedError


def part2(data: Data) -> object:
    """Solve part 2."""
    raise NotImplementedError


if __name__ == "__main__":
    run_day_cli({day})
'''

TEST_TEMPLATE = '''"""Tests for Day {day:02d}."""

import unittest

from aoc.io import read_input
from days.{slug}.solution import parse, part1, part2


class TestDay{day:02d}(unittest.TestCase):
    """Example-driven tests for Day {day:02d}."""

    @unittest.skip("Fill in expected example answer")
    def test_part1(self) -> None:
        data = parse(read_input({day}, example=True))
        self.assertEqual(part1(data), None)

    @unittest.skip("Fill in expected example answer")
    def test_part2(self) -> None:
        data = parse(read_input({day}, example=True))
        self.assertEqual(part2(data), None)


if __name__ == "__main__":
    unittest.main()
'''


def scaffold_day(
    day: int,
    *,
    force: bool = False,
    root: Path = ROOT_DIR,
) -> list[Path]:
    """Create the package directory, solution stub, test stub, and example file for a day."""
    slug = day_slug(day)
    days_dir = root / "days"
    day_dir = days_dir / slug

    code_targets = {
        day_dir / "__init__.py": f'"""Solutions and tests for Day {day:02d}."""\n',
        day_dir / "solution.py": SOLUTION_TEMPLATE.format(day=day),
        day_dir / "test_solution.py": TEST_TEMPLATE.format(day=day, slug=slug),
    }
    example_file = day_dir / "example.txt"

    if not force:
        existing = [path for path in code_targets if path.exists()]
        if existing:
            joined = ", ".join(str(path) for path in existing)
            raise FileExistsError(
                f"Files already exist for {slug}: {joined}. Use --force to overwrite."
            )

    days_dir.mkdir(parents=True, exist_ok=True)
    days_init = days_dir / "__init__.py"
    if not days_init.exists():
        days_init.write_text('"""Daily puzzle solutions."""\n', encoding="utf-8")

    day_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    for path, content in code_targets.items():
        path.write_text(content, encoding="utf-8")
        created.append(path)

    if force or not example_file.exists():
        example_file.write_text("", encoding="utf-8")
        created.append(example_file)
    return created
