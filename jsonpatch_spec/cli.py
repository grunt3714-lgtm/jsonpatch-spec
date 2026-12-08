"""CLI entry point for jsonpatch_spec.

Usage:
    python -m jsonpatch_spec [--merge] [--in-place] [--indent N] DOCUMENT PATCH

Reads a JSON document and a JSON Patch (or, with --merge, a JSON Merge
Patch), applies it, and prints the result to stdout. With --in-place the
result is written back to the document file. Errors go to stderr with a
nonzero exit code and nothing is written to stdout.

See tests/test_cli.py for the specification.
"""
import argparse
import json
import sys

from jsonpatch_spec.merge_patch import merge_patch
from jsonpatch_spec.patch import PatchError, apply_patch

USAGE_ERROR = 1


def _fail(message):
    """Print an error to stderr and return the usage-error exit code."""
    print(f"jsonpatch_spec: error: {message}", file=sys.stderr)
    return USAGE_ERROR


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="jsonpatch_spec",
        description="Apply a JSON Patch (RFC 6902) or, with --merge, a "
        "JSON Merge Patch (RFC 7396) to a JSON document.",
    )
    parser.add_argument(
        "--merge",
        action="store_true",
        help="treat PATCH as a JSON Merge Patch (RFC 7396) instead of a JSON Patch",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="write the result back to the document file",
    )
    parser.add_argument(
        "--indent",
        type=int,
        default=None,
        metavar="N",
        help="pretty-print the result with this indentation",
    )
    parser.add_argument("document", help="path to the JSON document")
    parser.add_argument("patch", help="path to the JSON Patch (or Merge Patch) file")
    args = parser.parse_args(argv)

    if args.indent is not None and args.indent < 0:
        return _fail("--indent must not be negative")

    try:
        with open(args.document, encoding="utf-8") as handle:
            document = json.load(handle)
    except OSError as exc:
        return _fail(f"cannot read document {args.document!r}: {exc}")
    except ValueError as exc:
        return _fail(f"document {args.document!r} is not valid JSON: {exc}")

    try:
        with open(args.patch, encoding="utf-8") as handle:
            patch = json.load(handle)
    except OSError as exc:
        return _fail(f"cannot read patch {args.patch!r}: {exc}")
    except ValueError as exc:
        return _fail(f"patch {args.patch!r} is not valid JSON: {exc}")

    try:
        if args.merge:
            result = merge_patch(document, patch)
        else:
            result = apply_patch(document, patch)
    except PatchError as exc:
        return _fail(f"patch failed: {exc}")

    text = json.dumps(result, indent=args.indent) + "\n"

    if args.in_place:
        try:
            with open(args.document, "w", encoding="utf-8") as handle:
                handle.write(text)
        except OSError as exc:
            return _fail(f"cannot write document {args.document!r}: {exc}")

    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())