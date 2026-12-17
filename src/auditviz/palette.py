"""Colors and marks shared by every view, built for a red-green colorblind reader.

Written 2026-12-09 for the visualization plan. Colors are the Okabe-Ito
palette; no view tells two things apart by red against green, paired categories differ in
lightness as well as hue, and every category also has its own marker shape so color is never
the only cue. Okabe-Ito's black and yellow sit outside a comfortable lightness band and its
yellow, orange and sky have low contrast on white, so marks in those colors get a dark outline.
"""

from __future__ import annotations

BLUE = "#0072B2"
ORANGE = "#E69F00"
SKY = "#56B4E9"
GREEN = "#009E73"  # Okabe-Ito "bluish green"
YELLOW = "#F0E442"
VERMILION = "#D55E00"
PURPLE = "#CC79A7"
BLACK = "#000000"
GRAY = "#8C8C8C"
LIGHT_GRAY = "#D9D9D9"
INK = "#222222"
MUTED = "#5F5F5F"

#: Scope -> (color, plotly marker symbol, label), in display order.
SCOPES: dict[str, tuple[str, str, str]] = {
    "statewide": (BLACK, "star", "Statewide"),
    "congressional": (BLUE, "square", "Congressional"),
    "legislative": (SKY, "diamond", "State legislative"),
    "judicial": (PURPLE, "triangle-up", "Judicial district / DA"),
    "regional": (GRAY, "hexagon", "Other multi-county"),
    "county": (ORANGE, "circle", "County"),
    "city": (VERMILION, "cross", "Municipal"),
    "school": (YELLOW, "triangle-down", "School district"),
    "special": (GREEN, "pentagon", "Special district"),
    "other": (LIGHT_GRAY, "circle-open", "Other / unclassified"),
}

#: Contest class (see `auditviz.data.contest_class`) -> (color, symbol, label), display order.
CLASSES: dict[str, tuple[str, str, str]] = {
    "targeted": (BLUE, "diamond", "Targeted (under the targeting rule)"),
    "reachable": (SKY, "circle", "Opportunistic, reachable"),
    "small hard": (YELLOW, "square", "Small and hard: full count under balanced, weighted"),
    "out of reach": (VERMILION, "x", "Very tight (>400 ballot cards to 20% risk)"),
    "tight small": (VERMILION, "cross", "Very tight, small (>20% of its ballots to 20% risk)"),
    "tie": (BLACK, "star", "Tie (0 votes margin)"),
    "recount": (PURPLE, "star-triangle-up", "Recount margin"),
    "irv": (GREEN, "hourglass", "Instant-runoff (IRV)"),
    "uncontested": (LIGHT_GRAY, "circle-open", "Uncontested"),
    "no data": (GRAY, "line-ew", "No ballot cards or votes"),
}

#: Risk: blue (low) through light gray at the 20% limit to vermilion (high), as plotly stops on
#: risk 0..1. Lightness also changes monotonically away from the limit on each side.
RISK_SCALE = [
    [0.0, "#08306B"],
    [0.05, BLUE],
    [0.2, "#E8E8E8"],
    [0.5, ORANGE],
    [1.0, "#8A3200"],
]

#: Plans the views compare, by the analysis pipeline's short names.
PLAN_LABELS = {
    "real": "As audited (measured)",
    "uniform": "Historical allocation, simulated",
    "C": "Balanced, weighted",
    "A": "Minimize maximum risk",
    "plain": "Balanced",
    "B": "Closer, harder",
}

#: One-paragraph explanations of each plan, shown beside the views' statistics.
PLAN_DEFS = {
    "real": "The audit Colorado actually ran: each county samples uniformly from its whole "
    "manifest, in as many rounds as needed. The measured risk is our Kaplan-Markov "
    "calculation from the audit's published comparisons, not CORLA's figure.",
    "uniform": "Each county draws as many ballot cards as it did in the actual audit, uniformly "
    "from its whole manifest, as Colorado does today. Unlike As audited, the cards "
    "are fresh random draws and the discrepancies are simulated at historical rates. "
    "It does not depend on the targeting rule.",
    "C": "Every contest not targeted asks for ballot cards: more if it is closer or larger, "
    "never more than it needs to reach its limit, with extra weight on cards carrying "
    "several contests that still need cards. Contests of 50 ballots or fewer that would need "
    "most of them are counted in full. Very tight contests ask for a token sample of 20 cards.",
    "A": "Every contest not targeted asks for the ballot cards that bring it to one common risk "
    "level, set so the budget is spent, at most 300 cards each. Very tight contests ask "
    "for nothing.",
    "B": "The balanced, weighted method tilted harder toward close contests: more weight on "
    "closeness, less on size, at most 250 cards per contest, and more weight on cards "
    "carrying several contests that still need cards. Very tight contests ask for a token sample of 20 cards.",
    "plain": "The balanced, weighted method without its weights: no extra weight for close contests, no "
    "weight for cards carrying several contests, no full counts.",
}
#: What all the simulated plans share.
SIMULATED_NOTE = (
    "Simulated plans: a total sample size budget (Budget: the budget rule or the actual "
    "audit's cards), discrepancies at Colorado's historical rates, the mean of 100 simulated "
    "audits. Targeted contests at 1% (statewide), 5% (congressional districts and CU Regent) "
    "or 10% (others), eased when they would need more than 2,500 (statewide), 500 "
    "(congressional and Regent) or 300 (others) ballot cards; every county draws at least "
    "about 20 cards; very tight contests ask for a token sample of 20 cards."
)
