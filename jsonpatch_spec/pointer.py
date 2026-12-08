"""RFC 6901 — JavaScript Object Notation (JSON) Pointer.

The tests in tests/test_pointer.py are the specification.
"""

_ARRAY_INDEX_DIGITS = "0123456789"


class PointerError(Exception):
    """Raised when a JSON Pointer is invalid or cannot be resolved."""
    pass


class Pointer:
    """A JSON Pointer as defined in RFC 6901."""

    def __init__(self, pointer_string):
        if not isinstance(pointer_string, str):
            raise PointerError("JSON Pointer must be a string")
        if pointer_string == "":
            tokens = []
        elif not pointer_string.startswith("/"):
            raise PointerError(
                "A non-empty JSON Pointer must start with '/'"
            )
        else:
            tokens = [
                self.unescape_token(token)
                for token in pointer_string[1:].split("/")
            ]
        self._tokens = tokens

    @property
    def tokens(self):
        """The unescaped reference tokens of this pointer."""
        return list(self._tokens)

    def resolve(self, document):
        """Return the value in *document* this pointer references.

        Raises PointerError if the pointer cannot be resolved.
        """
        value = document
        for token in self._tokens:
            value = self._resolve_token(value, token)
        return value

    @staticmethod
    def _resolve_token(value, token):
        if isinstance(value, dict):
            if token in value:
                return value[token]
            raise PointerError(f"Object has no member {token!r}")
        if isinstance(value, list):
            index = Pointer._array_index(token, len(value))
            return value[index]
        raise PointerError(f"Cannot reference {token!r} in a scalar value")

    @staticmethod
    def _array_index(token, length):
        """Convert an array reference token to an index, validating it."""
        if not token or any(ch not in _ARRAY_INDEX_DIGITS for ch in token):
            raise PointerError(f"Invalid array index {token!r}")
        if len(token) > 1 and token[0] == "0":
            raise PointerError(f"Array index {token!r} has a leading zero")
        index = int(token)
        if index >= length:
            raise PointerError(
                f"Array index {index} is out of range (length {length})"
            )
        return index

    def __str__(self):
        if not self._tokens:
            return ""
        return "/" + "/".join(self.escape_token(token) for token in self._tokens)

    def __repr__(self):
        return f"Pointer({str(self)!r})"

    @staticmethod
    def escape_token(token):
        """Escape '~' as '~0' and '/' as '~1' (RFC 6901 Section 3)."""
        return token.replace("~", "~0").replace("/", "~1")

    @staticmethod
    def unescape_token(token):
        """Unescape '~1' as '/' and '~0' as '~' (RFC 6901 Section 4).

        The order matters: '~1' is replaced before '~0' so that a literal
        '~1' (escaped as '~01') unescapes to '~1', not '/'.
        """
        if "~" in token:
            # Validate that '~' is always followed by '0' or '1'.
            i = 0
            while True:
                i = token.find("~", i)
                if i == -1:
                    break
                if i + 1 >= len(token) or token[i + 1] not in "01":
                    raise PointerError(
                        f"Invalid escape in reference token {token!r}"
                    )
                i += 2
        return token.replace("~1", "/").replace("~0", "~")