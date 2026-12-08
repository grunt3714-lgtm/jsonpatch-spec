"""Tests for RFC 7396 — JavaScript Object Notation (JSON) Merge Patch.

Every test names the RFC section it comes from.
"""
import copy
import unittest
from jsonpatch_spec.merge_patch import merge_patch


class TestMergePatchBasic(unittest.TestCase):
    """RFC 7396 Section 1 & 2: Basic merge patch semantics."""

    def test_section1_null_removes_key(self):
        """RFC 7396 Section 1: A null value in the patch removes the key."""
        target = {"a": "b", "c": "d"}
        patch = {"a": None}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"c": "d"})

    def test_section1_set_value(self):
        """RFC 7396 Section 1: A non-null value sets the key."""
        target = {"a": "b"}
        patch = {"a": "c"}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": "c"})

    def test_section1_add_new_key(self):
        """RFC 7396 Section 1: A new key in the patch is added."""
        target = {"a": "b"}
        patch = {"c": "d"}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": "b", "c": "d"})

    def test_section2_nested_merge(self):
        """RFC 7396 Section 2: Nested objects are merged recursively."""
        target = {"a": {"b": "c", "d": "e"}}
        patch = {"a": {"b": "f", "g": "h"}}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": {"b": "f", "d": "e", "g": "h"}})

    def test_section2_nested_null_removes(self):
        """RFC 7396 Section 2: Null in a nested patch removes the nested key."""
        target = {"a": {"b": "c", "d": "e"}}
        patch = {"a": {"b": None}}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": {"d": "e"}})

    def test_section2_deep_nesting(self):
        """RFC 7396 Section 2: Deeply nested merge."""
        target = {"a": {"b": {"c": {"d": "e", "f": "g"}}}}
        patch = {"a": {"b": {"c": {"d": None, "f": "h"}}}}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": {"b": {"c": {"f": "h"}}}})

    def test_section2_non_object_target_becomes_object(self):
        """RFC 7396 Section 2: If target is not an object and patch is, result is patch."""
        target = "foo"
        patch = {"a": "b"}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": "b"})

    def test_section2_non_object_patch_replaces(self):
        """RFC 7396 Section 2: If patch is not an object, it replaces the target."""
        target = {"a": "b"}
        patch = "foo"
        result = merge_patch(target, patch)
        self.assertEqual(result, "foo")

    def test_section2_null_patch_removes_everything(self):
        """RFC 7396 Section 2: A null patch removes the whole target."""
        target = {"a": "b"}
        patch = None
        result = merge_patch(target, patch)
        self.assertIsNone(result)

    def test_section2_array_is_not_merged(self):
        """RFC 7396 Section 2: Arrays are replaced, not merged."""
        target = {"a": [1, 2, 3]}
        patch = {"a": [4, 5]}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": [4, 5]})

    def test_section2_empty_patch_changes_nothing(self):
        """RFC 7396 Section 2: An empty patch object changes nothing."""
        target = {"a": "b", "c": "d"}
        patch = {}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": "b", "c": "d"})

    def test_section2_does_not_modify_target(self):
        """RFC 7396 Section 2: The target is not modified."""
        target = {"a": "b", "c": {"d": "e"}}
        original = copy.deepcopy(target)
        patch = {"a": "f", "c": {"d": None}}
        merge_patch(target, patch)
        self.assertEqual(target, original)


class TestMergePatchRFC7396Examples(unittest.TestCase):
    """RFC 7396 Section 3 & 7: Examples from the RFC."""

    def test_section3_example1(self):
        """RFC 7396 Section 3: First example - simple merge."""
        target = {
            "title": "Goodbye!",
            "author": {
                "givenName": "John",
                "familyName": "Doe"
            },
            "tags": ["example", "sample"],
            "content": "This document ..."
        }
        patch = {
            "title": "Hello!",
            "author": {
                "familyName": None
            },
            "tags": ["example"],
            "content": None
        }
        expected = {
            "title": "Hello!",
            "author": {
                "givenName": "John"
            },
            "tags": ["example"],
        }
        result = merge_patch(target, patch)
        self.assertEqual(result, expected)
        # Verify 'content' key is removed (null in patch)
        self.assertNotIn("content", result)

    def test_section3_example2(self):
        """RFC 7396 Section 3: Second example - adding a new nested object."""
        target = {
            "a": "b"
        }
        patch = {
            "a": "c",
            "b": "f"
        }
        expected = {
            "a": "c",
            "b": "f"
        }
        result = merge_patch(target, patch)
        self.assertEqual(result, expected)

    def test_section7_deep_merge(self):
        """RFC 7396 Section 7: Deep merge example."""
        target = {
            "object": {
                "a": "b",
                "c": {"d": "e", "f": "g"}
            }
        }
        patch = {
            "object": {
                "c": {"e": "h"},
                "a": "z"
            }
        }
        expected = {
            "object": {
                "a": "z",
                "c": {"d": "e", "f": "g", "e": "h"}
            }
        }
        result = merge_patch(target, patch)
        self.assertEqual(result, expected)


class TestMergePatchEdgeCases(unittest.TestCase):
    """Additional edge cases for RFC 7396."""

    def test_section2_patch_is_null(self):
        """RFC 7396 Section 2: Null patch removes everything."""
        target = {"a": "b", "c": "d"}
        result = merge_patch(target, None)
        self.assertIsNone(result)

    def test_section2_target_is_null_patch_is_object(self):
        """RFC 7396 Section 2: Null target with object patch returns patch."""
        target = None
        patch = {"a": "b"}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": "b"})

    def test_section2_both_null(self):
        """RFC 7396 Section 2: Both null returns null."""
        result = merge_patch(None, None)
        self.assertIsNone(result)

    def test_section2_numeric_values(self):
        """RFC 7396 Section 2: Numeric values are replaced."""
        target = {"count": 42}
        patch = {"count": 0}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"count": 0})

    def test_section2_boolean_values(self):
        """RFC 7396 Section 2: Boolean values are replaced."""
        target = {"active": True}
        patch = {"active": False}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"active": False})

    def test_section2_remove_all_keys(self):
        """RFC 7396 Section 2: Setting all keys to null results in empty object."""
        target = {"a": 1, "b": 2, "c": 3}
        patch = {"a": None, "b": None, "c": None}
        result = merge_patch(target, patch)
        self.assertEqual(result, {})

    def test_section2_mixed_types(self):
        """RFC 7396 Section 2: Mixed value types in merge."""
        target = {"str": "hello", "num": 42, "arr": [1, 2], "obj": {"k": "v"}}
        patch = {"str": "world", "num": None, "arr": [3], "obj": {"k": None}}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"str": "world", "arr": [3], "obj": {}})

    def test_section2_nested_array_replacement(self):
        """RFC 7396 Section 2: Arrays within nested objects are replaced."""
        target = {"a": {"list": [1, 2, 3]}}
        patch = {"a": {"list": [9]}}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": {"list": [9]}})

    def test_section2_object_to_scalar(self):
        """RFC 7396 Section 2: An object target replaced by a scalar patch value."""
        target = {"a": {"b": "c"}}
        patch = {"a": "scalar"}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": "scalar"})

    def test_section2_scalar_to_object(self):
        """RFC 7396 Section 2: A scalar target value replaced by an object in patch."""
        target = {"a": "scalar"}
        patch = {"a": {"b": "c"}}
        result = merge_patch(target, patch)
        self.assertEqual(result, {"a": {"b": "c"}})


if __name__ == "__main__":
    unittest.main()