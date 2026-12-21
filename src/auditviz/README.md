# Visualizations

Interactive views of Colorado's contests and risk-limiting audits, each a single HTML file that
opens from disk; so far, Audit reach. This package, `auditviz`, builds them; the scripts
`scripts/build_site.py` and `scripts/build_reach.py` at the repository root run it. The data files
the views read (`contests.json`, `counties.json` and `budgets.json`) are exported by an analysis pipeline that is
not yet public; each export is published as the assets of its own release of this repository,
not committed.

## Audit reach

[Audit reach](https://nealmcb.github.io/auditcenter_analyze/viz/reach/) plots every Colorado
contest since 2019 by its margin (as a share of its ballot cards) and its ballot cards, both on
log scales, with lines and regions showing the ballot cards a comparison audit needs: contests
cheaper to count in full, contests out of reach of a modest sample, and those in between. Each
contest is colored by its risk as measured from the audit's published comparisons, or under
simulated sampling plans that spend the same total ballot cards. Hover, click, zoom and search
to explore; "More help" on the page explains the rest.

The line under the page's title says what built it: a version number (the commit count), the
build time, the commit of the code (linked on GitHub), and the first 12 hex digits of the
SHA-256 of its data files, `budgets.json`, `contests.json` and `counties.json` concatenated in that
(name) order. The hash links to
copies of those files, so anyone can check it with `cat budgets.json contests.json counties.json | sha256sum`.

## How the site is built

The workflow [`.github/workflows/deploy-viz.yml`](../../.github/workflows/deploy-viz.yml) runs on
every push to `main` that changes the code (`src/`, the site build script, the project and lock
files) or `site/`, and on demand. It checks out the code with its full history, installs the
project with its `viz` extra (`uv sync --extra viz`), downloads the `*.json`
assets of the newest data release (or of the one named when run by hand) into a folder named by
`AUDITVIZ_DATA`, runs
[`scripts/build_site.py`](../../scripts/build_site.py) and deploys the resulting `_site/` folder to
GitHub Pages at <https://nealmcb.github.io/auditcenter_analyze/>. The site's own pages are Markdown
files in [`site/`](../../site/) at the repository root, each rendered to the matching HTML page
(`site/index.md` is the root page); edit them there.

## Refreshing the data

New data needs no commit. Each data export is its own release, tagged
`data-YYYY-MM-DD-<first 12 hex digits of its SHA-256>`, so every version of the data stays
available and an older page's data hash can still be checked. Create the release, then run the
workflow, which builds from the newest data release:

```sh
h=$(cat budgets.json contests.json counties.json | sha256sum | cut -c1-12)
gh release create "data-$(date +%F)-$h" budgets.json contests.json counties.json \
  --title "Data $(date +%F) ($h)" --notes "Audit reach data export" \
  --repo nealmcb/auditcenter_analyze
gh workflow run deploy-viz.yml --repo nealmcb/auditcenter_analyze
```

To rebuild from an older data release, name it:
`gh workflow run deploy-viz.yml -f data_release=data-... --repo nealmcb/auditcenter_analyze`.
The rebuilt page's stamp shows the data hash, and its data page links the release.

## Building locally

You need [uv](https://docs.astral.sh/uv/), npm (to fetch d3 into `.cache/auditviz/vendor/` on
first use) and, for the preview image, Chrome or Chromium.

From the repository root:

```sh
uv sync --extra viz --extra dev
gh release download data-YYYY-MM-DD-xxxxxxxxxxxx --pattern '*.json' --dir output/visualizations/data
uv run python scripts/build_site.py
uv run pytest
```

The data folder defaults to `output/visualizations/data/` at the repository root; set
`AUDITVIZ_DATA` to read it from elsewhere. The site goes to `_site/` at the repository root
(`--site` to change it; open `_site/viz/reach/index.html`). `scripts/build_reach.py` writes the
page and its previews to `output/visualizations/`, or to `AUDITVIZ_OUT` if set. None of these
folders is committed. A local build from code (`src/`, `scripts/`, `site/`, the project and lock
files) that differs from the last commit says "+ uncommitted changes" in its stamp.
