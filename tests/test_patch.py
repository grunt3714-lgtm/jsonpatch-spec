"""Tests for RFC 6902 — JavaScript Object Notation (JSON) Patch.

Every test names the RFC section it comes from.
Includes all examples from RFC 6902 Section 4 (operations) and
Appendix A (error cases that must fail without modifying the document).
"""
import copy
import json
import unittest
from jsonpatch_spec.patch import apply_patch, PatchError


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


class TestPatchTest(unittest.TestCase):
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


class TestPatchMultipleOperations(unittest.TestCase):
    """RFC 6902 Section 4: Multiple operations applied in order."""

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


class TestPatchAppendixAErrorCases(unittest.TestCase):
    """RFC 6902 Appendix A: Error cases that must fail.

    Each operation in Appendix A must raise PatchError and leave the
    document unchanged.
    """

    def _assert_fails_and_unchanged(self, doc, patch):
        """Helper: assert patch raises and doc is unchanged."""
        doc_before = copy.deepcopy(doc)
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)
        self.assertEqual(doc, doc_before,
            "Document was modified by a failed patch operation")

    def test_appendixA_add_nonexistent_parent(self):
        """RFC 6902 Appendix A: add to a path whose parent doesn't exist."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "add", "path": "/baz/qux", "value": 42}]
        )

    def test_appendixA_add_invalid_json_pointer(self):
        """RFC 6902 Appendix A: add with an invalid JSON pointer."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "add", "path": "baz", "value": 42}]
        )

    def test_appendixA_remove_nonexistent_member(self):
        """RFC 6902 Appendix A: remove a nonexistent member."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "remove", "path": "/baz"}]
        )

    def test_appendixA_remove_nonexistent_parent(self):
        """RFC 6902 Appendix A: remove from a nonexistent parent."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "remove", "path": "/baz/qux"}]
        )

    def test_appendixA_replace_nonexistent_member(self):
        """RFC 6902 Appendix A: replace a nonexistent member."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "replace", "path": "/baz", "value": 42}]
        )

    def test_appendixA_replace_nonexistent_parent(self):
        """RFC 6902 Appendix A: replace with nonexistent parent."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "replace", "path": "/baz/qux", "value": 42}]
        )

    def test_appendixA_move_from_nonexistent(self):
        """RFC 6902 Appendix A: move from a nonexistent location."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "move", "from": "/baz", "path": "/qux"}]
        )

    def test_appendixA_copy_from_nonexistent(self):
        """RFC 6902 Appendix A: copy from a nonexistent location."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "copy", "from": "/baz", "path": "/qux"}]
        )

    def test_appendixA_test_failing(self):
        """RFC 6902 Appendix A: test with wrong value."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "test", "path": "/foo", "value": "baz"}]
        )

    def test_appendixA_test_nonexistent_path(self):
        """RFC 6902 Appendix A: test on a nonexistent path."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "test", "path": "/baz", "value": "qux"}]
        )

    def test_appendixA_unknown_operation(self):
        """RFC 6902 Section 4.4: An unknown operation type raises."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "frobnicate", "path": "/foo", "value": "bar"}]
        )

    def test_appendixA_missing_value_for_add(self):
        """RFC 6902 Section 4.1: add without a value member raises."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "add", "path": "/baz"}]
        )

    def test_appendixA_missing_value_for_replace(self):
        """RFC 6902 Section 4.3: replace without a value member raises."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "replace", "path": "/foo"}]
        )

    def test_appendixA_missing_value_for_test(self):
        """RFC 6902 Section 4.6: test without a value member raises."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "test", "path": "/foo"}]
        )

    def test_appendixA_missing_from_for_move(self):
        """RFC 6902 Section 4.4: move without a from member raises."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "move", "path": "/baz"}]
        )

    def test_appendixA_missing_from_for_copy(self):
        """RFC 6902 Section 4.5: copy without a from member raises."""
        self._assert_fails_and_unchanged(
            {"foo": "bar"},
            [{"op": "copy", "path": "/baz"}]
        )

    def test_appendixA_array_index_out_of_range_add(self):
        """RFC 6902 Section 4.1: add at index beyond array length."""
        self._assert_fails_and_unchanged(
            {"foo": ["bar", "baz"]},
            [{"op": "add", "path": "/foo/5", "value": "qux"}]
        )

    def test_appendixA_array_index_out_of_range_remove(self):
        """RFC 6902 Section 4.2: remove at index beyond array length."""
        self._assert_fails_and_unchanged(
            {"foo": ["bar", "baz"]},
            [{"op": "remove", "path": "/foo/5"}]
        )

    def test_appendixA_patch_not_an_array(self):
        """RFC 6902 Section 4: A patch that is not an array raises."""
        with self.assertRaises(PatchError):
            apply_patch({"foo": "bar"}, {"op": "add", "path": "/baz", "value": 1})

    def test_appendixA_operation_not_an_object(self):
        """RFC 6902 Section 4: A patch operation that is not an object raises."""
        with self.assertRaises(PatchError):
            apply_patch({"foo": "bar"}, ["add", "/baz", 1])


class TestPatchSection5Examples(unittest.TestCase):
    """RFC 6902 Section 5: Complete examples."""

    def test_section5_add_object_member_example(self):
        """RFC 6902 Section 5: Adding an object member example."""
        doc = {"foo": "bar"}
        patch = [{"op": "add", "path": "/baz", "value": "qux"}]
        expected = {"baz": "qux", "foo": "bar"}
        self.assertEqual(apply_patch(doc, patch), expected)

    def test_section5_remove_object_member_example(self):
        """RFC 6902 Section 5: Removing an object member example."""
        doc = {"baz": "qux", "foo": "bar"}
        patch = [{"op": "remove", "path": "/baz"}]
        expected = {"foo": "bar"}
        self.assertEqual(apply_patch(doc, patch), expected)

    def test_section5_replace_value_example(self):
        """RFC 6902 Section 5: Replacing a value example."""
        doc = {"baz": "qux", "foo": "bar"}
        patch = [{"op": "replace", "path": "/baz", "value": "boo"}]
        expected = {"foo": "bar", "baz": "boo"}
        self.assertEqual(apply_patch(doc, patch), expected)

    def test_section5_move_value_example(self):
        """RFC 6902 Section 5: Moving a value example."""
        doc = {"foo": {"bar": "baz", "waldo": "qux"}, "qux": {"corge": "grault"}}
        patch = [{"op": "move", "from": "/foo/waldo", "path": "/qux/thud"}]
        expected = {
            "foo": {"bar": "baz"},
            "qux": {"corge": "grault", "thud": "qux"},
        }
        self.assertEqual(apply_patch(doc, patch), expected)

    def test_section5_copy_value_example(self):
        """RFC 6902 Section 5: Copying a value example."""
        doc = {"foo": "bar"}
        patch = [{"op": "copy", "from": "/foo", "path": "/baz"}]
        expected = {"foo": "bar", "baz": "bar"}
        self.assertEqual(apply_patch(doc, patch), expected)

    def test_section5_test_value_example(self):
        """RFC 6902 Section 5: Testing a value example."""
        doc = {"baz": "qux", "foo": ["bar", "qux", "baz"]}
        patch = [{"op": "test", "path": "/foo/1", "value": "qux"}]
        self.assertEqual(apply_patch(doc, patch), doc)


if __name__ == "__main__":
    unittest.main()