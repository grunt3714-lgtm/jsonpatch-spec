"""RFC 6902 — JavaScript Object Notation (JSON) Patch.

Implements the patch document structure and operation dispatch of RFC 6902
Section 4, and the six operations of Sections 4.1–4.6. Operations are applied
to a deep copy of the document, so the original is never modified and a
failing patch leaves it unchanged.
"""

import copy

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
        raise PatchError("patch must be an array of operation objects")
    operations = []
    for i, operation in enumerate(patch):
        if not isinstance(operation, dict):
            raise PatchError("operation %d is not an object" % i)
        name = operation.get("op")
        if not isinstance(name, str):
            raise PatchError("operation %d has no string \"op\" member" % i)
        if name not in _OPS:
            raise PatchError("operation %d has unknown op %r" % (i, name))
        operations.append(operation)

    result = copy.deepcopy(document)
    for i, operation in enumerate(operations):
        try:
            result = _apply_one(result, operation)
        except PatchError:
            raise
        except Exception as exc:
            raise PatchError(
                "operation %d failed: %s" % (i, exc)) from exc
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
    """Split a JSON Pointer (RFC 6901) into unescaped reference tokens."""
    if not isinstance(path, str):
        raise PatchError("path must be a string")
    if path == "":
        return []
    if not path.startswith("/"):
        raise PatchError("path must be \"\" or start with \"/\": %r" % path)
    return [_unescape_token(t) for t in path[1:].split("/")]


def _unescape_token(token):
    return token.replace("~1", "/").replace("~0", "~")


def _array_index(container, token, for_insert=False):
    """Resolve an array index token; validate against the array length."""
    if token == "-":
        if for_insert:
            return len(container)
        raise PatchError("\"-\" does not designate an existing element")
    if not (token.isascii() and token.isdigit()) or \
            (len(token) > 1 and token[0] == "0"):
        raise PatchError("invalid array index %r" % token)
    index = int(token)
    if for_insert:
        if index > len(container):
            raise PatchError("array index %d out of range" % index)
    elif index >= len(container):
        raise PatchError("array index %d out of range" % index)
    return index


def _get_parent(document, tokens):
    """Walk to the container holding the location named by tokens."""
    current = document
    for token in tokens[:-1]:
        if isinstance(current, dict):
            if token not in current:
                raise PatchError("parent member %r does not exist" % token)
            current = current[token]
        elif isinstance(current, list):
            current = current[_array_index(current, token)]
        else:
            raise PatchError("path traverses a non-container value")
    return current, tokens[-1]


def _get(document, tokens):
    """Return the value at the location named by tokens."""
    current = document
    for token in tokens:
        if isinstance(current, dict):
            if token not in current:
                raise PatchError("member %r does not exist" % token)
            current = current[token]
        elif isinstance(current, list):
            current = current[_array_index(current, token)]
        else:
            raise PatchError("path traverses a non-container value")
    return current


# --- The six operations (RFC 6902 Sections 4.1–4.6) ------------------------

def _op_add(document, operation):
    tokens = _split_pointer(operation["path"])
    if "value" not in operation:
        raise PatchError("add operation requires a \"value\" member")
    value = copy.deepcopy(operation["value"])
    if not tokens:
        return value
    parent, last = _get_parent(document, tokens)
    if isinstance(parent, dict):
        parent[last] = value
    elif isinstance(parent, list):
        parent.insert(_array_index(parent, last, for_insert=True), value)
    else:
        raise PatchError("cannot add into a non-container value")
    return document


def _op_remove(document, operation):
    tokens = _split_pointer(operation["path"])
    if not tokens:
        return None
    parent, last = _get_parent(document, tokens)
    if isinstance(parent, dict):
        if last not in parent:
            raise PatchError("member %r does not exist" % last)
        del parent[last]
    elif isinstance(parent, list):
        del parent[_array_index(parent, last)]
    else:
        raise PatchError("cannot remove from a non-container value")
    return document


def _op_replace(document, operation):
    tokens = _split_pointer(operation["path"])
    if "value" not in operation:
        raise PatchError("replace operation requires a \"value\" member")
    value = copy.deepcopy(operation["value"])
    if not tokens:
        return value
    parent, last = _get_parent(document, tokens)
    if isinstance(parent, dict):
        if last not in parent:
            raise PatchError("member %r does not exist" % last)
        parent[last] = value
    elif isinstance(parent, list):
        parent[_array_index(parent, last)] = value
    else:
        raise PatchError("cannot replace in a non-container value")
    return document


def _op_move(document, operation):
    tokens = _split_pointer(operation["path"])
    if "from" not in operation:
        raise PatchError("move operation requires a \"from\" member")
    from_tokens = _split_pointer(operation["from"])
    if not from_tokens:
        raise PatchError("move \"from\" must not be the root")
    if tokens[:len(from_tokens)] == from_tokens and \
            len(tokens) > len(from_tokens):
        raise PatchError("\"from\" must not be a proper prefix of \"path\"")
    value = _get(document, from_tokens)
    document = _op_remove(document, from_tokens)
    return _op_add(document, operation | {"value": value, "path": operation["path"]})


def _op_copy(document, operation):
    if "from" not in operation:
        raise PatchError("copy operation requires a \"from\" member")
    from_tokens = _split_pointer(operation["from"])
    value = copy.deepcopy(_get(document, from_tokens))
    return _op_add(document, operation | {"value": value})


def _op_test(document, operation):
    tokens = _split_pointer(operation["path"])
    if "value" not in operation:
        raise PatchError("test operation requires a \"value\" member")
    actual = _get(document, tokens)
    if not _json_equal(actual, operation["value"]):
        raise PatchError("test operation failed: values differ")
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