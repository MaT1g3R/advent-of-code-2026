"""Unit tests for AoC parsing, grid, and graph helpers."""

import unittest

from aoc.graph import bfs_distances, dijkstra
from aoc.grid import DIRS, Grid, Point
from aoc.parsing import blocks, ints, lines, uints


class TestParsing(unittest.TestCase):
    def test_lines(self) -> None:
        self.assertEqual(lines("a\nb\nc\n"), ["a", "b", "c"])
        self.assertEqual(lines(""), [])
        self.assertEqual(lines("\n"), [])

    def test_blocks(self) -> None:
        raw = "1\n2\n\n3\n4\n"
        self.assertEqual(blocks(raw), ["1\n2", "3\n4"])
        self.assertEqual(blocks(""), [])

    def test_ints_and_uints(self) -> None:
        sample = "pos=<-12, 0>, vel=<+34, -5>"
        self.assertEqual(ints(sample), [-12, 0, 34, -5])
        self.assertEqual(uints(sample), [12, 0, 34, 5])


class TestGrid(unittest.TestCase):
    def test_point_operations(self) -> None:
        p1 = Point(2, 3)
        p2 = Point(-1, 4)
        self.assertEqual(p1 + p2, Point(1, 7))
        self.assertEqual(p1 - p2, Point(3, -1))
        self.assertEqual(p1.manhattan(p2), 4)
        self.assertEqual(p1 + DIRS["N"], Point(1, 3))
        self.assertEqual(p1 + DIRS[">"], Point(2, 4))

    def test_grid_from_text_and_digits(self) -> None:
        grid = Grid.from_text("S..\n.#.\n..E\n")
        self.assertEqual((grid.rows, grid.cols), (3, 3))
        self.assertEqual(grid.find("S"), Point(0, 0))
        self.assertEqual(grid.find("X"), None)
        self.assertEqual(grid.find_all("."), [Point(0, 1), Point(0, 2), Point(1, 0), Point(1, 2), Point(2, 0), Point(2, 1)])
        self.assertTrue(Point(1, 1) in grid)
        self.assertFalse(Point(-1, 0) in grid)
        self.assertIsNone(grid.get(Point(9, 9)))

        digits = Grid.from_digits("12\n34\n")
        self.assertEqual(digits[Point(1, 0)], 3)

    def test_neighbours_and_copy(self) -> None:
        grid = Grid.from_text("abc\ndef\nghi\n")
        self.assertEqual(list(grid.neighbours4(Point(0, 0))), [Point(0, 1), Point(1, 0)])
        self.assertEqual(
            list(grid.neighbours8(Point(0, 0))),
            [Point(0, 1), Point(1, 0), Point(1, 1)],
        )

        clone = grid.copy()
        clone[Point(0, 0)] = "Z"
        self.assertEqual(grid[Point(0, 0)], "a")
        self.assertEqual(clone[Point(0, 0)], "Z")

    def test_uneven_rows_raise(self) -> None:
        with self.assertRaises(ValueError):
            Grid.from_text("ab\nc\n")


class TestGraph(unittest.TestCase):
    def test_bfs_distances(self) -> None:
        graph = {
            "A": ["B", "C"],
            "B": ["D"],
            "C": ["D", "E"],
            "D": ["F"],
            "E": [],
            "F": [],
        }
        dists = bfs_distances("A", graph.__getitem__)
        self.assertEqual(dists, {"A": 0, "B": 1, "C": 1, "D": 2, "E": 2, "F": 3})

    def test_dijkstra(self) -> None:
        weighted = {
            "A": [("B", 1), ("C", 5)],
            "B": [("C", 2), ("D", 10)],
            "C": [("D", 1)],
            "D": [],
        }
        dists = dijkstra("A", weighted.__getitem__)
        self.assertEqual(dists, {"A": 0, "B": 1, "C": 3, "D": 4})

    def test_dijkstra_rejects_negative_weight(self) -> None:
        bad_graph = {"A": [("B", -1)], "B": []}
        with self.assertRaises(ValueError):
            dijkstra("A", bad_graph.__getitem__)


if __name__ == "__main__":
    unittest.main()
