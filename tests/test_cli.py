"""Tests for the CLI tool that applies a patch file to a document file.

The CLI reads a JSON document and a JSON patch file, applies the patch,
and prints the result to stdout.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest


def run_cli(*args):
    """Run the CLI tool and return (returncode, stdout, stderr)."""
    result = subprocess.run(
        [sys.executable, "-m", "jsonpatch_spec"] + list(args),
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout, result.stderr


class TestCLIBasic(unittest.TestCase):
    """CLI tool basic functionality."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.doc_path = os.path.join(self.tmpdir, "doc.json")
        self.patch_path = os.path.join(self.tmpdir, "patch.json")

    def _write_json(self, path, data):
        with open(path, "w") as f:
            json.dump(data, f)

    def test_cli_apply_add_patch(self):
        """CLI applies a JSON Patch that adds a member."""
        self._write_json(self.doc_path, {"foo": "bar"})
        self._write_json(self.patch_path, [
            {"op": "add", "path": "/baz", "value": "qux"}
        ])
        rc, stdout, stderr = run_cli(self.doc_path, self.patch_path)
        self.assertEqual(rc, 0, f"CLI failed: {stderr}")
        result = json.loads(stdout)
        self.assertEqual(result, {"foo": "bar", "baz": "qux"})

    def test_cli_apply_remove_patch(self):
        """CLI applies a JSON Patch that removes a member."""
        self._write_json(self.doc_path, {"foo": "bar", "baz": "qux"})
        self._write_json(self.patch_path, [
            {"op": "remove", "path": "/baz"}
        ])
        rc, stdout, stderr = run_cli(self.doc_path, self.patch_path)
        self.assertEqual(rc, 0, f"CLI failed: {stderr}")
        result = json.loads(stdout)
        self.assertEqual(result, {"foo": "bar"})

    def test_cli_apply_merge_patch(self):
        """CLI applies a JSON Merge Patch with --merge flag."""
        self._write_json(self.doc_path, {"a": "b", "c": "d"})
        self._write_json(self.patch_path, {"a": "f", "c": None})
        rc, stdout, stderr = run_cli("--merge", self.doc_path, self.patch_path)
        self.assertEqual(rc, 0, f"CLI failed: {stderr}")
        result = json.loads(stdout)
        self.assertEqual(result, {"a": "f"})

    def test_cli_invalid_patch_exits_nonzero(self):
        """CLI exits with nonzero code on an invalid patch."""
        self._write_json(self.doc_path, {"foo": "bar"})
        self._write_json(self.patch_path, [
            {"op": "add", "path": "/nonexistent/deep", "value": 1}
        ])
        rc, stdout, stderr = run_cli(self.doc_path, self.patch_path)
        self.assertNotEqual(rc, 0)

    def test_cli_missing_file_exits_nonzero(self):
        """CLI exits with nonzero code when a file doesn't exist."""
        self._write_json(self.doc_path, {"foo": "bar"})
        rc, stdout, stderr = run_cli(self.doc_path, "/nonexistent/path.json")
        self.assertNotEqual(rc, 0)

    def test_cli_invalid_json_exits_nonzero(self):
        """CLI exits with nonzero code on invalid JSON input."""
        with open(self.doc_path, "w") as f:
            f.write("not valid json{{{")
        self._write_json(self.patch_path, [])
        rc, stdout, stderr = run_cli(self.doc_path, self.patch_path)
        self.assertNotEqual(rc, 0)

    def test_cli_no_args_shows_usage(self):
        """CLI with no arguments shows usage and exits nonzero."""
        rc, stdout, stderr = run_cli()
        self.assertNotEqual(rc, 0)

    def test_cli_error_message_on_stderr(self):
        """CLI writes error messages to stderr, not stdout."""
        self._write_json(self.doc_path, {"foo": "bar"})
        self._write_json(self.patch_path, [
            {"op": "add", "path": "/nonexistent/deep", "value": 1}
        ])
        rc, stdout, stderr = run_cli(self.doc_path, self.patch_path)
        self.assertNotEqual(rc, 0)
        self.assertEqual(stdout, "", "Error output should go to stderr, not stdout")
        self.assertTrue(len(stderr) > 0, "Should have error message on stderr")


class TestCLIOptions(unittest.TestCase):
    """CLI tool options and flags."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.doc_path = os.path.join(self.tmpdir, "doc.json")
        self.patch_path = os.path.join(self.tmpdir, "patch.json")

    def _write_json(self, path, data):
        with open(path, "w") as f:
            json.dump(data, f)

    def test_cli_in_place_flag(self):
        """CLI --in-place writes the result back to the document file."""
        self._write_json(self.doc_path, {"foo": "bar"})
        self._write_json(self.patch_path, [
            {"op": "add", "path": "/baz", "value": "qux"}
        ])
        rc, stdout, stderr = run_cli("--in-place", self.doc_path, self.patch_path)
        self.assertEqual(rc, 0, f"CLI failed: {stderr}")
        with open(self.doc_path) as f:
            result = json.load(f)
        self.assertEqual(result, {"foo": "bar", "baz": "qux"})

    def test_cli_indent_flag(self):
        """CLI --indent flag controls output formatting."""
        self._write_json(self.doc_path, {"foo": "bar"})
        self._write_json(self.patch_path, [])
        rc, stdout, stderr = run_cli("--indent", "2", self.doc_path, self.patch_path)
        self.assertEqual(rc, 0, f"CLI failed: {stderr}")
        # With indent, output should have newlines
        self.assertIn("\n", stdout)
        result = json.loads(stdout)
        self.assertEqual(result, {"foo": "bar"})


if __name__ == "__main__":
    unittest.main()