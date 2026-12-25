"""Put ``scripts`` on the path for any pytest launch.

Some test modules import from ``scripts/`` without adding it themselves, so they
failed to collect when run alone. ``pyproject.toml``, ``tests/`` and ``scripts/``
are pinned by source seals, so this new root-level file adds the path instead.
"""

import sys
from pathlib import Path

SCRIPTS = str(Path(__file__).resolve().parent / "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
