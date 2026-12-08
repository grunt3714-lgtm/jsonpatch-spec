"""Tests for the "move" operation of RFC 6902 — JavaScript Object Notation (JSON) Patch.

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


class TestPatchMove(unittest.TestCase):
    """RFC 6902 Section 4.4: move."""

    def test_section44_move_object_member(self):
        """RFC 6902 Section 4.4: Moving a value from one location to another."""
        doc = {"foo": {"bar": "baz", "waldo": "qux"}, "qux": {"corge": "grault"}}
        patch = [{"op": "move", "from": "/foo/waldo", "path": "/qux/thud"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {
            "foo": {"bar": "baz"},
            "qux": {"corge": "grault", "thud": "qux"},
        })

    def test_section44_move_array_element_within(self):
        """RFC 6902 Section 4.4: Moving an array element within the same array."""
        doc = {"foo": ["all", "grass", "cows", "eat"]}
        patch = [{"op": "move", "from": "/foo/1", "path": "/foo/3"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"foo": ["all", "cows", "eat", "grass"]})

    def test_section44_move_from_nonexistent_raises(self):
        """RFC 6902 Section 4.4: Moving from a nonexistent location raises."""
        doc = {"foo": "bar"}
        patch = [{"op": "move", "from": "/baz", "path": "/qux"}]
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)

    def test_section44_move_to_existing_overwrites(self):
        """RFC 6902 Section 4.4: Moving to an existing location overwrites it."""
        doc = {"foo": "bar", "baz": 123}
        patch = [{"op": "move", "from": "/foo", "path": "/baz"}]
        result = apply_patch(doc, patch)
        self.assertEqual(result, {"baz": "bar"})

    def test_section44_move_does_not_modify_original(self):
        """RFC 6902 Section 4.4: The original document is not modified."""
        doc = {"foo": {"bar": "baz"}, "qux": {}}
        original = copy.deepcopy(doc)
        patch = [{"op": "move", "from": "/foo/bar", "path": "/qux/bar"}]
        apply_patch(doc, patch)
        self.assertEqual(doc, original)


class TestPatchMoveAppendixA(unittest.TestCase):
    """RFC 6902 Appendix A: "move" error cases that must fail without modifying the document."""

    def test_appendixA_move_from_nonexistent(self):
        """RFC 6902 Appendix A: move from a nonexistent location."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "move", "from": "/baz", "path": "/qux"}]
        )

    def test_appendixA_missing_from_for_move(self):
        """RFC 6902 Section 4.4: move without a from member raises."""
        assert_fails_and_unchanged(
            self,
            {"foo": "bar"},
            [{"op": "move", "path": "/baz"}]
        )


class TestPatchMoveSection5(unittest.TestCase):
    """RFC 6902 Section 5: Complete examples for "move"."""

    def test_section5_move_value_example(self):
        """RFC 6902 Section 5: Moving a value example."""
        doc = {"foo": {"bar": "baz", "waldo": "qux"}, "qux": {"corge": "grault"}}
        patch = [{"op": "move", "from": "/foo/waldo", "path": "/qux/thud"}]
        expected = {
            "foo": {"bar": "baz"},
            "qux": {"corge": "grault", "thud": "qux"},
        }
        self.assertEqual(apply_patch(doc, patch), expected)


if __name__ == "__main__":
    unittest.main()