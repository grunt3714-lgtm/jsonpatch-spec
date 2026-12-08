"""Tests for the "copy" operation of RFC 6902 — JavaScript Object Notation (JSON) Patch.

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


class TestPatchCopy(unittest.TestCase):
    """RFC 6902 Section 4.5: copy."""

    def test_section45_copy_object_member(self):
        """RFC 6902 Section 4.5: Copying a value within the document."""
        doc = {"foo": "bar"}
        patch = [{"op": "copy", "from": "/foo", "path": "/baz"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": "bar", "baz": "bar"})

    def test_section45_copy_to_existing_overwrites(self):
        """RFC 6902 Section 4.5: Copying over an existing member replaces it."""
        doc = {"foo": "bar", "baz": "original"}
        patch = [{"op": "copy", "from": "/foo", "path": "/baz"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": "bar", "baz": "bar"})

    def test_section45_copy_from_nonexistent_raises(self):
        """RFC 6902 Section 4.5: Copying from a nonexistent location raises."""
        doc = {"foo": "bar"}
        patch = [{"op": "copy", "from": "/baz", "path": "/qux"}]
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)

    def test_section45_copy_does_not_modify_original(self):
        """RFC 6902 Section 4.5: The original document is not modified."""
        doc = {"foo": "bar"}
        original = copy.deepcopy(doc)
        patch = [{"op": "copy", "from": "/foo", "path": "/baz"}]
        apply_patch(doc, patch)
        self.assertEqual(doc, original)

    def test_section45_copy_nested(self):
        """RFC 6902 Section 4.5: Copying a nested structure."""
        doc = {"foo": {"bar": ["abc", 123]}}
        patch = [{"op": "copy", "from": "/foo/bar", "path": "/foo/qux"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": {"bar": ["abc", 123], "qux": ["abc", 123]}})


class TestPatchCopyAppendixA(unittest.TestCase):
    """RFC 6902 Appendix A: "copy" error cases that must fail without modifying the document."""

    def test_appendixA_copy_from_nonexistent(self):
        """RFC 6902 Appendix A: copy from a nonexistent location."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "copy", "from": "/baz", "path": "/qux"}]
        )

    def test_appendixA_missing_from_for_copy(self):
        """RFC 6902 Section 4.5: copy without a from member raises."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "copy", "path": "/baz"}]
        )


class TestPatchCopySection5(unittest.TestCase):
    """RFC 6902 Section 5: Complete examples for "copy"."""

    def test_section5_copy_value_example(self):
        """RFC 6902 Section 5: Copying a value example."""
        doc = {"foo": "bar"}
        patch = [{"op": "copy", "from": "/foo", "path": "/baz"}]
        expected = {"foo": "bar", "baz": "bar"}
        self.assertEqual(apply_patch(doc, patch), expected)


if __name__ == "__main__":
    unittest.main()