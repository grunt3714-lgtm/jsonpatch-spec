"""RFC 7396 — JavaScript Object Notation (JSON) Merge Patch.

See tests/test_merge_patch.py for the specification.
"""
import copy


def merge_patch(target, patch):
    """Apply a JSON Merge Patch to *target* and return the result.

    The original target is never modified. Per RFC 7396:

    - If *patch* is not an object (including null), it replaces the
      target entirely.
    - A null member value removes that member from the result.
    - An object member value is merged recursively; a missing or
      non-object target member is treated as an empty object.
    - Any other value (scalar or array) is set as-is.
    """
    if not isinstance(patch, dict):
        # RFC 7396 Section 1: a non-object patch (including null) replaces
        # the whole target.
        return copy.deepcopy(patch)
    if not isinstance(target, dict):
        # RFC 7396 Section 2: merging into a non-object starts from empty.
        target = {}
    result = dict(target)
    for key, value in patch.items():
        if value is None:
            result.pop(key, None)
        elif isinstance(value, dict):
            result[key] = merge_patch(target.get(key), value)
        else:
            result[key] = copy.deepcopy(value)
    return result