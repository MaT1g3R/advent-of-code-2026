# Advent of Code 2026

Zero-dependency Python 3.12+ repository for [Advent of Code 2026](https://adventofcode.com/2026). Uses only the Python standard library out of the box (`unittest`, `urllib.request`, `argparse`).

## Layout

```text
.
├── aoc/                # CLI, input fetcher, runner, and puzzle helpers
│   ├── client.py       # Cached puzzle input and example downloader
│   ├── graph.py        # BFS and Dijkstra helpers
│   ├── grid.py         # Point, direction vectors, and 2D Grid[T]
│   ├── io.py           # Input path resolution and .env loader
│   ├── parsing.py      # lines, blocks, ints, uints
│   ├── runner.py       # Discovery, timing, and benchmarking
│   └── template.py     # Day scaffolding templates
├── days/               # Daily packages (`days/day01/`, ...)
├── inputs/             # Cached puzzle inputs (git-ignored)
├── tests/              # Unit tests for `aoc` tooling and helpers
├── .env.example        # Template for AOC_SESSION and AOC_USER_AGENT
├── Makefile            # Convenience targets
└── pyproject.toml      # Optional metadata, script entry point, pytest/ruff config
```

## Setup

Requires Python 3.12 or newer.

To enable automatic puzzle input downloads:

1. Copy `.env.example` to `.env`.
2. Set `AOC_SESSION` to your Advent of Code `session` cookie value.
3. Set `AOC_USER_AGENT` to a contact string identifying your repository (per Advent of Code automation guidelines).

Inputs are cached under `inputs/dayXX.txt` and are ignored by Git.

## Commands

Using the CLI directly:

```bash
python3 -m aoc new 2 --fetch       # Scaffold day 2 and download its input and example
python3 -m aoc fetch 2             # Download input and example for day 2 (if not cached)
python3 -m aoc fetch 2 --example-only            # Download only days/day02/example.txt
python3 -m aoc fetch 2 --example-only --example-block 2  # Use the 2nd <pre><code> block
python3 -m aoc run 1               # Run day 1 with inputs/day01.txt
python3 -m aoc run 1 --example     # Run day 1 with days/day01/example.txt
python3 -m aoc run --all           # Run all discovered days
python3 -m aoc bench 1 --runs 10   # Benchmark day 1
python3 -m aoc test                # Run tests in tests/ and days/
python3 -m aoc test 1              # Run tests for day 1 only
```

You can also run a day module directly:

```bash
python3 -m days.day01.solution --example
```

Or use the `Makefile` shortcuts (`DAY` defaults to `1`):

```bash
make new DAY=2
make fetch DAY=2
make run DAY=1
make run-example DAY=1
make bench DAY=1 RUNS=5
make test
```

## Helper Modules

- `aoc.parsing`: `lines(raw)`, `blocks(raw)`, `ints(text)`, `uints(text)`
- `aoc.grid`: `Point`, `CARDINAL`, `DIAGONAL`, `OCTANT`, `DIRS`, `Grid` (`from_text`, `from_digits`, `neighbours4`, `neighbours8`, `find`, `find_all`, `copy`)
- `aoc.graph`: `bfs_distances(start, neighbours)`, `dijkstra(start, neighbours)`
