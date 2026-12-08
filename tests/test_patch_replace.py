"""Tests for the "replace" operation of RFC 6902 — JavaScript Object Notation (JSON) Patch.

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


class TestPatchReplace(unittest.TestCase):
    """RFC 6902 Section 4.3: replace."""

    def test_section43_replace_object_member(self):
        """RFC 6902 Section 4.3: Replacing the value of a member."""
        doc = {"foo": "bar", "baz": 1337}
        patch = [{"op": "replace", "path": "/baz", "value": 3.14159}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": "bar", "baz": 3.14159})

    def test_section43_replace_array_element(self):
        """RFC 6902 Section 4.3: Replacing an array element."""
        doc = {"foo": ["bar", "qux", "baz"]}
        patch = [{"op": "replace", "path": "/foo/1", "value": "xyz"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": ["bar", "xyz", "baz"]})

    def test_section43_replace_nonexistent_raises(self):
        """RFC 6902 Section 4.3: Replacing a nonexistent member raises."""
        doc = {"foo": "bar"}
        patch = [{"op": "replace", "path": "/baz", "value": "qux"}]
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)

    def test_section43_replace_root(self):
        """RFC 6902 Section 4.3: Replacing the root."""
        doc = {"foo": "bar"}
        patch = [{"op": "replace", "path": "", "value": [1, 2, 3]}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, [1, 2, 3])

    def test_section43_replace_does_not_modify_original(self):
        """RFC 6902 Section 4.3: The original document is not modified."""
        doc = {"foo": "bar"}
        original = copy.deepcopy(doc)
        patch = [{"op": "replace", "path": "/foo", "value": "baz"}]
        apply_patch(doc, patch)
        self.assertEqual(doc, original)


class TestPatchReplaceAppendixA(unittest.TestCase):
    """RFC 6902 Appendix A: "replace" error cases that must fail without modifying the document."""

    def test_appendixA_replace_nonexistent_member(self):
        """RFC 6902 Appendix A: replace a nonexistent member."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "replace", "path": "/baz", "value": 42}]
        )

    def test_appendixA_replace_nonexistent_parent(self):
        """RFC 6902 Appendix A: replace with nonexistent parent."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "replace", "path": "/baz/qux", "value": 42}]
        )

    def test_appendixA_missing_value_for_replace(self):
        """RFC 6902 Section 4.3: replace without a value member raises."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "replace", "path": "/foo"}]
        )


class TestPatchReplaceSection5(unittest.TestCase):
    """RFC 6902 Section 5: Complete examples for "replace"."""

    def test_section5_replace_value_example(self):
        """RFC 6902 Section 5: Replacing a value example."""
        doc = {"baz": "qux", "foo": "bar"}
        patch = [{"op": "replace", "path": "/baz", "value": "boo"}]
        expected = {"foo": "bar", "baz": "boo"}
        self.assertEqual(apply_patch(doc, patch), expected)


if __name__ == "__main__":
    unittest.main()