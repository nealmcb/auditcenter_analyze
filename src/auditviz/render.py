"""Write views as self-contained HTML and capture PNG previews with headless Chrome.

Written 2026-12-09 for the visualization plan: every view is one HTML file
that opens from disk (no server, JavaScript inlined) plus a PNG preview of it.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")


def chrome() -> str:
    for name in CHROME_NAMES:
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("no Chrome or Chromium found for PNG previews")


def screenshot(
    html: Path,
    png: Path,
    width: int = 1600,
    height: int = 1000,
    wait_ms: int = 4000,
    hash_: str = "",
) -> Path:
    """Render ``html`` (with an optional ``#hash_`` setting the page's state) in headless
    Chrome at ``width`` x ``height`` CSS pixels to ``png``. WebGL runs on SwiftShader."""
    url = html.resolve().as_uri() + (f"#{hash_}" if hash_ else "")
    subprocess.run(
        [
            chrome(),
            "--headless=new",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            f"--window-size={width},{height}",
            f"--virtual-time-budget={wait_ms}",
            f"--screenshot={png}",
            url,
        ],
        check=True,
        capture_output=True,
        timeout=180,
    )
    return png


def _sig(x: object) -> object:
    if isinstance(x, float):
        return float(f"{x:.4g}")
    if isinstance(x, dict):
        return {k: _sig(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_sig(v) for v in x]
    return x


def pack(value: object, min_rows: int = 50) -> object:
    """Shrink JSON for a page (2026-12-09, to keep single-file pages small): every list of at
    least ``min_rows`` dicts becomes ``{"__f": fields, "__r": rows}`` (column names once, row
    values in order, a missing value as null, trailing all-null columns dropped, floats inside
    rounded to 4 significant digits); common.js's ``unpack`` restores it. Other values pass unchanged.

    >>> pack([{"a": 1.234567, "b": None}] * 2, min_rows=2)
    {'__f': ['a'], '__r': [[1.235], [1.235]]}
    """
    if (
        isinstance(value, list)
        and len(value) >= min_rows
        and all(isinstance(v, dict) for v in value)
    ):
        fields: list[str] = []
        for v in value:
            for k in v:
                if k not in fields:
                    fields.append(k)
        rows = [[_sig(pack(v.get(k), min_rows)) for k in fields] for v in value]
        while rows and fields and all(r[-1] is None for r in rows):
            fields.pop()
            for r in rows:
                r.pop()
        return {"__f": fields, "__r": rows}
    if isinstance(value, dict):
        return {k: pack(v, min_rows) for k, v in value.items()}
    if isinstance(value, list):
        return [pack(v, min_rows) for v in value]
    return value


def fill(template: str, **values: object) -> str:
    """Replace ``/*@NAME@*/`` placeholders in ``template``: strings go in as-is, anything else
    as JSON (with ``</`` escaped so it cannot close the script element), packed by `pack` and
    wrapped in ``unpack(...)`` (common.js) when packing changed it."""
    for k, v in values.items():
        if isinstance(v, str):
            text = v
        else:
            pv = pack(v)
            text = json.dumps(pv, separators=(",", ":")).replace("</", "<\\/")
            if pv != v:
                text = f"unpack({text})"
        template = template.replace(f"/*@{k}@*/", text)
    return template


TEMPLATES = Path(__file__).parent / "templates"


def svg_page(template: str, **values: object) -> str:
    """Fill a page template from templates/ with the shared CSS, d3, common.js and kit.js
    (placeholders CSS, D3, COMMON, KIT) and ``values``."""
    from auditviz.vendor import d3_js

    return fill(
        (TEMPLATES / template).read_text(),
        CSS=(TEMPLATES / "base.css").read_text(),
        D3=d3_js(),
        COMMON=(TEMPLATES / "common.js").read_text(),
        KIT=(TEMPLATES / "kit.js").read_text(),
        **values,
    )


#: The public repository the pages are built from; a stamp links to its commit there.
CODE_URL = "https://github.com/nealmcb/auditcenter_analyze"


def data_sha256(paths: list[Path]) -> str:
    """SHA-256 of the files' bytes concatenated in name order, as a page's stamp shows it. The
    same as ``cat <files in name order> | sha256sum``."""
    import hashlib

    h = hashlib.sha256()
    for path in sorted(paths, key=lambda q: q.name):
        h.update(Path(path).read_bytes())
    return h.hexdigest()


def build_stamp(data_files: list[Path] = (), data_href: str = "") -> dict:
    """What a page was built from, for the line under its title (written 2026-12-16):
    "version N · built YYYY-MM-DD HH:MM MST · code abc1234 · data SHA-256 0123456789ab".

    The code is the commit $GITHUB_SHA when set (a GitHub Actions build), else the checkout's
    HEAD; it contains every line of code that built the page, and the page links to it on GitHub.
    N is the commit's position in the history (the commit count, so the checkout needs its full
    history). If the code (`CODE_PATHS`) differs from HEAD in a local build, ``dirty`` is set and the page adds
    " + uncommitted changes" after the commit: such a page is a local preview. The data hash is
    `data_sha256` of ``data_files``; ``data_href``, if given, links it to a copy of those files.
    Times are Colorado time. Returns the parts as a dict; `stamp_text` joins them."""
    import datetime as dt
    import os
    from zoneinfo import ZoneInfo

    env_sha = os.environ.get("GITHUB_SHA", "")
    sha = env_sha or git_out("rev-parse", "HEAD")
    files = [Path(f) for f in data_files if Path(f).exists()]
    return {
        "version": git_out("rev-list", "--count", sha or "HEAD") or "?",
        "built": dt.datetime.now(ZoneInfo("America/Denver")).strftime("%Y-%m-%d %H:%M %Z"),
        "sha": sha,
        "short": sha[:7] if sha else "?",
        "url": f"{CODE_URL}/commit/{sha}" if sha else "",
        "dirty": not env_sha and code_dirty(),
        "data_sha256": data_sha256(files) if files else "",
        "data_files": sorted(f.name for f in files),
        "data_href": data_href,
    }


def stamp_text(stamp: dict) -> str:
    """A `build_stamp` as one line of plain text.

    >>> stamp_text({"version": "61", "built": "2026-12-16 18:00 MST", "short": "abc1234",
    ...             "dirty": False, "data_sha256": "0123456789abcdef"})
    'version 61 · built 2026-12-16 18:00 MST · code abc1234 · data SHA-256 0123456789ab'
    """
    s = f"version {stamp['version']} · built {stamp['built']} · code {stamp['short']}" + (
        " + uncommitted changes" if stamp.get("dirty") else ""
    )
    if stamp.get("data_sha256"):
        s += f" · data SHA-256 {stamp['data_sha256'][:12]}"
    return s


REPO = Path(__file__).resolve().parents[2]


def git_out(*args: str) -> str:
    """A git command's output in this repository ('' if git fails)."""
    try:
        return subprocess.run(
            ["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


CODE_PATHS = ("src", "scripts", "site", "pyproject.toml", "uv.lock")


def code_dirty() -> bool:
    """Whether the code and content that build the pages (`CODE_PATHS`) differ from the last
    commit, new files not ignored by .gitignore included."""
    return bool(git_out("status", "--porcelain", "--", *CODE_PATHS))


def labels() -> dict:
    """Display names for scopes, classes and plans, for the browser."""
    from auditviz import palette as P

    return {
        "scopes": {k: v[2] for k, v in P.SCOPES.items()},
        "classes": {k: v[2] for k, v in P.CLASSES.items()},
        "plans": P.PLAN_LABELS,
        "planOrder": list(P.PLAN_ORDER),
        "planDefs": P.PLAN_DEFS,
        "simulatedNote": P.SIMULATED_NOTE,
        "scopeOrder": list(P.SCOPES),
    }


def console_errors(html: Path, wait_ms: int = 4000) -> list[str]:
    """JavaScript errors Chrome logs while loading ``html`` (empty if none), for checking a
    page builds without opening it by hand."""
    r = subprocess.run(
        [
            chrome(),
            "--headless=new",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--enable-logging=stderr",
            "--v=0",
            f"--virtual-time-budget={wait_ms}",
            "--dump-dom",
            html.resolve().as_uri(),
        ],
        capture_output=True,
        text=True,
        timeout=180,
    )
    return [
        ln
        for ln in r.stderr.splitlines()
        if "CONSOLE" in ln and ("Error" in ln or "Uncaught" in ln)
    ]


PHONE = (412, 915)


def phone_screenshot(
    html: Path, png: Path, hash_: str = "", wait_ms: int = 5000, size: tuple[int, int] = PHONE
) -> Path:
    """Screenshot ``html`` as a phone would lay it out (written 2026-12-09): headless Chrome's
    window is at least 500 CSS pixels wide, so the page is loaded in a ``size`` iframe inside a
    wrapper page (kept next to ``png``, then removed) and the PNG cropped to it."""
    from PIL import Image

    w, h = size
    url = html.resolve().as_uri() + (f"#{hash_}" if hash_ else "")
    wrapper = png.with_suffix(".wrapper.html")
    wrapper.write_text(
        f'<!DOCTYPE html><html><body style="margin:0"><iframe src="{url}" '
        f'style="border:0;width:{w}px;height:{h}px;display:block"></iframe>'
        "</body></html>"
    )
    try:
        screenshot(wrapper, png, max(w, 520), h, wait_ms=wait_ms)
    finally:
        wrapper.unlink(missing_ok=True)
    Image.open(png).crop((0, 0, w, h)).save(png)
    return png


def finish(path: Path) -> Path:
    """Escape any literal U+FFFD character in a written page as \\uFFFD, so the page survives
    tools that treat that character as a decoding error."""
    html = path.read_text(encoding="utf-8")
    path.write_text(html.replace("\ufffd", "\\uFFFD"), encoding="utf-8")
    return path
