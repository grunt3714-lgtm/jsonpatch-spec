"""RFC 6902 — JavaScript Object Notation (JSON) Patch.

The tests in tests/test_patch_core.py and tests/test_patch_*.py are the
specification. This branch implements the framework, the "add",
"remove", "replace", "move", "copy" and "test" operations; the other
operations raise PatchError.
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
    # One-element holder so an "add" at the root (path "") can replace the
    # whole document.
    holder = [result]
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
        if op == "add":
            if "value" not in operation:
                raise PatchError("An 'add' operation must have a 'value' member")
            holder[0] = _add(holder[0], operation["value"], path)
        elif op == "remove":
            if path == "":
                # Removing the root replaces the document with null.
                holder[0] = None
            else:
                _remove(holder[0], path)
        elif op == "replace":
            if "value" not in operation:
                raise PatchError(
                    "A 'replace' operation must have a 'value' member")
            if path == "":
                # Replacing the root replaces the whole document.
                holder[0] = operation["value"]
            else:
                _replace(holder[0], operation["value"], path)
        elif op == "copy":
            if "from" not in operation:
                raise PatchError(
                    "A 'copy' operation must have a 'from' member")
            from_path = operation["from"]
            if not isinstance(from_path, str):
                raise PatchError(
                    "The 'from' member of a 'copy' must be a string")
            # RFC 6902 Section 4.5: the value at "from" is copied (deep
            # copy) and added at "path". A nonexistent "from" or a failing
            # add raises PatchError; the original document is untouched.
            value = copy.deepcopy(_get(holder[0], from_path))
            holder[0] = _add(holder[0], value, path)
        elif op == "test":
            if "value" not in operation:
                raise PatchError(
                    "A 'test' operation must have a 'value' member")
            _test(holder[0], path, operation["value"])
        elif op == "move":
            if "from" not in operation:
                raise PatchError(
                    "A 'move' operation must have a 'from' member")
            from_path = operation["from"]
            if not isinstance(from_path, str):
                raise PatchError(
                    "A 'move' operation must have a string 'from'")
            # RFC 6902 Section 4.4: logically a "remove" at "from"
            # followed by an "add" at "path", on the working copy. The
            # value is read first so a nonexistent "from" fails before
            # anything is removed.
            value = _get(holder[0], from_path)
            if from_path == "":
                holder[0] = None
            else:
                _remove(holder[0], from_path)
            holder[0] = _add(holder[0], value, path)
        else:
            raise PatchError(f"Unsupported operation {op!r} in this branch")
    return holder[0]


def _add(container, value, path):
    """RFC 6902 Section 4.1: add *value* into *container* and return it.

    *container* is the working document (possibly already replaced by an
    earlier root add). *position_token* is the last, unescaped reference
    token; the parent is resolved through the tokens before it by walking
    containers in place. Objects get a member added or overwritten, arrays
    get an element inserted ("-" appends), and any invalid path, missing
    parent or out-of-range index raises PatchError.
    """
    try:
        tokens = Pointer(path).tokens
    except PointerError as exc:
        raise PatchError(f"Invalid path {path!r}: {exc}") from exc
    if not tokens:
        # Adding to the root replaces the whole document.
        return value
    return _add_at_token(container, tokens, value, path)


def _add_at_token(container, tokens, value, path):
    """Insert *value* at *tokens* inside *container*; returns the container.

    *tokens* is a non-empty list of unescaped reference tokens.
    """
    token = tokens[0]
    rest = tokens[1:]
    if isinstance(container, dict):
        if not rest:
            # Adding to an existing member overwrites its value.
            container[token] = value
            return container
        if token not in container:
            raise PatchError(f"No member {token!r} in the path {path!r}")
        child = container[token]
        if not isinstance(child, (dict, list)):
            raise PatchError(f"Cannot add into a scalar value at {path!r}")
        container[token] = _add_at_token(child, rest, value, path)
        return container
    if isinstance(container, list):
        if token == "-":
            if rest:
                raise PatchError(
                    f"Cannot traverse past '-' in the path {path!r}")
            container.append(value)
            return container
        position = _insert_position(token, len(container), path)
        if not rest:
            container.insert(position, value)
            return container
        child = container[position]
        if not isinstance(child, (dict, list)):
            raise PatchError(f"Cannot add into a scalar value at {path!r}")
        container[position] = _add_at_token(child, rest, value, path)
        return container
    raise PatchError(f"Cannot add to a scalar value at {path!r}")


def _insert_position(token, length, path):
    """Validate an array insertion index for "add" (RFC 6902 Section 4.1).

    Returns the integer index; it may equal *length* (append) but not
    exceed it. "-" is handled by the caller and must not reach here.
    """
    if not token or any(ch not in "0123456789" for ch in token):
        raise PatchError(f"Invalid array index {token!r} in the path {path!r}")
    if len(token) > 1 and token[0] == "0":
        raise PatchError(f"Array index {token!r} has a leading zero")
    index = int(token)
    if index > length:
        raise PatchError(
            f"Array index {index} is out of range in the path {path!r} "
            f"(length {length})"
        )
    return index


def _test(document, path, value):
    """RFC 6902 Section 4.6: the value at *path* must equal *value*.

    The comparison is JSON equality: the values must have the same JSON
    type (a boolean is not a number, a number is not a string) and equal
    content.  Raises PatchError when the path does not exist or the value
    differs; the document is never modified.
    """
    try:
        actual = Pointer(path).resolve(document)
    except PointerError as exc:
        raise PatchError(f"Cannot test at {path!r}: {exc}") from exc
    if not _json_equal(actual, value):
        raise PatchError(
            f"Test failed at {path!r}: {actual!r} does not equal {value!r}")


def _json_equal(a, b):
    """Return True if *a* and *b* are equal as JSON values.

    JSON types are distinct: booleans are not numbers (Python's
    ``True == 1`` must not leak in), numbers are not strings, and
    null equals only null.  Numbers compare numerically, so 1 equals
    1.0.  Objects and arrays compare recursively.
    """
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, dict) and isinstance(b, dict):
        return (a.keys() == b.keys()
                and all(_json_equal(a[key], b[key]) for key in a))
    if isinstance(a, list) and isinstance(b, list):
        return (len(a) == len(b)
                and all(_json_equal(x, y) for x, y in zip(a, b)))
    return False


def _get(document, path):
    """Return the value at *path* in *document*, or raise PatchError.

    Used by "move" to read the value before removing it; a path that does
    not exist raises PatchError and leaves the document unchanged.
    """
    try:
        return Pointer(path).resolve(document)
    except PointerError as exc:
        raise PatchError(f"No value at {path!r}: {exc}") from exc


def _replace(container, value, path):
    """RFC 6902 Section 4.3: replace the value at *path* with *value*.

    *container* is the working document; *path* is non-empty (the root
    case is handled by the caller). The target must already exist: a
    nonexistent member, a missing parent, an out-of-range or malformed
    array index, or a scalar along the way raises PatchError. Replacing
    never changes the structure of the document, only the value at the
    referenced location.
    """
    try:
        tokens = Pointer(path).tokens
    except PointerError as exc:
        raise PatchError(f"Invalid path {path!r}: {exc}") from exc
    parent_tokens, last_token = tokens[:-1], tokens[-1]
    parent = container
    for token in parent_tokens:
        parent = _child(parent, token, path)
    if isinstance(parent, dict):
        if last_token not in parent:
            raise PatchError(
                f"No member {last_token!r} to replace at {path!r}")
        parent[last_token] = value
    elif isinstance(parent, list):
        try:
            index = Pointer._array_index(last_token, len(parent))
        except PointerError as exc:
            raise PatchError(
                f"Cannot replace at {path!r}: {exc}") from exc
        parent[index] = value
    else:
        raise PatchError(
            f"Cannot replace within a scalar value at {path!r}")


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