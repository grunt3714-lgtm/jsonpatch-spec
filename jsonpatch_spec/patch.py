"""RFC 6902 — JavaScript Object Notation (JSON) Patch.

Implements the "replace" operation (RFC 6902 Section 4.3) on top of
jsonpatch_spec.pointer. The other operations are not yet implemented.

See tests/test_patch_core.py and tests/test_patch_*.py for the
specification.
"""
import copy

from .pointer import Pointer, PointerError


def _is_ascii_decimal(token):
    """True if ``token`` is a non-empty run of ASCII decimal digits."""
    return bool(token) and all(c in "0123456789" for c in token)


class PatchError(Exception):
    """Raised when a JSON Patch operation fails."""
    pass


def apply_patch(document, patch):
    """Apply a JSON Patch to a document.

    Returns a new document; the original is never modified. Any failure
    (bad patch structure, unknown or unsupported operation, failing
    operation) raises PatchError and leaves the original document
    unchanged.
    """
    if not isinstance(patch, list):
        raise PatchError("a patch document must be a JSON array")

    result = copy.deepcopy(document)
    for i, operation in enumerate(patch):
        result = _apply_operation(result, operation, i)
    return result


def _apply_operation(document, operation, index):
    """Apply one patch operation to ``document`` and return the new document."""
    if not isinstance(operation, dict):
        raise PatchError(f"operation {index} must be an object")
    if "op" not in operation:
        raise PatchError(f"operation {index} is missing the 'op' member")
    if "path" not in operation:
        raise PatchError(f"operation {index} is missing the 'path' member")
    op = operation["op"]
    path = operation["path"]
    if not isinstance(op, str):
        raise PatchError(f"operation {index} has a non-string 'op'")
    if not isinstance(path, str):
        raise PatchError(f"operation {index} has a non-string 'path'")

    if op == "replace":
        return _op_replace(document, operation, index)

    raise PatchError(f"operation {index} uses unsupported operation {op!r}")


def _op_replace(document, operation, index):
    """RFC 6902 Section 4.3: replace."""
    if "value" not in operation:
        raise PatchError(f"operation {index} ('replace') is missing the 'value' member")
    value = operation["value"]

    try:
        pointer = Pointer(operation["path"])
    except PointerError as exc:
        raise PatchError(f"operation {index}: invalid path: {exc}") from exc

    tokens = pointer.tokens
    if not tokens:
        # The empty pointer replaces the whole document.
        return copy.deepcopy(value)

    # Walk to the parent of the final token.
    parent = document
    for token in tokens[:-1]:
        if isinstance(parent, dict):
            if token not in parent:
                raise PatchError(
                    f"operation {index}: cannot replace "
                    f"{operation['path']!r}: no member {token!r}"
                )
            parent = parent[token]
        elif isinstance(parent, list):
            idx = _existing_array_index(parent, token, operation["path"], index)
            parent = parent[idx]
        else:
            raise PatchError(
                f"operation {index}: cannot replace {operation['path']!r}: "
                f"intermediate value is not an object or array"
            )

    token = tokens[-1]
    if isinstance(parent, dict):
        if token not in parent:
            raise PatchError(
                f"operation {index}: cannot replace {operation['path']!r}: "
                f"no member {token!r}"
            )
        parent[token] = copy.deepcopy(value)
    elif isinstance(parent, list):
        idx = _existing_array_index(parent, token, operation["path"], index)
        parent[idx] = copy.deepcopy(value)
    else:
        raise PatchError(
            f"operation {index}: cannot replace {operation['path']!r}: "
            f"parent is not an object or array"
        )
    return document


def _existing_array_index(container, token, path, index):
    """Return the array index ``token`` names in ``container``, or raise."""
    # RFC 6901: only non-negative decimals without leading zeros index an
    # array; "-" is not a valid index for replace.
    if not _is_ascii_decimal(token) or (len(token) > 1 and token[0] == "0"):
        raise PatchError(
            f"operation {index}: cannot replace {path!r}: "
            f"invalid array index {token!r}"
        )
    idx = int(token)
    if idx >= len(container):
        raise PatchError(
            f"operation {index}: cannot replace {path!r}: "
            f"array index {idx} out of range"
        )
    return idx