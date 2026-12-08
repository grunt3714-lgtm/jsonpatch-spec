"""Tests for the "test" operation of RFC 6902 — JavaScript Object Notation (JSON) Patch.

Every test names the RFC section it comes from.
"""
import copy
import unittest
from jsonpatch_spec.patch import apply_patch, PatchError


def assert_fails_and_unchanged(test, doc, patch):
    """Assert that applying patch raises PatchError and leaves doc unchanged."""
    doc_before = copy.deepcopy(doc)
    with test.assertRaises(PatchError):
        apply_patch(doc, patch)
    test.assertEqual(doc, doc_before,
        "Document was modified by a failed patch operation")


class TestPatchTestOp(unittest.TestCase):
    """RFC 6902 Section 4.6: test."""

    def test_section46_test_success(self):
        """RFC 6902 Section 4.6: A successful test operation."""
        doc = {"foo": "bar"}
        patch = [{"op": "test", "path": "/foo", "value": "bar"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, doc)

    def test_section46_test_failure_raises(self):
        """RFC 6902 Section 4.6: A failed test operation raises."""
        doc = {"foo": "bar"}
        patch = [{"op": "test", "path": "/foo", "value": "baz"}]
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)

    def test_section46_test_nonexistent_path_raises(self):
        """RFC 6902 Section 4.6: Testing a nonexistent path raises."""
        doc = {"foo": "bar"}
        patch = [{"op": "test", "path": "/baz", "value": "qux"}]
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)

    def test_section46_test_array_element(self):
        """RFC 6902 Section 4.6: Testing an array element."""
        doc = {"foo": ["bar", "baz"]}
        patch = [{"op": "test", "path": "/foo/1", "value": "baz"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, doc)

    def test_section46_test_root(self):
        """RFC 6902 Section 4.6: Testing the root document."""
        doc = {"foo": "bar"}
        patch = [{"op": "test", "path": "", "value": {"foo": "bar"}}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, doc)

    def test_section46_test_does_not_modify(self):
        """RFC 6902 Section 4.6: A test operation does not modify the document."""
        doc = {"foo": "bar"}
        original = copy.deepcopy(doc)
        patch = [{"op": "test", "path": "/foo", "value": "bar"}]
        apply_patch(doc, patch)
        self.assertEqual(doc, original)

    def test_section46_test_type_mismatch(self):
        """RFC 6902 Section 4.6: Test with different type raises."""
        doc = {"foo": 123}
        patch = [{"op": "test", "path": "/foo", "value": "123"}]
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)


class TestPatchTestAppendixA(unittest.TestCase):
    """RFC 6902 Appendix A: "test" error cases that must fail without modifying the document."""

    def test_appendixA_test_failing(self):
        """RFC 6902 Appendix A: test with wrong value."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "test", "path": "/foo", "value": "baz"}]
        )

    def test_appendixA_test_nonexistent_path(self):
        """RFC 6902 Appendix A: test on a nonexistent path."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "test", "path": "/baz", "value": "qux"}]
        )

    def test_appendixA_missing_value_for_test(self):
        """RFC 6902 Section 4.6: test without a value member raises."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "test", "path": "/foo"}]
        )


class TestPatchTestSection5(unittest.TestCase):
    """RFC 6902 Section 5: Complete examples for "test"."""

    def test_section5_test_value_example(self):
        """RFC 6902 Section 5: Testing a value example."""
        doc = {"baz": "qux", "foo": ["bar", "qux", "baz"]}
        patch = [{"op": "test", "path": "/foo/1", "value": "qux"}]
        self.assertEqual(apply_patch(doc, patch), doc)


if __name__ == "__main__":
    unittest.main()