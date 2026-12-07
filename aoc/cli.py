"""Command-line interface for Advent of Code 2026."""

import argparse
import sys
import unittest
from pathlib import Path

from aoc import ROOT_DIR, YEAR
from aoc.client import ExampleNotFoundError, fetch_example, fetch_input
from aoc.io import day_slug
from aoc.runner import (
    benchmark_day,
    discover_days,
    format_duration,
    print_day_results,
    run_day,
)
from aoc.template import scaffold_day


def _resolve_days(day: int | None, run_all: bool) -> list[int]:
    if run_all:
        days = discover_days()
        if not days:
            raise FileNotFoundError("No days found under days/")
        return days
    if day is None:
        days = discover_days()
        if not days:
            raise FileNotFoundError("No days found under days/. Create one with `aoc new 1`.")
        return [days[-1]]
    day_slug(day)
    return [day]


def _cmd_new(args: argparse.Namespace) -> int:
    created = scaffold_day(args.day, force=args.force)
    for path in created:
        print(f"Created {path.relative_to(ROOT_DIR)}")
    if args.fetch:
        dest = fetch_input(args.day, year=args.year, force=args.force)
        print(f"Saved input to {dest.relative_to(ROOT_DIR)}")
        try:
            example_dest = fetch_example(args.day, year=args.year, force=args.force)
        except ExampleNotFoundError as exc:
            print(f"Warning: {exc}", file=sys.stderr)
        else:
            print(f"Saved example to {example_dest.relative_to(ROOT_DIR)}")
    return 0


def _cmd_fetch(args: argparse.Namespace) -> int:
    if not args.example_only:
        dest = fetch_input(args.day, year=args.year, force=args.force)
        print(f"Input ready at {dest.relative_to(ROOT_DIR)}")

    if args.example_only:
        example_dest = fetch_example(
            args.day,
            year=args.year,
            force=args.force,
            block=args.example_block,
        )
        print(f"Example ready at {example_dest.relative_to(ROOT_DIR)}")
    else:
        try:
            example_dest = fetch_example(
                args.day,
                year=args.year,
                force=args.force,
                block=args.example_block,
            )
        except ExampleNotFoundError as exc:
            print(f"Warning: {exc}", file=sys.stderr)
        else:
            print(f"Example ready at {example_dest.relative_to(ROOT_DIR)}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    parts = (args.part,) if args.part else (1, 2)
    for day in _resolve_days(args.day, args.all):
        results = run_day(
            day,
            parts=parts,
            example=args.example,
            custom_path=args.custom_path,
        )
        print_day_results(day, results)
    return 0


def _cmd_bench(args: argparse.Namespace) -> int:
    parts = (args.part,) if args.part else (1, 2)
    for day in _resolve_days(args.day, args.all):
        summary = benchmark_day(
            day,
            runs=args.runs,
            parts=parts,
            example=args.example,
            custom_path=args.custom_path,
        )
        print(f"Day {day:02d} ({args.runs} runs)")
        for part, stats in summary.items():
            if stats is None:
                print(f"  Part {part}: not implemented")
            else:
                min_ns, median_ns = stats
                print(
                    f"  Part {part}: min {format_duration(min_ns)}, "
                    f"median {format_duration(median_ns)}"
                )
    return 0


def _cmd_test(args: argparse.Namespace) -> int:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    if args.day is not None:
        slug = day_slug(args.day)
        start_dir = ROOT_DIR / "days" / slug
        if not start_dir.is_dir():
            raise FileNotFoundError(f"Day directory not found: {start_dir}")
        suite.addTests(loader.discover(start_dir=str(start_dir), top_level_dir=str(ROOT_DIR)))
    else:
        for folder in ("tests", "days"):
            target = ROOT_DIR / folder
            if target.is_dir():
                suite.addTests(
                    loader.discover(start_dir=str(target), top_level_dir=str(ROOT_DIR))
                )

    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="python3 -m aoc",
        description=f"Advent of Code {YEAR} runner and scaffolding CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    new_parser = subparsers.add_parser("new", help="Scaffold files for a day")
    new_parser.add_argument("day", type=int, help="Day number (1-25)")
    new_parser.add_argument(
        "--fetch", action="store_true", help="Also download puzzle input and example"
    )
    new_parser.add_argument("--force", action="store_true", help="Overwrite existing files")
    new_parser.add_argument("--year", type=int, default=YEAR, help=f"Event year (default: {YEAR})")
    new_parser.set_defaults(handler=_cmd_new)

    fetch_parser = subparsers.add_parser(
        "fetch", help="Download and cache puzzle input and example"
    )
    fetch_parser.add_argument("day", type=int, help="Day number (1-25)")
    fetch_parser.add_argument(
        "--year", type=int, default=YEAR, help=f"Event year (default: {YEAR})"
    )
    fetch_parser.add_argument("--force", action="store_true", help="Re-download even if cached")
    fetch_parser.add_argument(
        "--example-only",
        action="store_true",
        help="Only fetch the example input (skip puzzle input)",
    )
    fetch_parser.add_argument(
        "--example-block",
        type=int,
        default=1,
        help="1-based <pre><code> block to extract as the example (default: 1)",
    )
    fetch_parser.set_defaults(handler=_cmd_fetch)

    run_parser = subparsers.add_parser("run", help="Run solution(s)")
    run_parser.add_argument("day", nargs="?", type=int, help="Day number (defaults to latest)")
    run_parser.add_argument("--all", action="store_true", help="Run all discovered days")
    run_parser.add_argument("--part", type=int, choices=(1, 2), help="Run only part 1 or 2")
    run_parser.add_argument("--example", action="store_true", help="Use days/dayXX/example.txt")
    run_parser.add_argument("--input", type=Path, dest="custom_path", help="Custom input file")
    run_parser.set_defaults(handler=_cmd_run)

    bench_parser = subparsers.add_parser("bench", help="Benchmark solution(s)")
    bench_parser.add_argument("day", nargs="?", type=int, help="Day number (defaults to latest)")
    bench_parser.add_argument("--all", action="store_true", help="Benchmark all discovered days")
    bench_parser.add_argument("--runs", type=int, default=5, help="Iterations per part (default: 5)")
    bench_parser.add_argument("--part", type=int, choices=(1, 2), help="Benchmark only part 1 or 2")
    bench_parser.add_argument("--example", action="store_true", help="Use days/dayXX/example.txt")
    bench_parser.add_argument("--input", type=Path, dest="custom_path", help="Custom input file")
    bench_parser.set_defaults(handler=_cmd_bench)

    test_parser = subparsers.add_parser("test", help="Run unit tests")
    test_parser.add_argument("day", nargs="?", type=int, help="Optional day number to test")
    test_parser.set_defaults(handler=_cmd_test)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (
        FileNotFoundError,
        FileExistsError,
        ValueError,
        RuntimeError,
        ModuleNotFoundError,
    ) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
