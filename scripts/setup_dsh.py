#!/usr/bin/env python3
"""
Backwards-compatible wrapper for scripts/setup_mcp.py.
Generates both standard .mcp.json (all coding agents) and dsh.patch.yml (DeepSeek Harness).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import setup_mcp  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(setup_mcp.main())
