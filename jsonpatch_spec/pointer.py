"""RFC 6901 — JavaScript Object Notation (JSON) Pointer.

See tests/test_pointer.py for the specification.
"""


class PointerError(Exception):
    """Raised when a JSON Pointer is invalid or cannot be resolved."""
    pass


def _is_ascii_decimal(token):
    """True if ``token`` is a non-empty run of ASCII decimal digits."""
    return bool(token) and all(c in "0123456789" for c in token)


class Pointer:
    """A JSON Pointer as defined in RFC 6901.

    The empty string points at the whole document; otherwise the pointer
    is a sequence of ``/``-separated reference tokens, each unescaped
    with ``~1`` -> ``/`` and ``~0`` -> ``~`` (in that order).
    """

    def __init__(self, pointer_string):
        if not isinstance(pointer_string, str):
            raise PointerError("JSON Pointer must be a string")
        if pointer_string == "":
            self._tokens = []
        elif pointer_string.startswith("/"):
            self._tokens = []
            for raw in pointer_string[1:].split("/"):
                self._check_escapes(raw)
                self._tokens.append(self.unescape_token(raw))
        else:
            raise PointerError(
                f"invalid JSON Pointer: {pointer_string!r} "
                "(must be empty or start with '/')"
            )

    @property
    def tokens(self):
        """The unescaped reference tokens (empty list for the whole document)."""
        return list(self._tokens)

    def resolve(self, document):
        """Resolve this pointer against ``document``.

        Returns the referenced value. Raises PointerError if the pointer
        does not resolve (missing member, bad or out-of-range array index).
        """
        current = document
        for token in self._tokens:
            current = self._resolve_token(current, token)
        return current

    @staticmethod
    def _check_escapes(raw):
        """RFC 6901 Section 3: ~0 and ~1 are the only valid escapes."""
        i = 0
        while True:
            i = raw.find("~", i)
            if i == -1:
                return
            if raw[i + 1:i + 2] not in ("0", "1"):
                raise PointerError(
                    f"invalid escape in reference token {raw!r}: "
                    "'~' must be followed by '0' or '1'"
                )
            i += 2

    @staticmethod
    def _resolve_token(container, token):
        if isinstance(container, dict):
            if token in container:
                return container[token]
            raise PointerError(f"object has no member {token!r}")
        if isinstance(container, list):
            index = Pointer._array_index(token, len(container))
            return container[index]
        raise PointerError(f"cannot apply reference token {token!r} to a scalar")

    @staticmethod
    def _array_index(token, length):
        # RFC 6901 Section 4: array indices are non-negative decimals
        # without leading zeros; "-" never identifies an element.
        if not _is_ascii_decimal(token) or (len(token) > 1 and token[0] == "0"):
            raise PointerError(f"invalid array index token {token!r}")
        index = int(token)
        if index >= length:
            raise PointerError(
                f"array index {index} out of range (length {length})"
            )
        return index

    @staticmethod
    def escape_token(token):
        """Escape a single reference token (RFC 6901 Section 3)."""
        if not isinstance(token, str):
            raise PointerError("reference token must be a string")
        return token.replace("~", "~0").replace("/", "~1")

    @staticmethod
    def unescape_token(token):
        """Unescape a single reference token (RFC 6901 Section 4).

        ``~1`` is decoded before ``~0`` so that ``~01`` unescapes to ``~1``.
        """
        if not isinstance(token, str):
            raise PointerError("reference token must be a string")
        return token.replace("~1", "/").replace("~0", "~")