PYTHON := python3
DAY ?= 1
RUNS ?= 5

.PHONY: help new fetch run run-example run-all bench test

help:
	@echo "Targets:"
	@echo "  make new DAY=2          Scaffold days/day02/"
	@echo "  make fetch DAY=2        Download inputs/day02.txt and example.txt"
	@echo "  make run DAY=1          Run Day 1 against cached input"
	@echo "  make run-example DAY=1  Run Day 1 against example.txt"
	@echo "  make run-all            Run all discovered days"
	@echo "  make bench DAY=1 RUNS=5 Benchmark Day 1"
	@echo "  make test               Run all unit and day tests"

new:
	$(PYTHON) -m aoc new $(DAY)

fetch:
	$(PYTHON) -m aoc fetch $(DAY)

run:
	$(PYTHON) -m aoc run $(DAY)

run-example:
	$(PYTHON) -m aoc run $(DAY) --example

run-all:
	$(PYTHON) -m aoc run --all

bench:
	$(PYTHON) -m aoc bench $(DAY) --runs $(RUNS)

test:
	$(PYTHON) -m aoc test
