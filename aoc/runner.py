"""Discovery, execution, and benchmarking for daily solutions."""

import argparse
import importlib
import re
import statistics
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from aoc import ROOT_DIR
from aoc.io import day_slug, read_input

_DAY_DIR_RE = re.compile(r"^day(\d{2})$")


@dataclass(frozen=True, slots=True)
class PartResult:
    """Result and timing for a single puzzle part."""

    part: int
    answer: Any
    elapsed_ns: int
    not_implemented: bool = False


def discover_days(root: Path = ROOT_DIR) -> list[int]:
    """Return sorted day numbers that have a `days/dayXX/solution.py` module."""
    days_dir = root / "days"
    if not days_dir.is_dir():
        return []

    found: list[int] = []
    for entry in days_dir.iterdir():
        if not entry.is_dir():
            continue
        match = _DAY_DIR_RE.match(entry.name)
        if match and (entry / "solution.py").is_file():
            day = int(match.group(1))
            if 1 <= day <= 25:
                found.append(day)
    return sorted(found)


def load_solution(day: int, root: Path = ROOT_DIR) -> ModuleType:
    """Import and return `days.dayXX.solution` for the given day."""
    slug = day_slug(day)
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    importlib.invalidate_caches()
    return importlib.import_module(f"days.{slug}.solution")


def format_duration(elapsed_ns: int) -> str:
    """Format a duration in nanoseconds into a readable unit."""
    if elapsed_ns < 1_000:
        return f"{elapsed_ns} ns"
    if elapsed_ns < 1_000_000:
        return f"{elapsed_ns / 1_000:.2f} µs"
    if elapsed_ns < 1_000_000_000:
        return f"{elapsed_ns / 1_000_000:.2f} ms"
    return f"{elapsed_ns / 1_000_000_000:.3f} s"


def run_part(module: ModuleType, raw: str, part: int) -> PartResult:
    """Parse raw input fresh and execute `part1` or `part2`, measuring total elapsed time."""
    if part not in (1, 2):
        raise ValueError(f"Part must be 1 or 2, got {part}")

    solve_fn = getattr(module, f"part{part}")
    parse_fn = getattr(module, "parse", None)

    start = time.perf_counter_ns()
    try:
        # Re-parse per part so mutations inside part 1 cannot leak into part 2.
        data = parse_fn(raw) if callable(parse_fn) else raw
        answer = solve_fn(data)
    except NotImplementedError:
        elapsed_ns = time.perf_counter_ns() - start
        return PartResult(part=part, answer=None, elapsed_ns=elapsed_ns, not_implemented=True)

    elapsed_ns = time.perf_counter_ns() - start
    return PartResult(part=part, answer=answer, elapsed_ns=elapsed_ns)


def run_day(
    day: int,
    *,
    parts: tuple[int, ...] = (1, 2),
    example: bool = False,
    custom_path: Path | None = None,
    root: Path = ROOT_DIR,
) -> list[PartResult]:
    """Run the requested parts for a day and return their results."""
    module = load_solution(day, root=root)
    raw = read_input(day, example=example, custom_path=custom_path, root=root)
    return [run_part(module, raw, part) for part in parts]


def benchmark_day(
    day: int,
    *,
    runs: int = 5,
    parts: tuple[int, ...] = (1, 2),
    example: bool = False,
    custom_path: Path | None = None,
    root: Path = ROOT_DIR,
) -> dict[int, tuple[int, int] | None]:
    """Benchmark each requested part across `runs` iterations, returning (min_ns, median_ns)."""
    if runs < 1:
        raise ValueError(f"runs must be >= 1, got {runs}")

    module = load_solution(day, root=root)
    raw = read_input(day, example=example, custom_path=custom_path, root=root)
    summary: dict[int, tuple[int, int] | None] = {}

    for part in parts:
        timings: list[int] = []
        not_implemented = False
        for _ in range(runs):
            result = run_part(module, raw, part)
            if result.not_implemented:
                not_implemented = True
                break
            timings.append(result.elapsed_ns)
        if not_implemented:
            summary[part] = None
        else:
            summary[part] = (min(timings), int(statistics.median(timings)))
    return summary


def print_day_results(day: int, results: list[PartResult]) -> None:
    """Print formatted results for a single day."""
    print(f"Day {day:02d}")
    for result in results:
        if result.not_implemented:
            print(f"  Part {result.part}: not implemented")
        else:
            print(
                f"  Part {result.part}: {result.answer} ({format_duration(result.elapsed_ns)})"
            )


def run_day_cli(day: int) -> None:
    """Convenience entry point for `python3 -m days.dayXX.solution`."""
    parser = argparse.ArgumentParser(description=f"Run Advent of Code Day {day:02d}")
    parser.add_argument("--example", action="store_true", help="Use days/dayXX/example.txt")
    parser.add_argument("--part", type=int, choices=(1, 2), help="Run only one part")
    parser.add_argument("--input", type=Path, dest="custom_path", help="Custom input file path")
    args = parser.parse_args()

    parts = (args.part,) if args.part else (1, 2)
    results = run_day(day, parts=parts, example=args.example, custom_path=args.custom_path)
    print_day_results(day, results)
