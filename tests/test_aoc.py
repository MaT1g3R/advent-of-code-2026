"""Unit tests for AoC IO, client caching, templating, and runner."""

import os
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from aoc.client import fetch_input
from aoc.io import day_slug, input_path, load_dotenv
from aoc.runner import discover_days, format_duration, run_part
from aoc.template import scaffold_day


class TestIO(unittest.TestCase):
    def test_day_slug_validation(self) -> None:
        self.assertEqual(day_slug(1), "day01")
        self.assertEqual(day_slug(25), "day25")
        for invalid in (0, -1, 26):
            with self.assertRaises(ValueError):
                day_slug(invalid)

    def test_load_dotenv_parsing_and_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "# Comment line\n"
                "\n"
                'AOC_SESSION="secret-token"\n'
                "AOC_USER_AGENT='repo by user@example.com'\n"
                "EXISTING=from-file\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"EXISTING": "from-env"}, clear=True):
                loaded = load_dotenv(env_file)
                self.assertEqual(loaded["AOC_SESSION"], "secret-token")
                self.assertEqual(loaded["AOC_USER_AGENT"], "repo by user@example.com")
                self.assertEqual(os.environ["AOC_SESSION"], "secret-token")
                self.assertEqual(os.environ["EXISTING"], "from-env")


class TestTemplate(unittest.TestCase):
    def test_scaffold_day_creates_and_protects_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            created = scaffold_day(3, root=root)
            self.assertEqual(len(created), 4)
            self.assertTrue((root / "days" / "__init__.py").is_file())
            self.assertTrue((root / "days" / "day03" / "solution.py").is_file())
            self.assertTrue((root / "days" / "day03" / "test_solution.py").is_file())
            self.assertTrue((root / "days" / "day03" / "example.txt").is_file())
            self.assertEqual(discover_days(root), [3])

            with self.assertRaises(FileExistsError):
                scaffold_day(3, root=root)

            overwritten = scaffold_day(3, force=True, root=root)
            self.assertEqual(len(overwritten), 4)


class TestClient(unittest.TestCase):
    def test_fetch_input_uses_cached_file_without_network(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cached = input_path(2, root=root)
            cached.parent.mkdir(parents=True, exist_ok=True)
            cached.write_text("cached-data\n", encoding="utf-8")

            with patch("urllib.request.urlopen") as mock_open:
                result = fetch_input(2, root=root)
                self.assertEqual(result, cached)
                mock_open.assert_not_called()

    def test_fetch_input_requires_session(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(RuntimeError):
                    fetch_input(2, root=root)


class TestRunner(unittest.TestCase):
    def test_run_part_handles_not_implemented_and_isolates_mutations(self) -> None:
        mod = types.SimpleNamespace(
            parse=lambda raw: [int(x) for x in raw.split()],
            part1=lambda data: (data.append(999), sum(data))[1],
            part2=lambda data: sum(data),
        )
        res1 = run_part(mod, "1 2 3", 1)
        res2 = run_part(mod, "1 2 3", 2)
        self.assertFalse(res1.not_implemented)
        self.assertEqual(res1.answer, 1005)
        self.assertEqual(res2.answer, 6)
        self.assertGreaterEqual(res1.elapsed_ns, 0)

        stub_mod = types.SimpleNamespace(
            parse=lambda raw: raw,
            part1=lambda _data: (_ for _ in ()).throw(NotImplementedError()),
        )
        res_stub = run_part(stub_mod, "abc", 1)
        self.assertTrue(res_stub.not_implemented)
        self.assertIsNone(res_stub.answer)

    def test_format_duration(self) -> None:
        self.assertEqual(format_duration(500), "500 ns")
        self.assertEqual(format_duration(2_500), "2.50 µs")
        self.assertEqual(format_duration(3_500_000), "3.50 ms")
        self.assertEqual(format_duration(1_250_000_000), "1.250 s")


if __name__ == "__main__":
    unittest.main()
