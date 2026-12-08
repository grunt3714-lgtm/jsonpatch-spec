"""RFC 6901 — JavaScript Object Notation (JSON) Pointer.

Implements a ``Pointer`` class per RFC 6901: parsing/escaping of
reference tokens (``tokens``), evaluation against a JSON document
(``resolve``), and token escaping helpers (``escape_token`` /
``unescape_token``).  Invalid pointers and unresolvable references raise
``PointerError``.
"""

import re


class PointerError(Exception):
    """Raised when a JSON Pointer is invalid or cannot be resolved."""
    pass


_UNESCAPE_RE = re.compile(r"~[01]")
_INDEX_DIGITS = "0123456789"


def _unescape(token):
    """Unescape '~1' -> '/' and '~0' -> '~' within a single token.

    A '~' not followed by '0' or '1' is invalid (RFC 6901 Section 3).
    """
    def repl(match):
        return "/" if match.group(0) == "~1" else "~"

    # Reject a '~' that is not part of a valid escape sequence.
    if re.search(r"~(?![01])", token):
        raise PointerError("invalid escape sequence in pointer token: %r" % (token,))
    return _UNESCAPE_RE.sub(repl, token)


class Pointer:
    """A JSON Pointer as defined in RFC 6901.

    >>> Pointer("/foo/0").tokens
    ['foo', '0']
    >>> Pointer("/foo/0").resolve({"foo": ["bar"]})
    'bar'
    """

    def __init__(self, pointer_string):
        if not isinstance(pointer_string, str):
            raise PointerError("JSON Pointer must be a string, got %r"
                               % (type(pointer_string).__name__,))
        self._string = pointer_string
        if pointer_string == "":
            self._tokens = []
        elif pointer_string.startswith("/"):
            self._tokens = [_unescape(part) for part in pointer_string[1:].split("/")]
        else:
            raise PointerError("invalid JSON Pointer (must be empty or start "
                               "with '/'): %r" % (pointer_string,))

    @property
    def tokens(self):
        """The unescaped reference tokens of this pointer (list of str)."""
        return list(self._tokens)

    @staticmethod
    def _array_index(token, length):
        """Convert an array reference token to an index, validating it.

        RFC 6901 Section 4: array indices are non-negative decimal numbers
        with no leading zeros.  '-' (the end-of-array marker from RFC 6902)
        does not reference an existing element and is not valid here.
        """
        if not token or any(ch not in _INDEX_DIGITS for ch in token):
            raise PointerError("invalid array index in pointer: %r" % (token,))
        if len(token) > 1 and token[0] == "0":
            raise PointerError("array index %r has a leading zero" % (token,))
        index = int(token)
        if index >= length:
            raise PointerError("array index %d out of range (length %d)"
                               % (index, length))
        return index

    def resolve(self, document):
        """Evaluate this pointer against ``document``.

        Returns the referenced value.  Raises PointerError if the pointer
        traverses a nonexistent member, an out-of-range or malformed array
        index, or tries to index into a scalar.
        """
        current = document
        for token in self._tokens:
            if isinstance(current, dict):
                if token not in current:
                    raise PointerError("no member %r in object" % (token,))
                current = current[token]
            elif isinstance(current, list):
                current = current[self._array_index(token, len(current))]
            else:
                raise PointerError("cannot apply reference token %r to %s"
                                   % (token, type(current).__name__))
        return current

    @staticmethod
    def escape_token(token):
        """Escape a single reference token for inclusion in a pointer string.

        '~' becomes '~0' first, then '/' becomes '~1' (RFC 6901 Section 3).
        """
        if not isinstance(token, str):
            raise PointerError("pointer token must be a string, got %r"
                               % (type(token).__name__,))
        return token.replace("~", "~0").replace("/", "~1")

    @staticmethod
    def unescape_token(token):
        """Unescape a single reference token ('~1' -> '/', '~0' -> '~')."""
        return _unescape(token)

    def __str__(self):
        return self._string

    def __repr__(self):
        return "Pointer(%r)" % (self._string,)

    def __eq__(self, other):
        if isinstance(other, Pointer):
            return self._string == other._string
        return NotImplemented

    def __hash__(self):
        return hash(self._string)