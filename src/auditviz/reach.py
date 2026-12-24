"""Reachability plane (idea 3 of the visualization plan): every contest as a
point, margin share of ballot cards across, ballot cards up, both logarithmic.

Written 2026-12-09. The lines come from `auditviz.geometry`: vertical lines of equal ballot
cards needed, the diagonal where a full hand count is cheaper, diagonals where a given share of
a contest's cards is needed, and the out-of-reach rectangle (more than 400 ballot cards and
more than 400 cards needed to reach 20% risk). Points are colored by risk under a chosen plan and
shaped by class (targeted, reachable, out of reach, tie, recount margin, IRV, uncontested). Ties
have no margin to plot and sit in a strip at the left edge; uncontested contests sit in a strip
at the right edge.

The page is SVG with the shared kit: the large plane with semantic zoom, pinned contest cards,
and election, plan and targeting-rule menus (templates/reach.html).
"""

from __future__ import annotations

import json
import math
import zlib
from pathlib import Path

import pandas as pd

from auditviz import palette as P
from auditviz.data import DATA_DIR, ELECTION_ORDER, OUT, js_records, load
from auditviz.geometry import k, reach_margin
from auditviz.render import build_stamp, finish, labels, phone_screenshot, screenshot, svg_page

X_MIN, X_MAX = 8e-5, 1.0  # smallest positive margin in the data is 0.014% of ballot cards
X_TIE = (4.8e-5, 5.9e-5)  # strip for ties, left of the axis's data range
X_UNC = (1.22, 1.6)  # strip for uncontested contests, right of 100%
Y_MIN, Y_MAX = 5, 1.2e7
NAMED = [
    ("2023-coordinated", "City of Arvada Mayor", "Arvada Mayor 2023"),
]


def _jitter(cid: int, election: str, lo: float, hi: float) -> float:
    """A stable log-uniform position in [lo, hi] for a contest in a strip."""
    u = (zlib.crc32(f"{election}:{cid}".encode()) % 10_000) / 10_000
    return math.exp(math.log(lo) + u * (math.log(hi) - math.log(lo)))


def positions(df: pd.DataFrame) -> pd.DataFrame:
    """Add plane coordinates ``px``, ``py``; drop contests with no ballot cards."""
    df = df[df["cards"].notna() & (df["cards"] > 0)].copy()
    xs = []
    for _, r in df.iterrows():
        if r["cls"] == "uncontested" or pd.isna(r["margin_share"]):
            xs.append(_jitter(r["cid"], str(r["election"]), *X_UNC))
        elif r["margin_share"] <= 0:
            xs.append(_jitter(r["cid"], str(r["election"]), *X_TIE))
        else:
            xs.append(min(r["margin_share"], X_MAX))
    df["px"] = xs
    df["py"] = df["cards"].astype(float)
    return df


#: The data files the large plane reads, in `auditviz.data.DATA_DIR`; its stamp shows their
#: SHA-256 (`auditviz.render.build_stamp`), and the published site keeps a copy next to the page.
DATA_FILES = ("contests.json", "counties.json", "budgets.json")


def data_files() -> list[Path]:
    """`DATA_FILES` that exist in `DATA_DIR` (counties.json and budgets.json are optional)."""
    return [DATA_DIR / n for n in DATA_FILES if (DATA_DIR / n).exists()]


def _page_data(df: pd.DataFrame, data_href: str = "") -> dict:
    d = positions(df)
    recs = js_records(d)
    for r, (_, row) in zip(recs, d.iterrows()):
        r["px"], r["py"] = float(row["px"]), float(row["py"])
    geo = {
        "k3": k(0.03),
        "k20": k(0.2),
        "rm": reach_margin(),
        "xmin": X_MIN,
        "xmax": X_MAX,
        "ymin": Y_MIN,
        "ymax": Y_MAX,
    }
    return {
        "DATA": recs,
        "GEO": geo,
        "LABELS": labels(),
        "CLASSES": {k_: list(v) for k_, v in P.CLASSES.items()},
        "RISK": P.RISK_SCALE,
        "ELECTIONS": [e for e in ELECTION_ORDER if (d["election"] == e).any()],
        "AUDIT_CARDS": audit_cards(),
        "BUDGETS": budgets(),
        "STAMP": build_stamp(data_files(), data_href),
    }


def audit_cards() -> dict[str, int]:
    """Each election's ballot cards the actual audit examined (counties.json, by county)."""
    path = DATA_DIR / "counties.json"
    if not path.exists():
        return {}
    counties = json.loads(path.read_text())
    return {
        e: sum(int(c.get("audit_cards") or 0) for c in by.values()) for e, by in counties.items()
    }


def budgets() -> dict[str, dict]:
    """Each election's simulated budgets (budgets.json): {"real": the actual audit's cards,
    "rule": the budget rule's cards, "rms": targeting rule and budget -> plan -> root mean square
    risk averaged over the simulated audits (2026-12-24)}; empty without the file."""
    path = DATA_DIR / "budgets.json"
    return json.loads(path.read_text()) if path.exists() else {}


def svg_plane(df: pd.DataFrame, data_href: str = "") -> str:
    """The large plane as a self-contained SVG page (templates/reach.html); ``data_href``, if
    given, is where the page links its data files (`DATA_FILES`)."""
    return svg_page("reach.html", NAMED=[list(n) for n in NAMED], **_page_data(df, data_href))


def build_page(path: Path, data_href: str = "") -> Path:
    """Write the large plane (the published "Audit reach" page) alone to ``path``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg_plane(load(), data_href))
    return finish(path)


def build(out_dir: Path = OUT, png: bool = True) -> list[Path]:
    """Write the page as reach-plane.html in ``out_dir``, with PNG previews if ``png``."""
    df = load()
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / "reach-plane.html"
    p.write_text(svg_plane(df))
    finish(p)
    if png:
        screenshot(p, out_dir / "reach-plane.png", 1600, 1080)
        screenshot(
            p,
            out_dir / "reach-plane-card.png",
            1600,
            1080,
            hash_="e=2023-coordinated&plan=C&pin=2023-coordinated|3976",
        )
        phone_screenshot(
            p,
            out_dir / "phone-reach-plane.png",
            hash_="e=2023-coordinated&plan=C&pin=2023-coordinated|3976",
        )
    return [p]
