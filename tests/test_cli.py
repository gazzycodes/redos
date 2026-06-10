import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from redos.cli import EXIT_FOUND, EXIT_OK, main


def _write_project(tmp, body):
    path = os.path.join(tmp, "code.py")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)
    return path


class TestCli(unittest.TestCase):
    def test_exit_found_on_risky(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_project(tmp, 'import re\nre.compile(r"(a+)+")\n')
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([tmp])
            self.assertEqual(code, EXIT_FOUND)
            self.assertIn("possible ReDoS", out.getvalue())

    def test_exit_ok_when_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_project(tmp, 'import re\nre.compile(r"[a-z]+")\n')
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([tmp])
            self.assertEqual(code, EXIT_OK)
            self.assertIn("No ReDoS risks", out.getvalue())

    def test_no_fail_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_project(tmp, 'import re\nre.compile(r"(a+)+")\n')
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([tmp, "--no-fail"])
            self.assertEqual(code, EXIT_OK)

    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_project(tmp, 'import re\nre.compile(r"(a+)+")\n')
            out = io.StringIO()
            with redirect_stdout(out):
                main([tmp, "--format", "json", "--no-fail"])
            payload = json.loads(out.getvalue())
            self.assertEqual(payload["risk_count"], 1)
            self.assertEqual(payload["findings"][0]["function"], "compile")


if __name__ == "__main__":
    unittest.main()
