"""RFC 6902 — JavaScript Object Notation (JSON) Patch.

Not yet implemented. See tests/test_patch_core.py and tests/test_patch_*.py
for the specification.
"""


class PatchError(Exception):
    """Raised when a JSON Patch operation fails."""
    pass


def apply_patch(document, patch):
    """Apply a JSON Patch to a document.

    Not yet implemented.
    """
    raise NotImplementedError("JSON Patch (RFC 6902) not yet implemented")