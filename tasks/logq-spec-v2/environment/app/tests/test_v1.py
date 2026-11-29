"""Unit tests for logq, written against filter spec v1."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

import logq
from logq.cli import main


class TestFilters(unittest.TestCase):
    def check(self, query, record, expected):
        self.assertEqual(logq.matches(query, record), expected, f"{query!r} on {record!r}")

    def test_equality(self):
        self.check("level = error", {"level": "error"}, True)
        self.check('level = "warn"', {"level": "error"}, False)
        self.check("status = 503", {"status": 503}, True)
        self.check("status != 503", {"status": 200}, True)

    def test_ordering(self):
        self.check("status >= 500", {"status": 503}, True)
        self.check("latency_ms < 100", {"latency_ms": 99.5}, True)
        self.check("status > 500", {"status": "503"}, False)

    def test_nested_paths(self):
        self.check("user.region = eu", {"user": {"region": "eu"}}, True)
        self.check("user.region = eu", {"user": {"region": "us"}}, False)

    def test_missing_fields(self):
        self.check("region = eu", {}, False)
        self.check("region != eu", {}, True)

    def test_boolean_operators(self):
        record = {"level": "error", "status": 200}
        self.check("level = error and status >= 500", record, False)
        self.check("level = error or status >= 500", record, True)
        self.check("not status >= 500", record, True)
        self.check("(level = warn or level = error) and status = 200", record, True)

    def test_left_to_right(self):
        # v1: `a or b and c` is `(a or b) and c`.
        self.check("a = 1 or b = 1 and c = 1", {"a": 1, "b": 0, "c": 0}, False)

    def test_in(self):
        self.check("level in [warn, error]", {"level": "error"}, True)
        self.check("status in [500, 503]", {"status": 404}, False)

    def test_patterns(self):
        self.check('path ~ "/api/*"', {"path": "/api/users"}, True)
        self.check('path ~ "users"', {"path": "/api/users"}, True)
        self.check('path ~ "/admin*"', {"path": "/api/users"}, False)

    def test_errors(self):
        for query in ["", "status =", "status = 5 and", '(level = error', 'msg = "abc']:
            with self.subTest(query=query):
                with self.assertRaises(logq.QueryError):
                    logq.compile(query)


class TestCli(unittest.TestCase):
    def test_prints_matching_lines(self):
        lines = [
            json.dumps({"level": "error", "status": 503}),
            json.dumps({"level": "info", "status": 200}),
        ]
        with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as handle:
            handle.write("\n".join(lines) + "\n")
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                status = main(["status >= 500", handle.name])
            self.assertEqual(status, 0)
            self.assertEqual(out.getvalue(), lines[0] + "\n")
        finally:
            os.unlink(handle.name)

    def test_invalid_query(self):
        self.assertEqual(main(["status ="]), 1)


if __name__ == "__main__":
    unittest.main()
