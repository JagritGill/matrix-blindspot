import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, raw=None):
    return subprocess.run([sys.executable, "-B", "-m", "matrix_blindspot", *map(str, args)],
                          cwd=ROOT, input=raw, capture_output=True, timeout=10, check=False)


class CliTest(unittest.TestCase):
    def test_readme_and_expected_exit(self):
        result = cli("examples/hidden-gap.json")
        sample = (ROOT / "README.md").read_text().split("~~~text\n")[1].split("~~~")[0]
        self.assertEqual((result.returncode, result.stdout.decode(), result.stderr), (1, sample, b""))

    def test_complete_and_file_stdin_equivalence(self):
        path = ROOT / "examples/complete.json"
        a, b = cli("--json", path), cli("--json", "-", raw=path.read_bytes())
        self.assertEqual((a.returncode, b.returncode, a.stdout), (0, 0, b.stdout))
        doc = json.loads(a.stdout)
        self.assertEqual((doc["feasible_pairs"], doc["covered_pairs"]), (11, 11))
        self.assertEqual(doc["infeasible_pairs"], [{"os": "windows", "store": "disk"}])
        self.assertIsNone(doc["next_row"])

    def test_bad_streams_dont_leak_values(self):
        for raw in (b'{"fake-private-marker":"abc"}', b" " * 262_145):
            result = cli("--json", "-", raw=raw)
            self.assertEqual((result.returncode, result.stdout), (2, b""))
            self.assertNotIn(b"fake-private-marker", result.stderr)

    def test_nonregular_and_missing_files_return_two(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            fifo, link = base / "fifo", base / "link"
            os.mkfifo(fifo)
            link.symlink_to(ROOT / "examples/complete.json")
            for path in (fifo, link, base, base / "missing"):
                result = cli(path)
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertNotIn(tmp.encode(), result.stderr)

    def test_closed_report_pipe_returns_two_without_traceback(self):
        raw = json.dumps({"axes": {k: list("12345678") for k in "abcd"},
                          "exclude": [], "observed": []}).encode()
        with subprocess.Popen(
            [sys.executable, "-B", "-m", "matrix_blindspot", "--json", "-"],
            cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ) as process:
            # Close the reading end before sending the manifest, so report
            # writing reliably fails instead of racing a downstream consumer.
            process.stdout.close()
            _, error = process.communicate(raw, timeout=10)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(error, b"matrix-blindspot: could not write report\n")

    def test_nested_duplicates_and_invalid_observation_values(self):
        for raw in (
            b'{"axes":{"a":["x"],"\\u0061":["x"],"b":["y"]},"exclude":[],"observed":[]}',
            b'{"axes":{"a":["x"],"b":["y"]},"exclude":[{"a":"x","a":"x"}],"observed":[]}',
            b'{"axes":{"a":["x"],"b":["y"]},"exclude":[],"observed":[{"a":"x","a":"x","b":"y"}]}',
            b'{"axes":{"a":["x"],"b":["y"]},"exclude":[],"observed":[{"a":["x"],"b":"y"}]}',
        ):
            with self.subTest(raw=raw):
                result = cli("--json", "-", raw=raw)
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertNotIn(b"Traceback", result.stderr)
