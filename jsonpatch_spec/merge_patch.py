"""RFC 7396 — JavaScript Object Notation (JSON) Merge Patch.

Implements the merge patch algorithm of Section 2. Only the standard
library is used.
"""

import copy


def merge_patch(target, patch):
    """Apply a JSON Merge Patch (RFC 7396) to a target document.

    Returns a new document; the target and the patch are not modified.

    - If the patch is not an object, it replaces the target.
    - A null value in the patch removes the corresponding key.
    - Objects are merged recursively; other values (including arrays)
      are replaced.
    """
    if not isinstance(patch, dict):
        # Section 2: a non-object patch replaces the target entirely.
        return copy.deepcopy(patch)
    if not isinstance(target, dict):
        # Section 2: if the target is not an object, start from empty.
        target = {}
    result = {}
    for key in target:
        result[key] = copy.deepcopy(target[key])
    for key, value in patch.items():
        if value is None:
            # Section 2: null removes the key.
            result.pop(key, None)
        elif isinstance(value, dict):
            # Section 2: recurse into objects.
            result[key] = merge_patch(result.get(key), value)
        else:
            # Section 2: any other value is set (arrays are replaced).
            result[key] = copy.deepcopy(value)
    return result