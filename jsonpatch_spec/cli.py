"""Command-line tool for jsonpatch_spec.

Applies a JSON Patch (RFC 6902) or, with --merge, a JSON Merge Patch
(RFC 7396) to a JSON document and prints the result. Errors go to
stderr with a nonzero exit code and nothing on stdout.
"""

import argparse
import json
import sys

from jsonpatch_spec.merge_patch import merge_patch
from jsonpatch_spec.patch import PatchError, apply_patch


def _read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="jsonpatch_spec",
        description="Apply a JSON Patch (RFC 6902) or JSON Merge Patch "
                    "(RFC 7396) to a JSON document.",
    )
    parser.add_argument(
        "--merge",
        action="store_true",
        help="treat PATCH as a JSON Merge Patch (RFC 7396) instead of a JSON Patch",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="write the result back to DOCUMENT instead of only printing it",
    )
    parser.add_argument(
        "--indent",
        type=int,
        default=None,
        metavar="N",
        help="indent the output with N spaces",
    )
    parser.add_argument("document", help="path to the JSON document")
    parser.add_argument("patch", help="path to the JSON patch")
    args = parser.parse_args(argv)

    try:
        document = _read_json(args.document)
    except OSError as exc:
        print(f"error: cannot read document: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"error: document is not valid JSON: {exc}", file=sys.stderr)
        return 1

    try:
        patch = _read_json(args.patch)
    except OSError as exc:
        print(f"error: cannot read patch: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"error: patch is not valid JSON: {exc}", file=sys.stderr)
        return 1

    try:
        if args.merge:
            result = merge_patch(document, patch)
        else:
            result = apply_patch(document, patch)
    except PatchError as exc:
        print(f"error: patch failed: {exc}", file=sys.stderr)
        return 1

    text = json.dumps(result, indent=args.indent)
    if args.in_place:
        try:
            with open(args.document, "w", encoding="utf-8") as handle:
                handle.write(text + "\n")
        except OSError as exc:
            print(f"error: cannot write document: {exc}", file=sys.stderr)
            return 1
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())