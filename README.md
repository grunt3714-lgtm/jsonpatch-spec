# jsonpatch-spec

Pure-Python library (standard library only) implementing three IETF standards:

- **RFC 6901** — JSON Pointer
- **RFC 6902** — JSON Patch (add, remove, replace, move, copy, test)
- **RFC 7396** — JSON Merge Patch

Plus a command-line tool that applies a patch file to a document file.

## Requirements

- Python 3.11+
- No external dependencies (standard library only)

## Usage

### Library

```python
from jsonpatch_spec.pointer import Pointer
from jsonpatch_spec.patch import apply_patch
from jsonpatch_spec.merge_patch import merge_patch

# JSON Pointer (RFC 6901)
p = Pointer("/foo/bar")
value = p.resolve({"foo": {"bar": 42}})  # returns 42

# JSON Patch (RFC 6902)
doc = {"foo": "bar"}
patch = [{"op": "add", "path": "/baz", "value": "qux"}]
result = apply_patch(doc, patch)  # {"foo": "bar", "baz": "qux"}

# JSON Merge Patch (RFC 7396)
target = {"a": "b", "c": {"d": "e"}}
merge = {"a": "f", "c": {"d": None}}
result = merge_patch(target, merge)  # {"a": "f", "c": {}}
```

### CLI

```bash
# Apply a JSON Patch
python -m jsonpatch_spec document.json patch.json

# Apply a JSON Merge Patch
python -m jsonpatch_spec --merge document.json merge-patch.json

# Write result back to the document
python -m jsonpatch_spec --in-place document.json patch.json

# Pretty-print with indentation
python -m jsonpatch_spec --indent 2 document.json patch.json
```

## API contract

The tests are the specification, but the public API is fixed so that
independent tasks can build on each other:

- `jsonpatch_spec.pointer`: `Pointer(pointer_string)` with `.tokens` (list of
  unescaped reference tokens), `.resolve(document)`, and static
  `escape_token`/`unescape_token`. Invalid or unresolvable pointers raise
  `PointerError`.
- `jsonpatch_spec.patch`: `apply_patch(document, patch)` returns a new
  document; the original is never modified. Any failure (bad patch
  structure, unknown operation, failing operation) raises `PatchError` and
  leaves the original document unchanged.
- `jsonpatch_spec.merge_patch`: `merge_patch(target, patch)` returns the
  merged result; the original target is never modified.
- CLI: `python -m jsonpatch_spec [--merge] [--in-place] [--indent N] DOCUMENT PATCH`.
  Results go to stdout, errors to stderr with a nonzero exit code.

## Running the tests

The tests are the specification: every test names the RFC section it verifies.
Tests and check scripts are protected: a pull request may not edit or skip them.

```bash
# Everything (the full conformance suite)
python scripts/run_tap.py tests.test_stdlib tests.test_pointer \
  tests.test_patch_core tests.test_patch_add tests.test_patch_remove \
  tests.test_patch_replace tests.test_patch_move tests.test_patch_copy \
  tests.test_patch_test tests.test_merge_patch tests.test_cli

# One module (each maps to one task; see swarm.yaml)
python scripts/run_tap.py tests.test_pointer
python scripts/run_tap.py tests.test_patch_add
python scripts/run_tap.py tests.test_stdlib
```

Or with plain unittest:

```bash
python -m unittest discover tests -v
```

The checks run in the project's container image, which has Python 3.12 and
nothing else (no third-party packages, no network). To reproduce a check
locally:

```bash
docker run --rm -v "$PWD:/w" -w /w \
  python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 \
  python scripts/run_tap.py tests.test_pointer
```

## Checks and tasks

Every pull request must pass `stdlib-only` (required on all pull requests).
Each task's pull request must also pass the checks named under that task's
`checks:` in `swarm.yaml`:

| Task | Checks that must pass |
| --- | --- |
| implement-pointer | pointer-tests |
| implement-patch-core | patch-core-tests |
| implement-patch-add | patch-add-tests |
| implement-patch-remove | patch-remove-tests |
| implement-patch-replace | patch-replace-tests |
| implement-patch-move | patch-move-tests |
| implement-patch-copy | patch-copy-tests |
| implement-patch-test-op | patch-test-tests |
| implement-merge-patch | merge-patch-tests |
| implement-cli | cli-tests |
| conforms (goal) | pointer-tests, patch-tests, merge-patch-tests, cli-tests, all-tests |

## Project status

This project is not yet implemented. The tests in `tests/` define what must be
built:

- `tests/test_pointer.py` — RFC 6901 (JSON Pointer)
- `tests/test_patch_core.py` — RFC 6902 patch document structure and dispatch
- `tests/test_patch_add.py`, `test_patch_remove.py`, `test_patch_replace.py`,
  `test_patch_move.py`, `test_patch_copy.py`, `test_patch_test.py` —
  RFC 6902 Sections 4.1–4.6, their Appendix A error cases and Section 5 examples
- `tests/test_merge_patch.py` — RFC 7396 (JSON Merge Patch)
- `tests/test_cli.py` — Command-line tool
- `tests/test_stdlib.py` — the repository imports nothing outside the standard library

## License

MIT. See [LICENSE](LICENSE).