"""Check that the project imports nothing outside the Python standard library.

The container image for this project has no third-party packages and no
network access, so every import anywhere in the library, the CLI, the
check scripts and the tests must resolve to a Python standard library
module (sys.stdlib_module_names, Python 3.10+) or to this project's own
packages. A single third-party import fails this check.
"""
import ast
import os
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAN_DIRS = ["jsonpatch_spec", "scripts", "tests"]
OWN_PACKAGES = {"jsonpatch_spec", "tests"}


def python_files():
    """Every .py file under the scanned directories."""
    for name in SCAN_DIRS:
        base = os.path.join(REPO_ROOT, name)
        for root, _dirs, files in os.walk(base):
            for f in sorted(files):
                if f.endswith(".py"):
                    yield os.path.join(root, f)


def imported_top_modules(tree):
    """Top-level module names imported by an ast parse tree.

    Relative imports (from . import x) are local to the package and are
    not reported.
    """
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                names.add(node.module.split(".")[0])
    return names


class TestStdlibOnly(unittest.TestCase):
    """The whole repository must import only the standard library."""

    def test_scanner_finds_files(self):
        """Sanity: the scan actually covers the repository (it cannot pass on an empty repo)."""
        files = list(python_files())
        self.assertTrue(files, "no Python files found to scan")
        rel = {os.path.relpath(f, REPO_ROOT) for f in files}
        self.assertIn(os.path.join("jsonpatch_spec", "cli.py"), rel,
                      "scan does not cover the library")

    def test_only_stdlib_imports(self):
        """Every imported top-level module is stdlib or this project's own package."""
        bad = {}
        for path in python_files():
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=path)
            for name in imported_top_modules(tree):
                if name in OWN_PACKAGES or name in sys.stdlib_module_names:
                    continue
                bad.setdefault(os.path.relpath(path, REPO_ROOT), set()).add(name)
        self.assertEqual(
            bad, {},
            "third-party or unknown imports found: %r" % (bad,))

    def test_scanner_detects_non_stdlib(self):
        """Self-test: the scanner reports third-party imports and ignores relative ones."""
        tree = ast.parse(
            "import requests\n"
            "from flask import Flask\n"
            "import json\n"
            "from . import sibling\n"
            "from jsonpatch_spec.pointer import Pointer\n"
        )
        self.assertEqual(
            imported_top_modules(tree),
            {"requests", "flask", "json", "jsonpatch_spec"},
        )


if __name__ == "__main__":
    unittest.main()