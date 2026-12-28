"""Starts FM27 Smooth from the downloaded folder."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fm27smooth.cli import main  # noqa: E402

raise SystemExit(main())
