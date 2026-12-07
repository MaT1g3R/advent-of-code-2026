"""Tests for Day 01."""

import unittest

from aoc.io import read_input
from days.day01.solution import parse, part1, part2


class TestDay01(unittest.TestCase):
    """Example-driven tests for Day 01."""

    @unittest.skip("Fill in expected example answer")
    def test_part1(self) -> None:
        data = parse(read_input(1, example=True))
        self.assertEqual(part1(data), None)

    @unittest.skip("Fill in expected example answer")
    def test_part2(self) -> None:
        data = parse(read_input(1, example=True))
        self.assertEqual(part2(data), None)


if __name__ == "__main__":
    unittest.main()
