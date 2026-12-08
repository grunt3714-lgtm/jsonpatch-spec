"""RFC 6902 — JavaScript Object Notation (JSON) Patch.

Implements the patch document structure and operation dispatch of RFC 6902
Section 4, and the six operations of Sections 4.1–4.6. Path parsing uses the
JSON Pointer implementation (jsonpatch_spec.pointer). Operations are applied
to a deep copy of the document, so the original is never modified and a
failing patch leaves it unchanged.
"""

import copy

from jsonpatch_spec.pointer import Pointer, PointerError

_OPS = ("add", "remove", "replace", "move", "copy", "test")


class PatchError(Exception):
    """Raised when a JSON Patch operation fails."""
    pass


def apply_patch(document, patch):
    """Apply a JSON Patch to a document and return the new document.

    The original document is never modified: operations run against a deep
    copy. Any structural problem or failing operation raises PatchError.
    """
    if not isinstance(patch, list):
        raise PatchError("A JSON Patch must be an array of operations")
    operations = []
    for i, operation in enumerate(patch):
        if not isinstance(operation, dict):
            raise PatchError("A patch operation must be an object")
        name = operation.get("op")
        if not isinstance(name, str):
            raise PatchError("A patch operation must have a string 'op' member")
        if name not in _OPS:
            raise PatchError(f"Unknown operation {name!r} in operation {i}")
        operations.append(operation)

    result = copy.deepcopy(document)
    for i, operation in enumerate(operations):
        try:
            result = _apply_one(result, operation)
        except PatchError:
            raise
        except Exception as exc:
            raise PatchError(
                f"Operation {i} failed: {exc}") from exc
    return result


def _apply_one(document, operation):
    """Apply a single validated operation; return the new document."""
    name = operation["op"]
    if name == "add":
        return _op_add(document, operation)
    if name == "remove":
        return _op_remove(document, operation)
    if name == "replace":
        return _op_replace(document, operation)
    if name == "move":
        return _op_move(document, operation)
    if name == "copy":
        return _op_copy(document, operation)
    return _op_test(document, operation)


# --- Path handling ---------------------------------------------------------

def _split_pointer(path):
    """Parse a JSON Pointer (RFC 6901) into its unescaped reference tokens."""
    if not isinstance(path, str):
        raise PatchError("A path must be a string")
    try:
        return Pointer(path).tokens
    except PointerError as exc:
        raise PatchError(str(exc)) from exc


def _array_index(container, token, for_insert=False):
    """Resolve an array index token; validate against the array length."""
    if token == "-":
        if for_insert:
            return len(container)
        raise PatchError("\"-\" does not designate an existing element")
    if not token or any(ch not in "0123456789" for ch in token) or \
            (len(token) > 1 and token[0] == "0"):
        raise PatchError(f"Invalid array index {token!r}")
    index = int(token)
    if for_insert:
        if index > len(container):
            raise PatchError(f"Array index {index} is out of range")
    elif index >= len(container):
        raise PatchError(
            f"Array index {index} is out of range (length {len(container)})")
    return index


def _get_parent(document, tokens):
    """Walk to the container holding the location named by tokens."""
    current = document
    for token in tokens[:-1]:
        if isinstance(current, dict):
            if token not in current:
                raise PatchError(f"Parent member {token!r} does not exist")
            current = current[token]
        elif isinstance(current, list):
            current = current[_array_index(current, token)]
        else:
            raise PatchError("Path traverses a non-container value")
    return current, tokens[-1]


def _get(document, tokens):
    """Return the value at the location named by tokens."""
    current = document
    for token in tokens:
        if isinstance(current, dict):
            if token not in current:
                raise PatchError(f"Member {token!r} does not exist")
            current = current[token]
        elif isinstance(current, list):
            current = current[_array_index(current, token)]
        else:
            raise PatchError("Path traverses a non-container value")
    return current


# --- The six operations (RFC 6902 Sections 4.1–4.6) ------------------------

def _op_add(document, operation):
    """RFC 6902 Section 4.1: add a value at path."""
    tokens = _split_pointer(operation["path"])
    if "value" not in operation:
        raise PatchError("The add operation requires a 'value' member")
    value = copy.deepcopy(operation["value"])
    if not tokens:
        return value
    parent, last = _get_parent(document, tokens)
    if isinstance(parent, dict):
        parent[last] = value
    elif isinstance(parent, list):
        parent.insert(_array_index(parent, last, for_insert=True), value)
    else:
        raise PatchError("Cannot add into a non-container value")
    return document


def _op_remove(document, operation):
    """RFC 6902 Section 4.2: remove the value at path."""
    tokens = _split_pointer(operation["path"])
    if not tokens:
        # Removing the root replaces the document with null.
        return None
    parent, last = _get_parent(document, tokens)
    if isinstance(parent, dict):
        if last not in parent:
            raise PatchError(f"Member {last!r} does not exist")
        del parent[last]
    elif isinstance(parent, list):
        del parent[_array_index(parent, last)]
    else:
        raise PatchError("Cannot remove from a non-container value")
    return document


def _op_replace(document, operation):
    """RFC 6902 Section 4.3: replace the value at path."""
    tokens = _split_pointer(operation["path"])
    if "value" not in operation:
        raise PatchError("The replace operation requires a 'value' member")
    value = copy.deepcopy(operation["value"])
    if not tokens:
        return value
    parent, last = _get_parent(document, tokens)
    if isinstance(parent, dict):
        if last not in parent:
            raise PatchError(f"Member {last!r} does not exist")
        parent[last] = value
    elif isinstance(parent, list):
        parent[_array_index(parent, last)] = value
    else:
        raise PatchError("Cannot replace in a non-container value")
    return document


def _op_move(document, operation):
    """RFC 6902 Section 4.4: move the value at 'from' to 'path'."""
    tokens = _split_pointer(operation["path"])
    if "from" not in operation:
        raise PatchError("The move operation requires a 'from' member")
    from_tokens = _split_pointer(operation["from"])
    if not from_tokens:
        raise PatchError("The move 'from' location must not be the root")
    if len(tokens) > len(from_tokens) and \
            tokens[:len(from_tokens)] == from_tokens:
        raise PatchError("'from' must not be a proper prefix of 'path'")
    value = _get(document, from_tokens)
    document = _op_remove(document, {"path": operation["from"]})
    return _op_add(document, {"path": operation["path"], "value": value})


def _op_copy(document, operation):
    """RFC 6902 Section 4.5: copy the value at 'from' to 'path'."""
    if "from" not in operation:
        raise PatchError("The copy operation requires a 'from' member")
    from_tokens = _split_pointer(operation["from"])
    value = copy.deepcopy(_get(document, from_tokens))
    return _op_add(document, {"path": operation["path"], "value": value})


def _op_test(document, operation):
    """RFC 6902 Section 4.6: succeed iff the value at path equals value."""
    tokens = _split_pointer(operation["path"])
    if "value" not in operation:
        raise PatchError("The test operation requires a 'value' member")
    actual = _get(document, tokens)
    if not _json_equal(actual, operation["value"]):
        raise PatchError("The test operation failed: values differ")
    return document


def _json_equal(a, b):
    """JSON equality: same JSON type, and equal for containers and scalars."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, dict) or isinstance(b, dict):
        if not (isinstance(a, dict) and isinstance(b, dict)):
            return False
        return a.keys() == b.keys() and \
            all(_json_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) or isinstance(b, list):
        if not (isinstance(a, list) and isinstance(b, list)):
            return False
        return len(a) == len(b) and \
            all(_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    return type(a) is type(b) and a == b