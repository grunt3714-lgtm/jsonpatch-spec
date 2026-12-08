"""RFC 6902 — JavaScript Object Notation (JSON) Patch.

Pure-Python implementation of the JSON Patch framework and its operations.
Currently implemented: the "add" operation (RFC 6902 Section 4.1). The
other five operations (remove, replace, move, copy, test) are not yet
implemented; see tests/test_patch_*.py for the specification.
"""
import copy

from .pointer import Pointer, PointerError


class PatchError(Exception):
    """Raised when a JSON Patch operation fails."""
    pass


def apply_patch(document, patch):
    """Apply a JSON Patch to a document and return the new document.

    ``patch`` must be a JSON array of operation objects, each with an "op"
    member naming the operation. Operations are applied in order. The
    original ``document`` is never modified: a deep copy is worked on, so a
    failing patch leaves the original document unchanged.

    Raises PatchError if the patch document is malformed or any operation
    fails.
    """
    if not isinstance(patch, list):
        raise PatchError("JSON Patch must be an array of operations")

    result = copy.deepcopy(document)
    for i, op in enumerate(patch):
        if not isinstance(op, dict):
            raise PatchError(
                "Patch operation %d must be an object" % i)
        if "op" not in op:
            raise PatchError(
                "Patch operation %d has no 'op' member" % i)
        name = op["op"]
        if not isinstance(name, str):
            raise PatchError(
                "Patch operation %d has a non-string 'op'" % i)
        if name == "add":
            result = _op_add(result, op, i)
        else:
            raise PatchError(
                "Unsupported operation %r in operation %d (not yet implemented)"
                % (name, i))
    return result


def _op_add(doc, op, index):
    """Apply one "add" operation (RFC 6902 Section 4.1) to ``doc``.

    Returns the new document. Raises PatchError without modifying ``doc``
    if the path is invalid, a parent does not exist, an array index is out
    of range, or the operation has no "value" member.
    """
    if "value" not in op:
        raise PatchError(
            "add operation %d has no 'value' member" % index)
    if "path" not in op:
        raise PatchError("add operation %d has no 'path' member" % index)
    path = op["path"]
    if not isinstance(path, str):
        raise PatchError("add operation %d has a non-string 'path'" % index)

    try:
        tokens = Pointer(path).tokens
    except PointerError as exc:
        raise PatchError("add operation %d: invalid path %r: %s"
                         % (index, path, exc))

    return _add_tokens(doc, tokens, op["value"], index, path) if tokens \
        else _add_to_root(doc, op, index)


def _add_tokens(container, tokens, value, index, path):
    """Recursively add ``value`` at ``tokens`` inside ``container``.

    Returns the new container. ``tokens`` must be non-empty; an empty path
    is handled by the caller (it replaces the whole document).
    """
    token = tokens[0]
    rest = tokens[1:]

    if isinstance(container, dict):
        if not rest:
            # RFC 6902 §4.1: adding to an existing member replaces its value.
            container[token] = value
            return container
        if token not in container:
            raise PatchError(
                "add operation %d: parent %r does not exist in path %r"
                % (index, token, path))
        child = container[token]
        if not isinstance(child, (dict, list)):
            raise PatchError(
                "add operation %d: parent %r in path %r is not an object "
                "or array" % (index, token, path))
        container[token] = _add_tokens(child, rest, value, index, path)
        return container

    if isinstance(container, list):
        if not rest:
            if token == "-":
                # RFC 6902 §4.1: "-" adds the value to the end of the array.
                container.append(value)
                return container
            position = _array_position(token, container, index, path)
            container.insert(position, value)
            return container
        position = _array_position(token, container, index, path)
        child = container[position]
        if not isinstance(child, (dict, list)):
            raise PatchError(
                "add operation %d: parent at index %r in path %r is not an "
                "object or array" % (index, token, path))
        container[position] = _add_tokens(child, rest, value, index, path)
        return container

    raise PatchError(
        "add operation %d: cannot add to path %r: container is %s"
        % (index, path, type(container).__name__))


def _array_position(token, array, index, path):
    """Parse an array insertion index and bounds-check it (RFC 6902 §4.1).

    The index must be a canonical non-negative integer and may equal the
    array length (append) but not exceed it.
    """
    if not (token.isascii() and token.isdigit()):
        raise PatchError(
            "add operation %d: invalid array index %r in path %r"
            % (index, token, path))
    if len(token) > 1 and token[0] == "0":
        raise PatchError(
            "add operation %d: invalid array index %r in path %r"
            % (index, token, path))
    position = int(token)
    if position > len(array):
        raise PatchError(
            "add operation %d: array index %d out of range in path %r "
            "(length %d)" % (index, position, path, len(array)))
    return position


def _add_to_root(doc, op, index):
    """RFC 6902 §4.1: a path of "" replaces the whole document."""
    if "value" not in op:
        raise PatchError("add operation %d has no 'value' member" % index)
    return op["value"]