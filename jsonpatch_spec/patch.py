"""RFC 6902 — JavaScript Object Notation (JSON) Patch.

Implements apply_patch: validation of the patch document, sequential
application of the six operations (add, remove, replace, move, copy,
test) and the error cases of Appendix A. Only the standard library is
used.
"""

import copy

from jsonpatch_spec.pointer import Pointer, PointerError, _is_array_index


class PatchError(Exception):
    """Raised when a JSON Patch operation fails."""


def _parse_pointer(path):
    """Parse a JSON Pointer string, turning PointerError into PatchError."""
    if not isinstance(path, str):
        raise PatchError(f"path must be a string, got {path!r}")
    try:
        return Pointer(path).tokens
    except PointerError as exc:
        raise PatchError(f"invalid JSON Pointer {path!r}: {exc}") from exc


def _array_index(token, length, allow_append=False):
    """Return the array index for token, or None if it is invalid.

    Valid indices are 0..length-1; with allow_append, length is also
    valid (for 'add'), and '-' means the end of the array.
    """
    if token == "-" and allow_append:
        return length
    if not _is_array_index(token):
        return None
    index = int(token)
    if index > length or (index == length and not allow_append):
        return None
    return index


def _traverse(document, tokens):
    """Resolve tokens against document, raising PatchError on failure."""
    current = document
    for token in tokens:
        if isinstance(current, dict):
            if token not in current:
                raise PatchError(f"object has no member {token!r}")
            current = current[token]
        elif isinstance(current, list):
            index = _array_index(token, len(current))
            if index is None:
                raise PatchError(f"{token!r} is not a valid array index")
            current = current[index]
        else:
            raise PatchError(
                f"cannot apply reference token {token!r}: the current "
                "value is not an object or array"
            )
    return current


def _parent(document, tokens):
    """Return the container that holds the location tokens describes."""
    return _traverse(document, tokens[:-1])


def _last_token(tokens):
    return tokens[-1]


def _require_member(operation, name):
    if name not in operation:
        raise PatchError(f"operation is missing the {name!r} member")
    return operation[name]


def _op_add(document, operation):
    """RFC 6902 Section 4.1: add. Returns the (possibly new) document."""
    value = copy.deepcopy(_require_member(operation, "value"))
    tokens = _parse_pointer(operation["path"])
    if not tokens:
        # Adding to the root replaces the whole document.
        return value
    parent = _parent(document, tokens)
    token = _last_token(tokens)
    if isinstance(parent, dict):
        parent[token] = value
    elif isinstance(parent, list):
        index = _array_index(token, len(parent), allow_append=True)
        if index is None:
            raise PatchError(
                f"cannot add at index {token!r}: out of range or invalid"
            )
        parent.insert(index, value)
    else:
        raise PatchError(
            f"cannot add {token!r}: the parent is not an object or array"
        )
    return document


def _op_remove(document, operation):
    """RFC 6902 Section 4.2: remove. Returns the (possibly new) document."""
    tokens = _parse_pointer(operation["path"])
    if not tokens:
        # Removing the root replaces the document with null.
        return None
    parent = _parent(document, tokens)
    token = _last_token(tokens)
    if isinstance(parent, dict):
        if token not in parent:
            raise PatchError(f"object has no member {token!r} to remove")
        del parent[token]
    elif isinstance(parent, list):
        index = _array_index(token, len(parent))
        if index is None:
            raise PatchError(
                f"cannot remove at index {token!r}: out of range or invalid"
            )
        del parent[index]
    else:
        raise PatchError(
            f"cannot remove {token!r}: the parent is not an object or array"
        )
    return document


def _op_replace(document, operation):
    """RFC 6902 Section 4.3: replace. Returns the (possibly new) document."""
    value = copy.deepcopy(_require_member(operation, "value"))
    tokens = _parse_pointer(operation["path"])
    if not tokens:
        # Replacing the root replaces the whole document.
        return value
    parent = _parent(document, tokens)
    token = _last_token(tokens)
    if isinstance(parent, dict):
        if token not in parent:
            raise PatchError(f"object has no member {token!r} to replace")
        parent[token] = value
    elif isinstance(parent, list):
        index = _array_index(token, len(parent))
        if index is None:
            raise PatchError(
                f"cannot replace at index {token!r}: out of range or invalid"
            )
        parent[index] = value
    else:
        raise PatchError(
            f"cannot replace {token!r}: the parent is not an object or array"
        )
    return document


def _op_move(document, operation):
    """RFC 6902 Section 4.4: move. Returns the (possibly new) document."""
    from_tokens = _parse_pointer(_require_member(operation, "from"))
    value = _traverse(document, from_tokens)
    if not from_tokens:
        raise PatchError("cannot move the whole document")
    document = _op_remove(document, {"path": _rebuild(from_tokens)})
    return _op_add(document, {"path": operation["path"], "value": value})


def _op_copy(document, operation):
    """RFC 6902 Section 4.5: copy. Returns the (possibly new) document."""
    from_tokens = _parse_pointer(_require_member(operation, "from"))
    value = copy.deepcopy(_traverse(document, from_tokens))
    return _op_add(document, {"path": operation["path"], "value": value})


def _json_equal(a, b):
    """JSON equality: same type and equal value, recursively.

    RFC 6902 Section 4.6: 'true' and 1 are different values.
    """
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, dict):
        if not isinstance(b, dict) or set(a) != set(b):
            return False
        return all(_json_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        if not isinstance(b, list) or len(a) != len(b):
            return False
        return all(_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if type(a) is not type(b):
        return False
    return a == b


def _op_test(document, operation):
    """RFC 6902 Section 4.6: test. Returns the document unchanged."""
    value = _require_member(operation, "value")
    tokens = _parse_pointer(operation["path"])
    actual = _traverse(document, tokens)
    if not _json_equal(actual, value):
        raise PatchError("test operation failed: values are not equal")
    return document


_OPERATIONS = {
    "add": _op_add,
    "remove": _op_remove,
    "replace": _op_replace,
    "move": _op_move,
    "copy": _op_copy,
    "test": _op_test,
}


def _rebuild(tokens):
    """Rebuild an escaped pointer string from unescaped tokens."""
    if not tokens:
        return ""
    return "/" + "/".join(Pointer.escape_token(token) for token in tokens)


def apply_patch(document, patch):
    """Apply a JSON Patch (RFC 6902) to a document.

    Returns a new document; the original is never modified. Raises
    PatchError if the patch is malformed or an operation fails; in that
    case the original document is unchanged.
    """
    if not isinstance(patch, list):
        raise PatchError("a JSON Patch must be an array of operations")
    # Work on a deep copy so the original document is never modified and
    # a failing operation leaves it untouched.
    result = copy.deepcopy(document)
    for position, operation in enumerate(patch):
        if not isinstance(operation, dict):
            raise PatchError(
                f"operation {position} is not an object"
            )
        if "op" not in operation:
            raise PatchError(f"operation {position} has no 'op' member")
        name = operation["op"]
        if not isinstance(name, str):
            raise PatchError(
                f"operation {position} has a non-string 'op' member"
            )
        if "path" not in operation:
            raise PatchError(f"operation {position} has no 'path' member")
        if name not in _OPERATIONS:
            raise PatchError(f"unknown operation {name!r}")
        try:
            result = _OPERATIONS[name](result, operation)
        except PointerError as exc:
            raise PatchError(f"operation {position} failed: {exc}") from exc
    return result