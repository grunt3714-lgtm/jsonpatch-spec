"""Structural tests for RFC 6902 — JavaScript Object Notation (JSON) Patch.

Tests for apply_patch itself, independent of any single operation:
the patch document must be an array of operation objects, operations are
applied in order, an unknown "op" is an error, and an empty patch is a
no-op. Every test names the RFC section it comes from.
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


class TestPatchStructure(unittest.TestCase):
    """RFC 6902 Section 4: The patch document and operation dispatch."""

    def test_section4_sequential_operations(self):
        """RFC 6902 Section 4: Operations are applied in order."""
        doc = {"foo": "bar"}
        patch = [
            {"op": "add", "path": "/baz", "value": "qux"},
            {"op": "remove", "path": "/foo"},
            {"op": "test", "path": "/baz", "value": "qux"},
        ]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"baz": "qux"})

    def test_section4_empty_patch(self):
        """RFC 6902 Section 4: An empty patch array returns the document unchanged."""
        doc = {"foo": "bar"}
        patch = []
        result = apply_patch(doc, patch)
        self.assertEqual(result, doc)

    def test_section4_empty_patch_does_not_modify(self):
        """RFC 6902 Section 4: An empty patch leaves the document object untouched."""
        doc = {"foo": "bar"}
        original = copy.deepcopy(doc)
        apply_patch(doc, [])
        self.assertEqual(doc, original)

    def test_appendixA_unknown_operation(self):
        """RFC 6902 Section 4: An unknown operation type raises."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "frobnicate", "path": "/foo", "value": "bar"}]
        )

    def test_appendixA_patch_not_an_array(self):
        """RFC 6902 Section 4: A patch that is not an array raises."""
        with self.assertRaises(PatchError):
            apply_patch({"foo": "bar"}, {"op": "add", "path": "/baz", "value": 1})

    def test_appendixA_operation_not_an_object(self):
        """RFC 6902 Section 4: A patch operation that is not an object raises."""
        with self.assertRaises(PatchError):
            apply_patch({"foo": "bar"}, ["add", "/baz", 1])

    def test_appendixA_missing_op_member(self):
        """RFC 6902 Section 4: An operation without an "op" member raises."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"path": "/baz", "value": 1}]
        )


if __name__ == "__main__":
    unittest.main()