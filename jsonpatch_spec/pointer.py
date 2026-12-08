"""RFC 6901 — JavaScript Object Notation (JSON) Pointer.

Implements the JSON Pointer syntax (Section 3), evaluation (Section 4)
and token escaping (Sections 3 and 6) using only the standard library.
"""

_ASCII_DIGITS = frozenset("0123456789")


class PointerError(Exception):
    """Raised when a JSON Pointer is invalid or cannot be resolved."""


def _is_array_index(token):
    """True if token is a non-negative integer without leading zeros.

    RFC 6901 Section 4: array indices are zero-based and must not have
    leading zeros; '-1' and other non-numbers are not indices.
    """
    if not token:
        return False
    if any(c not in _ASCII_DIGITS for c in token):
        return False
    if len(token) > 1 and token[0] == "0":
        return False
    return True


class Pointer:
    """A JSON Pointer as defined in RFC 6901.

    The pointer string is validated at construction time: a non-empty
    pointer must start with '/', and every reference token may only use
    the '~0' (tilde) and '~1' (slash) escape sequences.
    """

    def __init__(self, pointer_string):
        if not isinstance(pointer_string, str):
            raise PointerError(
                f"JSON Pointer must be a string, got {type(pointer_string).__name__}"
            )
        self._string = pointer_string
        if pointer_string == "":
            # The empty string is the only valid empty pointer (Section 2)
            # and references the whole document.
            self._tokens = []
        else:
            if not pointer_string.startswith("/"):
                raise PointerError(
                    f"invalid JSON Pointer {pointer_string!r}: "
                    "a non-empty pointer must start with '/'"
                )
            self._tokens = [
                self.unescape_token(token)
                for token in pointer_string[1:].split("/")
            ]

    @property
    def tokens(self):
        """The unescaped reference tokens of this pointer (a copy)."""
        return list(self._tokens)

    def resolve(self, document):
        """Evaluate this pointer against document (RFC 6901 Section 4).

        Returns the value the pointer references. Raises PointerError if
        a referenced member or array index does not exist, if a token is
        applied to a value it cannot be applied to, or if an array index
        is out of range.
        """
        current = document
        for token in self._tokens:
            if isinstance(current, dict):
                if token not in current:
                    raise PointerError(
                        f"object has no member {token!r}"
                    )
                current = current[token]
            elif isinstance(current, list):
                if not _is_array_index(token):
                    raise PointerError(
                        f"{token!r} is not a valid array index"
                    )
                index = int(token)
                if index >= len(current):
                    raise PointerError(
                        f"array index {index} is out of range "
                        f"(array has {len(current)} elements)"
                    )
                current = current[index]
            else:
                raise PointerError(
                    f"cannot reference {token!r}: the current value is "
                    "not an object or array"
                )
        return current

    @staticmethod
    def escape_token(token):
        """Escape a reference token for use in a pointer string.

        RFC 6901 Section 3: '~' becomes '~0' and '/' becomes '~1'.
        '~' must be escaped first so that '~1' in the input becomes
        '~01', not '/'.
        """
        return token.replace("~", "~0").replace("/", "~1")

    @staticmethod
    def unescape_token(token):
        """Unescape a reference token taken from a pointer string.

        RFC 6901 Section 3: '~1' means '/' and '~0' means '~'; these
        are the only valid escape sequences. A '~' not followed by '0'
        or '1' (including a trailing '~') is an error. Percent-encoding
        is not performed (Section 3 of RFC 6901 deals with URI fragment
        identifiers, not the JSON pointer syntax itself).
        """
        if not isinstance(token, str):
            raise PointerError("reference token must be a string")
        result = []
        i = 0
        while i < len(token):
            char = token[i]
            if char != "~":
                result.append(char)
                i += 1
                continue
            if i + 1 >= len(token):
                raise PointerError(
                    f"invalid escape sequence in reference token {token!r}: "
                    "'~' at end of token"
                )
            nxt = token[i + 1]
            if nxt == "0":
                result.append("~")
            elif nxt == "1":
                result.append("/")
            else:
                raise PointerError(
                    f"invalid escape sequence '~{nxt}' in reference token "
                    f"{token!r}: only '~0' and '~1' are valid"
                )
            i += 2
        return "".join(result)

    def __str__(self):
        return self._string

    def __repr__(self):
        return f"Pointer({self._string!r})"

    def __eq__(self, other):
        if isinstance(other, Pointer):
            return self._tokens == other._tokens
        return NotImplemented

    def __hash__(self):
        return hash(tuple(self._tokens))