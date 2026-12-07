"""Advent of Code 2026 — Day 01."""

from typing import Iterable

from aoc.runner import run_day_cli
from collections import Counter

def parse(raw: str) -> Iterable[int]:
    """Parse raw puzzle input."""
    return map(int, raw.rstrip("\n").split())


def part1(data: Iterable[int]) -> object:
    """Solve part 1."""
    r = 1
    for x, _ in Counter(data).most_common(3):
        r *= x
    return r


def part2(data: Iterable[int]) -> object:
    """Solve part 2."""
    r = 1
    for x, _ in Counter(data).most_common()[-3:]:
        r *= x
    return r


if __name__ == "__main__":
    run_day_cli(1)
