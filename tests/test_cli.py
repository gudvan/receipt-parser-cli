import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from receipt_parser.cli import main


def write_fixture(directory, payload):
    path = Path(directory) / "receipts.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return str(path)


class CliTest(unittest.TestCase):
    def test_table_output(self):
        payload = [
            {"transactionHash": "0xaa", "gasUsed": "0x5208", "status": 1, "logs": []}
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_fixture(tmp, payload)
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([path])
        self.assertEqual(code, 0)
        self.assertIn("0xaa", out.getvalue())
        self.assertIn("21000", out.getvalue())

    def test_failed_only_filters_rows(self):
        payload = [
            {"transactionHash": "0xaa", "gasUsed": 100, "status": 1},
            {"transactionHash": "0xbb", "gasUsed": 200, "status": 0},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_fixture(tmp, payload)
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([path, "--failed-only"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("0xbb", text)
        self.assertNotIn("0xaa", text)

    def test_empty_selection_exits_one(self):
        payload = [{"transactionHash": "0xaa", "gasUsed": 1, "status": 1}]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_fixture(tmp, payload)
            err = io.StringIO()
            with redirect_stderr(err):
                code = main([path, "--failed-only"])
        self.assertEqual(code, 1)
        self.assertIn("nothing matched", err.getvalue())

    def test_missing_file_exits_two(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = main(["/definitely/missing.json"])
        self.assertEqual(code, 2)
        self.assertIn("no such file", err.getvalue())

    def test_json_summary(self):
        payload = [
            {"transactionHash": "0xaa", "gasUsed": 10, "status": 1, "logs": [1, 2]}
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_fixture(tmp, payload)
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([path, "--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(out.getvalue())
        self.assertEqual(parsed["totals"]["logs"], 2)

    def test_summary_line(self):
        payload = [{"transactionHash": "0xaa", "gasUsed": 7, "status": 0}]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_fixture(tmp, payload)
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([path, "--summary"])
        self.assertEqual(code, 0)
        self.assertIn("totals: 1 receipts, 1 failed, 7 gas", out.getvalue())
