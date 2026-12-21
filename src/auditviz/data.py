"""Load the contest table and add derived columns.

Written 2026-12-09 for the visualization plan. The table (contests.json in `DATA_DIR`,
exported by the analysis pipeline (not yet public)) holds one row per contest per election; this module flattens it into a DataFrame
and classifies each contest for the views (`contest_class`).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
#: Folder holding the data files the views read (contests.json, counties.json, ...): the
#: environment variable AUDITVIZ_DATA if set, else output/visualizations/data/ in the repository.
DATA_DIR = Path(
    os.environ.get("AUDITVIZ_DATA") or REPO / "output" / "visualizations" / "data"
).resolve()
DATA = DATA_DIR / "contests.json"
#: Folder the build scripts write pages and previews to: AUDITVIZ_OUT if set, else
#: output/visualizations/ in the repository. Neither folder is committed (.gitignore).
OUT = Path(os.environ.get("AUDITVIZ_OUT") or REPO / "output" / "visualizations").resolve()

ELECTION_ORDER = [
    "2019-statewide",
    "2020-presidential",
    "2020-stateprimary",
    "2020-general",
    "2021-coordinated",
    "2022-primary",
    "2022-general",
    "2023-coordinated",
    "2024-presidential",
    "2024-primary",
    "2024-general",
    "2025-coordinated",
    "2026-primary",
    "2026-general",
]

#: Plan C's full-count dial: contests of at most this many ballots that need at least half
#: their ballots to reach 3% are counted in full.
FULL_COUNT_BALLOTS = 50
#: Plans in the finalists CSV, by short name.
PLANS = ("rmsh3", "rmsopt", "uniform", "C", "A", "plain", "B")


#: Share of its ballots above which a very tight contest is marked small (`contest_class`).
SMALL_SHARE = 0.2


def contest_class(row: dict) -> str:
    """One label per contest for marks and colors.

    Order matters: a contest's status (uncontested, IRV, tie, recount margin, no data) wins,
    then targeted, then out of reach, then small-and-hard, else reachable.

    >>> contest_class({"status": "recount", "margin_votes": 0})
    'tie'
    >>> contest_class({"status": "audited", "targeted": False, "out_of_reach": True})
    'out of reach'
    >>> contest_class({"status": "audited", "targeted": False, "out_of_reach": False,
    ...                "cards": 30, "needed": {"3": 20}})
    'small hard'
    >>> contest_class({"status": "audited", "targeted": False, "out_of_reach": False,
    ...                "cards": 30, "needed": {"3": 10}})
    'reachable'
    """
    status = row.get("status")
    if status == "uncontested":
        return "uncontested"
    if status == "irv":
        return "irv"
    if status == "recount":
        return "tie" if row.get("margin_votes") == 0 else "recount"
    if status != "audited":
        return "no data"
    if row.get("margin_votes") == 0:
        return "tie"
    if row.get("targeted"):
        return "targeted"
    if row.get("out_of_reach"):
        n20 = (row.get("needed") or {}).get("20")
        cards = row.get("cards") or 0
        # a very tight contest needing more than SMALL_SHARE of its ballots for 20% risk: a full
        # count of it costs about as much as a sample (marked for display; plans treat it alike)
        return "tight small" if cards and n20 and n20 > SMALL_SHARE * cards else "out of reach"
    cards = row.get("cards") or 0
    need3 = (row.get("needed") or {}).get("3")
    if cards and cards <= FULL_COUNT_BALLOTS and need3 is not None and need3 >= cards / 2:
        return "small hard"
    return "reachable"


def primary_county(counties: dict[str, int]) -> str:
    """The county holding most of a contest's ballot cards ('' if none).

    >>> primary_county({"Adams": 726, "Jefferson": 46002})
    'Jefferson'
    """
    return max(counties, key=counties.get) if counties else ""


#: Targeting tiers within State districts (statewide contests, and congressional, legislative,
#: judicial and CU Regent districts), each adding one kind of contest to the one before:
#: Statewide; State and federal (adds congressional districts); State and legislative (adds State
#: Senate and House districts). The views show which contests each tier targets; only State
#: districts has simulated plans.
TIERS = {
    "sw": ("statewide",),
    "sf": ("statewide", "congressional"),
    "sl": ("statewide", "congressional", "legislative"),
}


def load(path: Path = DATA) -> pd.DataFrame:
    """The contest table, one row per contest per election, with flattened plan columns
    (``risk_<plan>``, ``counted_<plan>``; ``risk_<plan>_nr``, ``counted_<plan>_nr`` under the
    strawman without regional tests), ``need20/need10/need3``, ``cls`` (``cls_nr``) and
    ``primary_county``; ``real_risk`` capped at 1 (raw value in ``real_risk_raw``)."""
    rows = json.loads(Path(path).read_text())
    for r in rows:
        # The database keeps the risk measure as computed, which can exceed 1 when a contest's
        # sample found more overstatements than it can absorb; a risk is a probability bound,
        # so the views cap it at 1 and keep the raw value in real_risk_raw.
        r["real_risk_raw"] = r.get("real_risk")
        if r.get("real_risk") is not None and r["real_risk"] > 1:
            r["real_risk"] = 1.0
        r["cls"] = contest_class(r)
        # under the strawman without its regional tests (the "nr" columns): fewer targeted
        r["cls_nr"] = contest_class({**r, "targeted": r.get("targeted_no_regional")})
        # the smaller targeting tiers within State districts (targeting only, no simulations)
        for tier, scopes in TIERS.items():
            t = bool(r.get("targeted_no_regional")) and r.get("scope") in scopes
            r[f"targeted_{tier}"] = t
            r[f"cls_{tier}"] = contest_class({**r, "targeted": t})
        r["primary_county"] = primary_county(r.get("counties") or {})
        if not r["primary_county"] and len(r.get("county_keys") or []) == 1:
            r["primary_county"] = r["county_keys"][0]
        for k in ("20", "10", "3"):
            r[f"need{k}"] = (r.get("needed") or {}).get(k)
        for p in PLANS:
            r[f"risk_{p}"] = (r.get("plan_risk") or {}).get(p)
            r[f"counted_{p}"] = (r.get("plan_counted") or {}).get(p)
            r[f"risk_{p}_nr"] = (r.get("plan_risk_nr") or {}).get(p)
            r[f"counted_{p}_nr"] = (r.get("plan_counted_nr") or {}).get(p)
    df = pd.DataFrame(rows)
    df["election"] = pd.Categorical(df["election"], ELECTION_ORDER, ordered=True)
    return df.sort_values(["election", "cid"]).reset_index(drop=True)


#: Fields the browser views read for each contest (see templates/common.js contestTooltip).
JS_FIELDS = (
    "election",
    "cid",
    "name",
    "scope",
    "cls",
    "status",
    "n_counties",
    "cards",
    "domain",
    "margin_votes",
    "margin_vote_share",
    "votes",
    "margin_share",
    "needed",
    "targeted",
    "real_risk",
    "real_contest_examined",
    "real_domain_examined",
    "plan_risk",
    "plan_counted",
    "group",
    "group_size",
    "counties",
    "county_keys",
    "primary_county",
    "year",
    "real_risk_raw",
    "real_round",
    "contest_type",
    "out_of_reach",
    "targeted_no_regional",
    "cls_nr",
    "plan_risk_nr",
    "plan_counted_nr",
    "targeted_sw",
    "cls_sw",
    "targeted_sf",
    "cls_sf",
    "targeted_sl",
    "cls_sl",
    "tier_risk",
    "tier_counted",
    "limits",
)


def _clean(v):  # noqa: ANN001, ANN202
    if isinstance(v, float):
        if v != v:  # NaN
            return None
        return round(v, 6)
    return v


def js_records(df: pd.DataFrame) -> list[dict]:
    """Compact per-contest dicts for the browser, with ``group_size`` (contests in the same
    contest group of the same election) added."""
    sizes = df.groupby(["election", "group"], observed=True)["cid"].transform("size")
    out = []
    for (_, r), gs in zip(df.iterrows(), sizes):
        d = {k: _clean(r[k]) for k in JS_FIELDS if k != "group_size"}
        d["election"] = str(r["election"])
        d["group_size"] = int(gs)
        for k in (
            "cards",
            "domain",
            "margin_votes",
            "votes",
            "real_contest_examined",
            "real_domain_examined",
            "n_counties",
            "group",
            "year",
        ):
            if d.get(k) is not None:
                d[k] = int(d[k])
        out.append(d)
    return out
