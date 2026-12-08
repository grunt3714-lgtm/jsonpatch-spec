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

## Running the tests

The tests are the specification: every test names the RFC section it verifies.

```bash
# Run all tests
python scripts/run_tap.py tests.test_pointer tests.test_patch tests.test_merge_patch tests.test_cli

# Run a specific test module
python scripts/run_tap.py tests.test_pointer
```

Or with plain unittest:

```bash
python -m unittest discover tests -v
```

## Project status

This project is not yet implemented. The tests in `tests/` define what must be
built. Each test file corresponds to one RFC:

- `tests/test_pointer.py` — RFC 6901 (JSON Pointer)
- `tests/test_patch.py` — RFC 6902 (JSON Patch)
- `tests/test_merge_patch.py` — RFC 7396 (JSON Merge Patch)
- `tests/test_cli.py` — Command-line tool

## License

MIT. See [LICENSE](LICENSE).