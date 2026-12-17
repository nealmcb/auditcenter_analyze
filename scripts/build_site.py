#!/usr/bin/env python3
"""Build the visualizations' web site: Audit reach and the index pages above it.

Written 2026-12-16 for the GitHub Pages site https://nealmcb.github.io/auditcenter_analyze/
(built by .github/workflows/deploy-viz.yml). Writes, under ``--site`` (default _site/ at the
repository root):

* every Markdown file under site/ at the repository root (the sources of the site's own
  pages) rendered to the matching .html (site/index.md -> index.html, the root page;
  site/a/b.md -> a/b.html); other files there are copied as they are;
* viz/index.html, the list of visualizations;
* viz/reach/index.html, the Audit reach page (`auditviz.reach.build_page`), whose stamp names
  the code's commit and the SHA-256 of its data files;
* viz/reach/preview.png, a screenshot for link previews (the page's og:image); skipped with a
  warning if no Chrome or Chromium is found;
* viz/reach/data/, copies of the exact data files the stamp hashes, with an index page giving
  each file's size and SHA-256 and the command that checks the stamp's hash, and a link to the
  release they came from if AUDITVIZ_DATA_RELEASE names one.

The data files come from AUDITVIZ_DATA (default output/visualizations/data/):

    AUDITVIZ_DATA=/path/to/data uv run python scripts/build_site.py [--site DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path


from auditviz.data import DATA_DIR, REPO
from auditviz.reach import build_page, data_files
from auditviz.render import CODE_URL, data_sha256, screenshot

STYLE = "font: 16px/1.5 system-ui, sans-serif; max-width: 70ch; margin: 2em auto; padding: 0 1em"

#: Sources of the site's own pages (`render_sources`).
SOURCES = REPO / "site"


def render_markdown(md_path: Path) -> str:
    """``md_path`` as an HTML page: rendered with python-markdown, titled by its first heading,
    in the same plain style as the index pages."""
    import re

    import markdown

    text = md_path.read_text(encoding="utf-8")
    m = re.search(r"^#\s+(.+)$", text, flags=re.M)
    title = m.group(1).strip() if m else "Colorado audit analysis"
    body = markdown.markdown(text, extensions=["sane_lists"])
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<style>li {{ margin-bottom: .5em; }}</style></head>
<body style="{STYLE}">
{body}
</body></html>
"""


VIZ_INDEX = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Visualizations</title></head>
<body style="{STYLE}">
<h1>Visualizations</h1>
<ul>
<li><a href="reach/">Audit reach</a>: every Colorado contest since 2019 by margin and size, with
its measured risk and the risk under simulated sampling plans.</li>
</ul>
<p><a href="../">Home</a></p>
</body></html>
"""


def render_sources(site: Path, sources: Path = SOURCES) -> None:
    """Write each ``sources/**/*.md`` to the matching ``.html`` under ``site``, and copy the
    other files there unchanged."""
    for src in sorted(sources.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(sources)
        dest = site / (rel.with_suffix(".html") if src.suffix == ".md" else rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix == ".md":
            dest.write_text(render_markdown(src), encoding="utf-8")
        else:
            shutil.copy2(src, dest)


def data_index(files: list[Path], release: str = "") -> str:
    """The data folder's index page: each file with its size and SHA-256, the combined
    SHA-256 the page's stamp shows, and a link to ``release``, the GitHub release the files
    came from, if given."""
    names = sorted(f.name for f in files)
    source = (
        f' They are the assets of the release <a href="{CODE_URL}/releases/tag/'
        f'{escape(release, quote=True)}">{escape(release)}</a>.'
        if release
        else ""
    )
    rows = "\n".join(
        f'<tr><td><a href="{escape(f.name)}">{escape(f.name)}</a></td>'
        f'<td style="text-align:right">{f.stat().st_size:,}</td>'
        f"<td><code>{hashlib.sha256(f.read_bytes()).hexdigest()}</code></td></tr>"
        for f in sorted(files, key=lambda q: q.name)
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Audit reach: data</title></head>
<body style="{STYLE}; max-width: 110ch">
<h1>Audit reach: data</h1>
<p>The data files the <a href="../">Audit reach</a> page was built from.{source}</p>
<table style="border-collapse: collapse" cellpadding="4">
<tr><th style="text-align:left">File</th><th>Bytes</th><th style="text-align:left">SHA-256</th></tr>
{rows}
</table>
<p>The page's stamp shows the first 12 hex digits of the SHA-256 of these files concatenated in
name order ({escape(" then ".join(names))}):<br><code>{data_sha256(files)}</code></p>
<p>To check it, download the files and run
<code>cat {escape(" ".join(names))} | sha256sum</code></p>
</body></html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--site",
        type=Path,
        default=REPO / "_site",
        help="folder to write the site into (default: _site at the repository root)",
    )
    ap.add_argument("--no-preview", action="store_true", help="skip the PNG preview")
    args = ap.parse_args()
    site = args.site.resolve()
    files = data_files()
    if not any(f.name == "contests.json" for f in files):
        print(f"error: no contests.json in {DATA_DIR} (set AUDITVIZ_DATA)", file=sys.stderr)
        return 1
    reach = site / "viz" / "reach"
    if reach.exists():
        shutil.rmtree(reach)
    data = reach / "data"
    data.mkdir(parents=True)
    for f in files:
        shutil.copy2(f, data / f.name)
    (data / "index.html").write_text(data_index(files, os.environ.get("AUDITVIZ_DATA_RELEASE", "")))
    page = build_page(reach / "index.html", data_href="data/")
    render_sources(site)
    (site / "viz" / "index.html").write_text(VIZ_INDEX)
    print(page)
    if not args.no_preview:
        try:
            print(screenshot(page, reach / "preview.png", 1600, 1080))
        except (RuntimeError, OSError, subprocess.SubprocessError) as e:
            print(f"warning: no preview.png ({e}); the site is built without it", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
