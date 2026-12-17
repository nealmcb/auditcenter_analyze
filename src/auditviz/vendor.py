"""Third-party JavaScript the pages inline so they open from disk without a network.

Written 2026-12-09: d3 (ISC licence) for the SVG views, fetched with ``npm pack`` into
.cache/auditviz/vendor/ (not committed); `fetch_d3` recreates it.
"""

from __future__ import annotations

import subprocess
import tarfile
import tempfile
from pathlib import Path

VENDOR = Path(__file__).resolve().parents[2] / ".cache" / "auditviz" / "vendor"


D3_VERSION = "7.9.0"
D3 = VENDOR / f"d3-{D3_VERSION}.min.js"


def _npm_extract(package: str, members: dict[str, Path]) -> None:
    VENDOR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=VENDOR) as tmp:
        subprocess.run(
            ["npm", "pack", package, "--silent"], cwd=tmp, check=True, capture_output=True
        )
        tgz = next(Path(tmp).glob("*.tgz"))
        with tarfile.open(tgz) as t:
            for member, target in members.items():
                f = t.extractfile(member)
                if f:
                    target.write_bytes(f.read())


def fetch_d3(force: bool = False) -> Path:
    """Download d3's dist/d3.min.js (and its LICENSE) into .cache/auditviz/vendor/."""
    if not D3.exists() or force:
        _npm_extract(
            f"d3@{D3_VERSION}",
            {"package/dist/d3.min.js": D3, "package/LICENSE": VENDOR / "d3-LICENSE"},
        )
    return D3


def d3_js() -> str:
    return fetch_d3().read_text()
