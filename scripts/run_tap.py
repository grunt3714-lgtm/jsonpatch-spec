#!/usr/bin/env python3
"""Run unittest tests and produce TAP version 13 output on stdout.

Usage:
    python scripts/run_tap.py MODULE [MODULE ...]

Example:
    python scripts/run_tap.py tests.test_pointer tests.test_patch
"""
import io
import os
import sys
import unittest

# Ensure the repo root is on the path so 'jsonpatch_spec' and 'tests' are importable
_repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)


class TAPResult(unittest.TextTestResult):
    """Collects test results and emits TAP lines."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._n = 0
        self._out = []

    def _name(self, test):
        desc = test.shortDescription()
        return desc if desc else str(test)

    def startTest(self, test):
        super().startTest(test)
        self._n += 1

    def addSuccess(self, test):
        super().addSuccess(test)
        self._out.append(f"ok {self._n} - {self._name(test)}")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._out.append(f"not ok {self._n} - {self._name(test)}")

    def addError(self, test, err):
        super().addError(test, err)
        self._out.append(f"not ok {self._n} - {self._name(test)} # ERROR")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._out.append(f"ok {self._n} - {self._name(test)} # SKIP {reason}")

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._out.append(f"ok {self._n} - {self._name(test)} # TODO")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._out.append(f"not ok {self._n} - {self._name(test)} # TODO passed")

    def stopTestRun(self):
        super().stopTestRun()
        self._out.append(f"1..{self._n}")


def main():
    if len(sys.argv) < 2:
        print("Usage: run_tap.py MODULE [MODULE ...]", file=sys.stderr)
        sys.exit(2)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for mod in sys.argv[1:]:
        suite.addTests(loader.loadTestsFromName(mod))

    if suite.countTestCases() == 0:
        print("TAP version 13", file=sys.stdout)
        print("1..0 # No tests found", file=sys.stdout)
        sys.exit(1)

    buf = io.StringIO()
    runner = unittest.TextTestRunner(stream=buf, verbosity=0, resultclass=TAPResult)
    result = runner.run(suite)

    # Print TAP to stdout
    for line in result._out:
        print(line)

    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()