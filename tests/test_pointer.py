"""Tests for RFC 6901 — JavaScript Object Notation (JSON) Pointer.

Every test names the RFC section it comes from.
"""
import unittest
from jsonpatch_spec.pointer import Pointer, PointerError


# Document used in RFC 6901 Section 5 examples
RFC6901_DOC = {
    "foo": ["bar", "baz"],
    "": 0,
    "a/b": 1,
    "c%d": 2,
    "e^f": 3,
    "g|h": 4,
    "i\\j": 5,
    "k\"l": 6,
    " ": 7,
    "m~n": 8,
}


class TestPointerSyntax(unittest.TestCase):
    """RFC 6901 Section 2 & 3: Syntax."""

    def test_section2_empty_pointer(self):
        """RFC 6901 Section 2: The empty string is the only valid empty pointer."""
        p = Pointer("")
        self.assertEqual(str(p), "")
        self.assertEqual(p.tokens, [])

    def test_section2_simple_pointer(self):
        """RFC 6901 Section 2: A JSON pointer string is a slash-separated sequence."""
        p = Pointer("/foo")
        self.assertEqual(p.tokens, ["foo"])

    def test_section3_abnf_escaping_tilde(self):
        """RFC 6901 Section 3: '~0' represents '~'."""
        p = Pointer("/m~0n")
        self.assertEqual(p.tokens, ["m~n"])

    def test_section3_abnf_escaping_slash(self):
        """RFC 6901 Section 3: '~1' represents '/'."""
        p = Pointer("/a~1b")
        self.assertEqual(p.tokens, ["a/b"])

    def test_section3_tilde_first_escape(self):
        """RFC 6901 Section 3: ~0 and ~1 are the only valid escapes."""
        # ~2 is not valid
        with self.assertRaises(PointerError):
            Pointer("/a~2b")

    def test_section3_no_trailing_escape(self):
        """RFC 6901 Section 3: A '~' not followed by 0 or 1 is invalid."""
        with self.assertRaises(PointerError):
            Pointer("/a~")

    def test_section3_percent_not_unescaped(self):
        """RFC 6901 Section 3: Percent-encoding is NOT done in JSON Pointer."""
        # %25 should be treated literally, not as '%'
        p = Pointer("/c%d")
        self.assertEqual(p.tokens, ["c%d"])


class TestPointerEvaluation(unittest.TestCase):
    """RFC 6901 Section 4 & 5: Evaluating a JSON Pointer."""

    def test_section4_empty_pointer_returns_root(self):
        """RFC 6901 Section 4: The empty string references the whole document."""
        p = Pointer("")
        result = p.resolve(RFC6901_DOC)
        self.assertEqual(result, RFC6901_DOC)

    def test_section4_nonempty_must_start_with_slash(self):
        """RFC 6901 Section 4: A non-empty URI fragment pointer must start with '/'."""
        # In the JSON pointer form (not URI fragment), it must start with /
        with self.assertRaises(PointerError):
            Pointer("foo")

    def test_section5_example_foo(self):
        """RFC 6901 Section 5: '/foo' references the array at key 'foo'."""
        p = Pointer("/foo")
        self.assertEqual(p.resolve(RFC6901_DOC), ["bar", "baz"])

    def test_section5_example_foo_0(self):
        """RFC 6901 Section 5: '/foo/0' references the first element."""
        p = Pointer("/foo/0")
        self.assertEqual(p.resolve(RFC6901_DOC), "bar")

    def test_section5_example_empty_key(self):
        """RFC 6901 Section 5: '/' references the value at key ''."""
        p = Pointer("/")
        self.assertEqual(p.resolve(RFC6901_DOC), 0)

    def test_section5_example_escaped_slash(self):
        """RFC 6901 Section 5: '/a~1b' references key 'a/b'."""
        p = Pointer("/a~1b")
        self.assertEqual(p.resolve(RFC6901_DOC), 1)

    def test_section5_example_percent(self):
        """RFC 6901 Section 5: '/c%d' references key 'c%d'."""
        p = Pointer("/c%d")
        self.assertEqual(p.resolve(RFC6901_DOC), 2)

    def test_section5_example_caret(self):
        """RFC 6901 Section 5: '/e^f' references key 'e^f'."""
        p = Pointer("/e^f")
        self.assertEqual(p.resolve(RFC6901_DOC), 3)

    def test_section5_example_pipe(self):
        """RFC 6901 Section 5: '/g|h' references key 'g|h'."""
        p = Pointer("/g|h")
        self.assertEqual(p.resolve(RFC6901_DOC), 4)

    def test_section5_example_backslash(self):
        """RFC 6901 Section 5: '/i\\j' references key 'i\\j'."""
        p = Pointer("/i\\j")
        self.assertEqual(p.resolve(RFC6901_DOC), 5)

    def test_section5_example_quote(self):
        """RFC 6901 Section 5: '/k"l' references key 'k"l'."""
        p = Pointer('/k"l')
        self.assertEqual(p.resolve(RFC6901_DOC), 6)

    def test_section5_example_space(self):
        """RFC 6901 Section 5: '/ ' references key ' '."""
        p = Pointer("/ ")
        self.assertEqual(p.resolve(RFC6901_DOC), 7)

    def test_section5_example_tilde_escape(self):
        """RFC 6901 Section 5: '/m~0n' references key 'm~n'."""
        p = Pointer("/m~0n")
        self.assertEqual(p.resolve(RFC6901_DOC), 8)

    def test_section4_missing_key_raises(self):
        """RFC 6901 Section 4: A referenced member that does not exist is an error."""
        p = Pointer("/nonexistent")
        with self.assertRaises(PointerError):
            p.resolve(RFC6901_DOC)

    def test_section4_array_index(self):
        """RFC 6901 Section 4: Array indices are zero-based."""
        doc = {"arr": [10, 20, 30]}
        p = Pointer("/arr/1")
        self.assertEqual(p.resolve(doc), 20)

    def test_section4_array_index_out_of_range(self):
        """RFC 6901 Section 4: An array index out of range is an error."""
        doc = {"arr": [10, 20, 30]}
        p = Pointer("/arr/5")
        with self.assertRaises(PointerError):
            p.resolve(doc)

    def test_section4_negative_index_invalid(self):
        """RFC 6901 Section 4: '-1' is not a valid array index (no negative indexing)."""
        doc = {"arr": [10, 20, 30]}
        p = Pointer("/arr/-1")
        with self.assertRaises(PointerError):
            p.resolve(doc)

    def test_section4_leading_zero_index(self):
        """RFC 6901 Section 4: Leading zeros are not allowed in array indices."""
        doc = {"arr": [10, 20, 30]}
        p = Pointer("/arr/01")
        with self.assertRaises(PointerError):
            p.resolve(doc)

    def test_section4_traverse_object_with_scalar(self):
        """RFC 6901 Section 4: Cannot traverse into a scalar value."""
        p = Pointer("/foo/0/deep")
        with self.assertRaises(PointerError):
            p.resolve({"foo": ["bar"]})


class TestPointerStringRepresentation(unittest.TestCase):
    """RFC 6901 Section 3 & 6: String representation and escaping."""

    def test_section3_escape_tilde(self):
        """RFC 6901 Section 3: To build a pointer, '~' must be escaped as '~0'."""
        self.assertEqual(Pointer.escape_token("m~n"), "m~0n")

    def test_section3_escape_slash(self):
        """RFC 6901 Section 3: To build a pointer, '/' must be escaped as '~1'."""
        self.assertEqual(Pointer.escape_token("a/b"), "a~1b")

    def test_section3_escape_order(self):
        """RFC 6901 Section 3: ~0 must be done before ~1 (or vice versa, but correctly)."""
        # A token containing '~1' literally should become '~01'
        self.assertEqual(Pointer.escape_token("~1"), "~01")

    def test_section6_roundtrip(self):
        """RFC 6901 Section 6: Escaping and unescaping should roundtrip."""
        tokens = ["foo", "a/b", "m~n", "~1", " ", ""]
        for token in tokens:
            escaped = Pointer.escape_token(token)
            unescaped = Pointer.unescape_token(escaped)
            self.assertEqual(unescaped, token,
                f"Roundtrip failed for {token!r} -> {escaped!r} -> {unescaped!r}")


class TestPointerEdgeCases(unittest.TestCase):
    """Additional edge cases from RFC 6901 semantics."""

    def test_section4_null_value(self):
        """RFC 6901 Section 4: A reference to a null value returns null."""
        doc = {"key": None}
        p = Pointer("/key")
        self.assertIsNone(p.resolve(doc))

    def test_section4_false_value(self):
        """RFC 6901 Section 4: A reference to false returns false."""
        doc = {"key": False}
        p = Pointer("/key")
        self.assertFalse(p.resolve(doc))

    def test_section4_zero_value(self):
        """RFC 6901 Section 4: A reference to 0 returns 0."""
        doc = {"key": 0}
        p = Pointer("/key")
        self.assertEqual(p.resolve(doc), 0)

    def test_section4_nested_arrays(self):
        """RFC 6901 Section 4: Nested array access works."""
        doc = {"matrix": [[1, 2], [3, 4]]}
        p = Pointer("/matrix/1/0")
        self.assertEqual(p.resolve(doc), 3)

    def test_section4_index_on_object_raises(self):
        """RFC 6901 Section 4: Using an integer-like key on an object is valid if the key exists."""
        doc = {"0": "zero", "1": "one"}
        p = Pointer("/0")
        self.assertEqual(p.resolve(doc), "zero")


if __name__ == "__main__":
    unittest.main()