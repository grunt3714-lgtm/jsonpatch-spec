"""Allow running as python -m jsonpatch_spec."""
import sys

from jsonpatch_spec.cli import main

sys.exit(main())