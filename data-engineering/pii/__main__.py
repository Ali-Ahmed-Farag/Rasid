"""Allow `python -m pii --json ...` when data-engineering/ is on sys.path."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
