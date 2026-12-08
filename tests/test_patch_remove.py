"""Tests for the "remove" operation of RFC 6902 — JavaScript Object Notation (JSON) Patch.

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


class TestPatchRemove(unittest.TestCase):
    """RFC 6902 Section 4.2: remove."""

    def test_section42_remove_object_member(self):
        """RFC 6902 Section 4.2: Removing a member from an object."""
        doc = {"baz": "qux", "foo": "bar"}
        patch = [{"op": "remove", "path": "/baz"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": "bar"})

    def test_section42_remove_nested(self):
        """RFC 6902 Section 4.2: Removing a nested member."""
        doc = {"foo": {"bar": "baz", "waldo": "qux"}}
        patch = [{"op": "remove", "path": "/foo/bar"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": {"waldo": "qux"}})

    def test_section42_remove_array_element(self):
        """RFC 6902 Section 4.2: Removing an element from an array."""
        doc = {"foo": ["bar", "qux", "baz"]}
        patch = [{"op": "remove", "path": "/foo/1"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": ["bar", "baz"]})

    def test_section42_remove_nonexistent_raises(self):
        """RFC 6902 Section 4.2: Removing a nonexistent member raises."""
        doc = {"foo": "bar"}
        patch = [{"op": "remove", "path": "/baz"}]
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)

    def test_section42_remove_root_replaces_with_null(self):
        """RFC 6902 Section 4.2: Removing the root replaces with null."""
        doc = {"foo": "bar"}
        patch = [{"op": "remove", "path": ""}]
        result = apply_patch(doc, patch)
        self.assertIsNone(result)

    def test_section42_remove_does_not_modify_original(self):
        """RFC 6902 Section 4.2: The original document is not modified."""
        doc = {"foo": "bar", "baz": "qux"}
        original = copy.deepcopy(doc)
        patch = [{"op": "remove", "path": "/baz"}]
        apply_patch(doc, patch)
        self.assertEqual(doc, original)


class TestPatchRemoveAppendixA(unittest.TestCase):
    """RFC 6902 Appendix A: "remove" error cases that must fail without modifying the document."""

    def test_appendixA_remove_nonexistent_member(self):
        """RFC 6902 Appendix A: remove a nonexistent member."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "remove", "path": "/baz"}]
        )

    def test_appendixA_remove_nonexistent_parent(self):
        """RFC 6902 Appendix A: remove from a nonexistent parent."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "remove", "path": "/baz/qux"}]
        )

    def test_appendixA_array_index_out_of_range_remove(self):
        """RFC 6902 Section 4.2: remove at index beyond array length."""
        assert_fails_and_unchanged(
            self,
            {"foo": ["bar", "baz"]},
            [{"op": "remove", "path": "/foo/5"}]
        )


class TestPatchRemoveSection5(unittest.TestCase):
    """RFC 6902 Section 5: Complete examples for "remove"."""

    def test_section5_remove_object_member_example(self):
        """RFC 6902 Section 5: Removing an object member example."""
        doc = {"baz": "qux", "foo": "bar"}
        patch = [{"op": "remove", "path": "/baz"}]
        expected = {"foo": "bar"}
        self.assertEqual(apply_patch(doc, patch), expected)


if __name__ == "__main__":
    unittest.main()