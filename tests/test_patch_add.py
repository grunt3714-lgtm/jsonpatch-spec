"""Tests for the "add" operation of RFC 6902 — JavaScript Object Notation (JSON) Patch.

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


class TestPatchAdd(unittest.TestCase):
    """RFC 6902 Section 4.1: add."""

    def test_section41_add_object_member(self):
        """RFC 6902 Section 4.1: Adding a member to an object."""
        doc = {"foo": "bar"}
        patch = [{"op": "add", "path": "/baz", "value": "qux"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": "bar", "baz": "qux"})

    def test_section41_add_nested_object_member(self):
        """RFC 6902 Section 4.1: Adding a nested member."""
        doc = {"foo": {"bar": "baz"}}
        patch = [{"op": "add", "path": "/foo/waldo", "value": "qux"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": {"bar": "baz", "waldo": "qux"}})

    def test_section41_add_to_root(self):
        """RFC 6902 Section 4.1: Adding to the root replaces the whole document."""
        doc = {"foo": "bar"}
        patch = [{"op": "add", "path": "", "value": {"foo": "bar", "baz": "qux"}}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": "bar", "baz": "qux"})

    def test_section41_add_to_array_end(self):
        """RFC 6902 Section 4.1: Adding to the end of an array with '-'."""
        doc = {"foo": ["bar", "baz"]}
        patch = [{"op": "add", "path": "/foo/-", "value": "qux"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": ["bar", "baz", "qux"]})

    def test_section41_add_to_array_middle(self):
        """RFC 6902 Section 4.1: Adding an element in the middle of an array."""
        doc = {"foo": ["bar", "baz"]}
        patch = [{"op": "add", "path": "/foo/1", "value": "qux"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": ["bar", "qux", "baz"]})

    def test_section41_add_to_array_start(self):
        """RFC 6902 Section 4.1: Adding at the beginning of an array."""
        doc = {"foo": ["bar", "baz"]}
        patch = [{"op": "add", "path": "/foo/0", "value": "qux"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": ["qux", "bar", "baz"]})

    def test_section41_add_does_not_modify_original(self):
        """RFC 6902 Section 4.1: The original document is not modified."""
        doc = {"foo": "bar"}
        original = copy.deepcopy(doc)
        patch = [{"op": "add", "path": "/baz", "value": "qux"}]
        apply_patch(doc, patch)
        self.assertEqual(doc, original)

    def test_section41_add_overwrite_existing(self):
        """RFC 6902 Section 4.1: Adding to an existing member overwrites it."""
        doc = {"foo": "bar", "baz": "original"}
        patch = [{"op": "add", "path": "/baz", "value": "new"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": "bar", "baz": "new"})

    def test_section41_add_index_after_last_raises(self):
        """RFC 6902 Section 4.1: Adding at an index > array length raises."""
        doc = {"foo": ["bar", "baz"]}
        patch = [{"op": "add", "path": "/foo/3", "value": "qux"}]
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)


class TestPatchAddAppendixA(unittest.TestCase):
    """RFC 6902 Appendix A: "add" error cases that must fail without modifying the document."""

    def test_appendixA_add_nonexistent_parent(self):
        """RFC 6902 Appendix A: add to a path whose parent doesn't exist."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "add", "path": "/baz/qux", "value": 42}]
        )

    def test_appendixA_add_invalid_json_pointer(self):
        """RFC 6902 Appendix A: add with an invalid JSON pointer."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "add", "path": "baz", "value": 42}]
        )

    def test_appendixA_missing_value_for_add(self):
        """RFC 6902 Section 4.1: add without a value member raises."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "add", "path": "/baz"}]
        )

    def test_appendixA_array_index_out_of_range_add(self):
        """RFC 6902 Section 4.1: add at index beyond array length."""
        assert_fails_and_unchanged(
            self,
            {"foo": ["bar", "baz"]},
            [{"op": "add", "path": "/foo/5", "value": "qux"}]
        )


class TestPatchAddSection5(unittest.TestCase):
    """RFC 6902 Section 5: Complete examples for "add"."""

    def test_section5_add_object_member_example(self):
        """RFC 6902 Section 5: Adding an object member example."""
        doc = {"foo": "bar"}
        patch = [{"op": "add", "path": "/baz", "value": "qux"}]
        expected = {"baz": "qux", "foo": "bar"}
        self.assertEqual(apply_patch(doc, patch), expected)


if __name__ == "__main__":
    unittest.main()