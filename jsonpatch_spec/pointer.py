"""RFC 6901 — JavaScript Object Notation (JSON) Pointer.

Not yet implemented. See tests/test_pointer.py for the specification.
"""


class PointerError(Exception):
    """Raised when a JSON Pointer is invalid or cannot be resolved."""
    pass


class Pointer:
    """A JSON Pointer as defined in RFC 6901.

    Not yet implemented.
    """

    def __init__(self, pointer_string):
        raise NotImplementedError("JSON Pointer (RFC 6901) not yet implemented")

    def resolve(self, document):
        raise NotImplementedError("JSON Pointer (RFC 6901) not yet implemented")

    @staticmethod
    def escape_token(token):
        raise NotImplementedError("JSON Pointer (RFC 6901) not yet implemented")

    @staticmethod
    def unescape_token(token):
        raise NotImplementedError("JSON Pointer (RFC 6901) not yet implemented")