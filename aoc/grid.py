"""2D grid coordinates, direction vectors, and Grid container."""

from collections.abc import Iterator
from typing import NamedTuple


class Point(NamedTuple):
    """2D (row, col) grid coordinate."""

    r: int
    c: int

    def __add__(self, other: object) -> "Point":
        if not isinstance(other, tuple) or len(other) != 2:
            return NotImplemented
        return Point(self.r + other[0], self.c + other[1])

    def __sub__(self, other: object) -> "Point":
        if not isinstance(other, tuple) or len(other) != 2:
            return NotImplemented
        return Point(self.r - other[0], self.c - other[1])

    def manhattan(self, other: "Point") -> int:
        """Return the Manhattan (L1) distance to another point."""
        return abs(self.r - other.r) + abs(self.c - other.c)


CARDINAL: tuple[Point, ...] = (Point(-1, 0), Point(0, 1), Point(1, 0), Point(0, -1))
DIAGONAL: tuple[Point, ...] = (Point(-1, -1), Point(-1, 1), Point(1, 1), Point(1, -1))
OCTANT: tuple[Point, ...] = CARDINAL + DIAGONAL

DIRS: dict[str, Point] = {
    "N": Point(-1, 0),
    "E": Point(0, 1),
    "S": Point(1, 0),
    "W": Point(0, -1),
    "U": Point(-1, 0),
    "R": Point(0, 1),
    "D": Point(1, 0),
    "L": Point(0, -1),
    "^": Point(-1, 0),
    ">": Point(0, 1),
    "v": Point(1, 0),
    "<": Point(0, -1),
}


class Grid[T]:
    """Mutable 2D grid indexed by `Point(r, c)` or `(r, c)` tuples."""

    def __init__(self, data: list[list[T]]) -> None:
        self.data = [list(row) for row in data]
        self.rows = len(self.data)
        self.cols = len(self.data[0]) if self.data else 0
        if any(len(row) != self.cols for row in self.data):
            raise ValueError("All grid rows must have equal length")

    @classmethod
    def from_text(cls, raw: str) -> "Grid[str]":
        """Construct a character grid from newline-separated text."""
        trimmed = raw.strip("\n")
        if not trimmed:
            return Grid([])
        return Grid([list(line) for line in trimmed.split("\n")])

    @classmethod
    def from_digits(cls, raw: str) -> "Grid[int]":
        """Construct an integer grid from newline-separated single-digit text."""
        trimmed = raw.strip("\n")
        if not trimmed:
            return Grid([])
        return Grid([[int(ch) for ch in line] for line in trimmed.split("\n")])

    def __contains__(self, pos: object) -> bool:
        if not isinstance(pos, tuple) or len(pos) != 2:
            return False
        r, c = pos
        return 0 <= r < self.rows and 0 <= c < self.cols

    def __getitem__(self, pos: tuple[int, int]) -> T:
        r, c = pos
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            raise IndexError(f"Position {(r, c)} out of bounds for {self.rows}x{self.cols} grid")
        return self.data[r][c]

    def __setitem__(self, pos: tuple[int, int], value: T) -> None:
        r, c = pos
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            raise IndexError(f"Position {(r, c)} out of bounds for {self.rows}x{self.cols} grid")
        self.data[r][c] = value

    def get(self, pos: tuple[int, int], default: T | None = None) -> T | None:
        """Return cell value if in bounds, otherwise `default`."""
        return self[pos] if pos in self else default

    def _neighbours(self, pos: tuple[int, int], deltas: tuple[Point, ...]) -> Iterator[Point]:
        origin = Point(pos[0], pos[1])
        for delta in deltas:
            nxt = origin + delta
            if nxt in self:
                yield nxt

    def neighbours4(self, pos: tuple[int, int]) -> Iterator[Point]:
        """Yield in-bounds cardinal neighbours of `pos`."""
        return self._neighbours(pos, CARDINAL)

    def neighbours8(self, pos: tuple[int, int]) -> Iterator[Point]:
        """Yield in-bounds cardinal and diagonal neighbours of `pos`."""
        return self._neighbours(pos, OCTANT)

    def items(self) -> Iterator[tuple[Point, T]]:
        """Yield `(Point(r, c), value)` in row-major order."""
        for r, row in enumerate(self.data):
            for c, value in enumerate(row):
                yield Point(r, c), value

    def find(self, target: T) -> Point | None:
        """Return the first `Point` whose cell equals `target`, or `None`."""
        for pos, value in self.items():
            if value == target:
                return pos
        return None

    def find_all(self, target: T) -> list[Point]:
        """Return all `Point`s whose cell equals `target` in row-major order."""
        return [pos for pos, value in self.items() if value == target]

    def copy(self) -> "Grid[T]":
        """Return a shallow copy of this grid."""
        return Grid(self.data)

    def __str__(self) -> str:
        return "\n".join("".join(str(cell) for cell in row) for row in self.data)
