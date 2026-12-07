"""Common input parsing helpers for Advent of Code."""

import re

_INT_RE = re.compile(r"-?\d+")
_UINT_RE = re.compile(r"\d+")


def lines(raw: str) -> list[str]:
    """Split raw input into lines, stripping only a single trailing newline."""
    trimmed = raw.rstrip("\n")
    return trimmed.split("\n") if trimmed else []


def blocks(raw: str) -> list[str]:
    """Split raw input into blank-line-separated blocks."""
    trimmed = raw.strip("\n")
    return trimmed.split("\n\n") if trimmed else []


def ints(text: str) -> list[int]:
    """Extract all signed integers from text in order of appearance."""
    return [int(match) for match in _INT_RE.findall(text)]


def uints(text: str) -> list[int]:
    """Extract all unsigned integers from text in order of appearance."""
    return [int(match) for match in _UINT_RE.findall(text)]
