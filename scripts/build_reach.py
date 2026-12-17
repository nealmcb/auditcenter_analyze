#!/usr/bin/env python3
"""Build the reachability plane pages and PNG previews (written 2026-12-09).

    uv run python scripts/build_reach.py
"""

from auditviz.reach import build

if __name__ == "__main__":
    for p in build():
        print(p)
