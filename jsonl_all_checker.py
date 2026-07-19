"""Convenience entry point that also works before package installation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from jsonl_validator.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
