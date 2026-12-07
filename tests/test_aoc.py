"""Unit tests for AoC IO, client caching, templating, and runner."""

import contextlib
import io
import os
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from aoc import ROOT_DIR
from aoc.cli import main as cli_main
from aoc.client import ExampleNotFoundError, extract_examples, fetch_example, fetch_input
from aoc.io import day_slug, example_path, input_path, load_dotenv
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

    def test_scaffold_day_preserves_prefetched_example(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefetched = example_path(4, root=root)
            prefetched.parent.mkdir(parents=True, exist_ok=True)
            prefetched.write_text("1 2\n3 4\n", encoding="utf-8")

            created = scaffold_day(4, root=root)
            self.assertEqual(len(created), 3)
            self.assertNotIn(prefetched, created)
            self.assertEqual(prefetched.read_text(encoding="utf-8"), "1 2\n3 4\n")

    def test_scaffold_solution_allows_arbitrary_parsed_data_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scaffold_day(5, root=root)
            solution_file = root / "days" / "day05" / "solution.py"
            source = solution_file.read_text(encoding="utf-8")

            self.assertIn("from typing import Any", source)
            self.assertIn("type Data = Any", source)
            self.assertIn("def parse(raw: str) -> Data:", source)
            self.assertIn("def part1(data: Data) -> object:", source)
            self.assertIn("def part2(data: Data) -> object:", source)
            compile(source, str(solution_file), "exec")


class _FakeResponse:
    def __init__(self, body: str) -> None:
        self._body = body.encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *_args: object) -> None:
        return None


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

    def test_extract_examples_parses_day_desc_blocks(self) -> None:
        html = (
            "<html><body>\n"
            "  <pre><code>outside article</code></pre>\n"
            '  <article class="day-desc">\n'
            "    <p>Inline <code>not-an-example</code> text.</p>\n"
            "    <pre><code>  first &lt;em&gt;&amp;&lt;/em&gt;\n"
            "<em>highlight</em> &gt; second</code></pre>\n"
            "    <pre><code>   \n</code></pre>\n"
            "  </article>\n"
            '  <article class="day-desc">\n'
            "    <pre><code>part2-block</code></pre>\n"
            "  </article>\n"
            "</body></html>\n"
        )
        self.assertEqual(
            extract_examples(html),
            [
                "  first <em>&</em>\nhighlight > second\n",
                "part2-block\n",
            ],
        )

    def test_fetch_example_uses_non_empty_cache_without_network(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cached = example_path(2, root=root)
            cached.parent.mkdir(parents=True, exist_ok=True)
            cached.write_text("cached-example\n", encoding="utf-8")

            with patch("urllib.request.urlopen") as mock_open:
                result = fetch_example(2, root=root)
                self.assertEqual(result, cached)
                mock_open.assert_not_called()

    def test_fetch_example_fetches_empty_scaffold_without_session(self) -> None:
        html = '<article class="day-desc"><pre><code>10\n20</code></pre></article>'
        captured_requests: list[object] = []

        def fake_urlopen(req: object, timeout: int = 15) -> _FakeResponse:
            captured_requests.append(req)
            return _FakeResponse(html)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scaffold_day(2, root=root)
            with (
                patch.dict(os.environ, {}, clear=True),
                patch("urllib.request.urlopen", side_effect=fake_urlopen),
            ):
                dest = fetch_example(2, root=root)

            self.assertEqual(dest, example_path(2, root=root))
            self.assertEqual(dest.read_text(encoding="utf-8"), "10\n20\n")
            self.assertEqual(len(captured_requests), 1)
            headers = dict(captured_requests[0].header_items())
            self.assertIn("User-agent", headers)
            self.assertNotIn("Cookie", headers)

    def test_fetch_example_sends_cookie_selects_block_and_forces_overwrite(self) -> None:
        html = (
            '<article class="day-desc">'
            "<pre><code>first</code></pre>"
            "<pre><code>second</code></pre>"
            "</article>"
        )
        captured_requests: list[object] = []

        def fake_urlopen(req: object, timeout: int = 15) -> _FakeResponse:
            captured_requests.append(req)
            return _FakeResponse(html)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = example_path(2, root=root)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text("stale\n", encoding="utf-8")

            with (
                patch.dict(os.environ, {"AOC_SESSION": "abc123"}, clear=True),
                patch("urllib.request.urlopen", side_effect=fake_urlopen),
            ):
                fetch_example(2, force=True, block=2, root=root)

            self.assertEqual(dest.read_text(encoding="utf-8"), "second\n")
            headers = dict(captured_requests[0].header_items())
            self.assertEqual(headers.get("Cookie"), "session=abc123")

    def test_fetch_example_error_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                fetch_example(2, block=0, root=root)

            with patch(
                "urllib.request.urlopen",
                return_value=_FakeResponse('<article class="day-desc"><p>No code</p></article>'),
            ):
                with self.assertRaises(ExampleNotFoundError):
                    fetch_example(2, root=root)

            with patch(
                "urllib.request.urlopen",
                return_value=_FakeResponse(
                    '<article class="day-desc"><pre><code>only-one</code></pre></article>'
                ),
            ):
                with self.assertRaises(ValueError):
                    fetch_example(2, block=2, root=root)


class TestCLI(unittest.TestCase):
    def test_cli_fetch_downloads_input_and_example_with_warning_fallback(self) -> None:
        input_dest = ROOT_DIR / "inputs" / "day02.txt"
        example_dest = ROOT_DIR / "days" / "day02" / "example.txt"
        stdout = io.StringIO()
        stderr = io.StringIO()

        with (
            patch("aoc.cli.fetch_input", return_value=input_dest) as mock_input,
            patch("aoc.cli.fetch_example", return_value=example_dest) as mock_example,
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_main(["fetch", "2"])

        self.assertEqual(code, 0)
        mock_input.assert_called_once_with(2, year=2026, force=False)
        mock_example.assert_called_once_with(2, year=2026, force=False, block=1)
        self.assertIn("Input ready at inputs/day02.txt", stdout.getvalue())
        self.assertIn("Example ready at days/day02/example.txt", stdout.getvalue())
        self.assertEqual(stderr.getvalue(), "")

        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch("aoc.cli.fetch_input", return_value=input_dest),
            patch(
                "aoc.cli.fetch_example",
                side_effect=ExampleNotFoundError("No example code block found"),
            ),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_main(["fetch", "2"])

        self.assertEqual(code, 0)
        self.assertIn("Warning: No example code block found", stderr.getvalue())

    def test_cli_fetch_example_only_and_block(self) -> None:
        example_dest = ROOT_DIR / "days" / "day02" / "example.txt"
        stdout = io.StringIO()

        with (
            patch("aoc.cli.fetch_input") as mock_input,
            patch("aoc.cli.fetch_example", return_value=example_dest) as mock_example,
            contextlib.redirect_stdout(stdout),
        ):
            code = cli_main(["fetch", "2", "--example-only", "--example-block", "2"])

        self.assertEqual(code, 0)
        mock_input.assert_not_called()
        mock_example.assert_called_once_with(2, year=2026, force=False, block=2)
        self.assertIn("Example ready at days/day02/example.txt", stdout.getvalue())

        stderr = io.StringIO()
        with (
            patch("aoc.cli.fetch_input"),
            patch(
                "aoc.cli.fetch_example",
                side_effect=ExampleNotFoundError("No example code block found"),
            ),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli_main(["fetch", "2", "--example-only"])

        self.assertEqual(code, 1)
        self.assertIn("Error: No example code block found", stderr.getvalue())

    def test_cli_new_with_fetch_calls_both_downloaders(self) -> None:
        created = [ROOT_DIR / "days" / "day02" / "solution.py"]
        input_dest = ROOT_DIR / "inputs" / "day02.txt"
        example_dest = ROOT_DIR / "days" / "day02" / "example.txt"
        stdout = io.StringIO()

        with (
            patch("aoc.cli.scaffold_day", return_value=created) as mock_scaffold,
            patch("aoc.cli.fetch_input", return_value=input_dest) as mock_input,
            patch("aoc.cli.fetch_example", return_value=example_dest) as mock_example,
            contextlib.redirect_stdout(stdout),
        ):
            code = cli_main(["new", "2", "--fetch"])

        self.assertEqual(code, 0)
        mock_scaffold.assert_called_once_with(2, force=False)
        mock_input.assert_called_once_with(2, year=2026, force=False)
        mock_example.assert_called_once_with(2, year=2026, force=False)
        self.assertIn("Saved input to inputs/day02.txt", stdout.getvalue())
        self.assertIn("Saved example to days/day02/example.txt", stdout.getvalue())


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

    def test_run_part_supports_arbitrary_parse_return_types(self) -> None:
        iter_mod = types.SimpleNamespace(
            parse=lambda raw: map(int, raw.split()),
            part1=lambda data: sum(data),
            part2=lambda data: len(list(data)),
        )
        self.assertEqual(run_part(iter_mod, "10 20 30", 1).answer, 60)
        self.assertEqual(run_part(iter_mod, "10 20 30", 2).answer, 3)

        dict_mod = types.SimpleNamespace(
            parse=lambda raw: {"items": tuple(raw.splitlines()), "count": len(raw.splitlines())},
            part1=lambda data: (data["count"], data["items"][0]),
            part2=lambda data: data["items"][-1],
        )
        self.assertEqual(run_part(dict_mod, "a\nb\n", 1).answer, (2, "a"))
        self.assertEqual(run_part(dict_mod, "a\nb\n", 2).answer, "b")

        none_mod = types.SimpleNamespace(
            parse=lambda _raw: None,
            part1=lambda data: data is None,
        )
        self.assertTrue(run_part(none_mod, "ignored", 1).answer)

    def test_format_duration(self) -> None:
        self.assertEqual(format_duration(500), "500 ns")
        self.assertEqual(format_duration(2_500), "2.50 µs")
        self.assertEqual(format_duration(3_500_000), "3.50 ms")
        self.assertEqual(format_duration(1_250_000_000), "1.250 s")


if __name__ == "__main__":
    unittest.main()
