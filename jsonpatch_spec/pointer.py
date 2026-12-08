"""RFC 6901 — JavaScript Object Notation (JSON) Pointer.

A pure-Python implementation of JSON Pointer. A Pointer evaluates against
Python values parsed from JSON: dict (object), list (array), str, int,
float, bool and None (null).
"""


class PointerError(Exception):
    """Raised when a JSON Pointer is invalid or cannot be resolved."""
    pass


class Pointer:
    """A JSON Pointer as defined in RFC 6901.

    ``Pointer("")`` is the root pointer and resolves to the document itself.
    Any other pointer must start with "/" and consists of "/"-separated
    reference tokens; each token is unescaped ("~1" -> "/", "~0" -> "~")
    before it is evaluated against the document.
    """

    def __init__(self, pointer_string):
        if not isinstance(pointer_string, str):
            raise PointerError(
                "JSON Pointer must be a string, got %r" % type(pointer_string).__name__)
        if pointer_string == "":
            self.tokens = []
        elif pointer_string.startswith("/"):
            self.tokens = [
                self.unescape_token(t) for t in pointer_string.split("/")[1:]
            ]
        else:
            raise PointerError(
                "Invalid JSON Pointer %r: must be empty or start with '/'"
                % pointer_string)

    def resolve(self, document):
        """Evaluate this pointer against ``document``.

        Returns the value the pointer refers to, or the document itself for
        the empty pointer. Raises PointerError if a reference token cannot
        be resolved (missing object member, non-array/non-object container,
        malformed or out-of-range array index).
        """
        value = document
        for token in self.tokens:
            value = _resolve_token(value, token)
        return value

    @staticmethod
    def escape_token(token):
        """Escape a reference token for use in a JSON Pointer (RFC 6901 §3).

        "~" becomes "~0" and "/" becomes "~1".
        """
        if not isinstance(token, str):
            raise PointerError("Reference token must be a string")
        return token.replace("~", "~0").replace("/", "~1")

    @staticmethod
    def unescape_token(token):
        """Unescape a reference token (RFC 6901 §4).

        "~1" becomes "/" and "~0" becomes "~". A "~" not followed by "0" or
        "1" is an invalid escape.
        """
        if not isinstance(token, str):
            raise PointerError("Reference token must be a string")
        out = []
        i = 0
        while i < len(token):
            ch = token[i]
            if ch == "~":
                if i + 1 >= len(token):
                    raise PointerError(
                        "Invalid escape at end of reference token %r" % token)
                nxt = token[i + 1]
                if nxt == "0":
                    out.append("~")
                elif nxt == "1":
                    out.append("/")
                else:
                    raise PointerError(
                        "Invalid escape sequence '~%s' in reference token %r"
                        % (nxt, token))
                i += 2
            else:
                out.append(ch)
                i += 1
        return "".join(out)


def _resolve_token(value, token):
    """Resolve one unescaped reference token against a JSON value."""
    if isinstance(value, dict):
        if token in value:
            return value[token]
        raise PointerError("Object has no member %r" % token)
    if isinstance(value, list):
        if token == "-":
            # RFC 6901 §4: "-" refers to the (nonexistent) element after the
            # last element; it is only meaningful as an insertion position
            # in JSON Patch, never resolvable for reading.
            raise PointerError("'-' does not resolve against an array")
        if not _is_array_index(token):
            raise PointerError("Invalid array index %r" % token)
        index = int(token)
        if index >= len(value):
            raise PointerError(
                "Array index %d out of range (length %d)" % (index, len(value)))
        return value[index]
    raise PointerError(
        "Cannot descend into %s with token %r" % (type(value).__name__, token))


def _is_array_index(token):
    """True if ``token`` is a valid, canonical JSON array index (RFC 6901 §4).

    A valid index is a decimal string of digits with no leading zero unless
    the value is exactly "0", and no sign.
    """
    if not (token.isascii() and token.isdigit()):
        return False
    if len(token) > 1 and token[0] == "0":
        return False
    return True