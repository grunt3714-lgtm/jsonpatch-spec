"""RFC 6902 — JavaScript Object Notation (JSON) Patch.

The tests in tests/test_patch_core.py and tests/test_patch_*.py are the
specification. This branch implements the framework and the "remove"
operation; the other operations raise PatchError.
"""
import copy

from jsonpatch_spec.pointer import Pointer, PointerError


class PatchError(Exception):
    """Raised when a JSON Patch operation fails."""
    pass


def apply_patch(document, patch):
    """Apply a JSON Patch to *document* and return the new document.

    The original document is never modified. Any failure (bad patch
    structure, unknown operation, failing operation) raises PatchError and
    leaves the original document unchanged.
    """
    if not isinstance(patch, list):
        raise PatchError("A JSON Patch must be an array of operations")
    # Work on a deep copy so the original is never modified, whether the
    # patch succeeds or fails partway through.
    result = copy.deepcopy(document)
    for operation in patch:
        if not isinstance(operation, dict):
            raise PatchError("A patch operation must be an object")
        if "op" not in operation:
            raise PatchError("A patch operation must have an 'op' member")
        op = operation["op"]
        if not isinstance(op, str):
            raise PatchError("The 'op' member must be a string")
        path = operation.get("path")
        if not isinstance(path, str):
            raise PatchError("A patch operation must have a string 'path'")
        if op == "remove":
            if path == "":
                # Removing the root replaces the document with null.
                result = None
            else:
                _remove(result, path)
        else:
            raise PatchError(f"Unsupported operation {op!r} in this branch")
    return result


def _remove(document, path):
    """RFC 6902 Section 4.2: remove the value at *path* from *document*.

    Removes an object member or an array element in place. Removing the
    root ("") replaces the document with null; the caller handles that by
    returning None from apply_patch, so here the root case raises a signal
    exception handled by apply_patch.
    """
    try:
        pointer = Pointer(path)
    except PointerError as exc:
        raise PatchError(f"Invalid path {path!r}: {exc}") from exc
    tokens = pointer.tokens
    parent_tokens, last_token = tokens[:-1], tokens[-1]
    parent = document
    for token in parent_tokens:
        parent = _child(parent, token, path)
    if isinstance(parent, dict):
        if last_token not in parent:
            raise PatchError(f"No member {last_token!r} to remove at {path!r}")
        del parent[last_token]
    elif isinstance(parent, list):
        try:
            index = Pointer._array_index(last_token, len(parent))
        except PointerError as exc:
            raise PatchError(f"Cannot remove at {path!r}: {exc}") from exc
        del parent[index]
    else:
        raise PatchError(f"Cannot remove from a scalar value at {path!r}")


def _child(container, token, path):
    """Return the value *token* references in *container*, or raise."""
    if isinstance(container, dict):
        if token in container:
            return container[token]
        raise PatchError(f"No member {token!r} in the path {path!r}")
    if isinstance(container, list):
        try:
            return container[Pointer._array_index(token, len(container))]
        except PointerError as exc:
            raise PatchError(f"Invalid array index in path {path!r}: {exc}") from exc
    raise PatchError(f"Cannot traverse into a scalar value at {path!r}")