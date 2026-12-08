"""RFC 7396 — JavaScript Object Notation (JSON) Merge Patch.

The tests in tests/test_merge_patch.py are the specification.
"""
import copy


def merge_patch(target, patch):
    """Apply a JSON Merge Patch (RFC 7396) to a target document.

    Returns the merged result as a new document; the original target and
    the patch are never modified.

    - A null value in the patch removes the key from the target.
    - Objects are merged recursively.
    - Arrays and all other values are replaced, not merged.
    - A patch that is not an object (including null) replaces the target.
    """
    if not isinstance(patch, dict):
        # A non-object patch (including null) replaces the target.
        return copy.deepcopy(patch)
    if not isinstance(target, dict):
        # Merging into a non-object target starts from an empty object.
        target = {}
    result = copy.deepcopy(target)
    for key, value in patch.items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = merge_patch(result.get(key), value)
    return result