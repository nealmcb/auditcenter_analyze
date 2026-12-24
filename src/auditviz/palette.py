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
    "rmsh3": "Root mean square optimum, counties capped at 3x",
    "rmsopt": "Root mean square optimum, uncapped",
    "C": "Balanced, weighted",
    "B": "Closer, harder",
    "plain": "Balanced",
    "A": "Minimize maximum risk",
    "uniform": "Uniform countywide sampling",
}

#: The order of the plan menu; the first is the default.
PLAN_ORDER = ("rmsh3", "rmsopt", "C", "B", "plain", "A", "uniform", "real")

#: One-paragraph explanations of each plan, shown beside the views' statistics.
PLAN_DEFS = {
    "real": "The audit Colorado actually ran: each county samples uniformly from its whole "
    "manifest, in as many rounds as needed. The measured risk is our Kaplan-Markov "
    "calculation from the audit's published comparisons, not CORLA's figure.",
    "rmsh3": "Sets each card style's sampling chance in advance to minimize the root mean "
    "square risk of the contests not targeted, as planned with Kaplan-Markov at Colorado's "
    "historical discrepancy rates, counting a contest in full where that is cheaper, within "
    "the budget. Opportunistic sampling takes no county above 3 times its share of the budget "
    "(shares in proportion to the cube root of each county's ballot cards), so no small county "
    "carries an outsized workload.",
    "rmsopt": "The exact root mean square optimum, as above but with no cap on any county's "
    "workload: the lowest root mean square risk, sometimes at the cost of a small county "
    "drawing many times its share of the budget.",
    "uniform": "Samples the targeted contests by card style, then spreads the remaining "
    "ballot cards uniformly within each county, in proportion to the real audits' county "
    "workloads, as Colorado's audits spread their work today. Unlike As audited, the cards "
    "are fresh random draws and the discrepancies are simulated.",
    "C": "Every contest not targeted asks for ballot cards: more if it is closer or larger, "
    "never more than it needs to reach its limit, with extra weight on cards carrying "
    "several contests that still need cards. Contests of 50 ballots or fewer that would need "
    "most of them are counted in full. Very tight contests ask for a token sample of 20 cards.",
    "A": "Every contest not targeted asks for the ballot cards that bring it to one common risk "
    "level, set so the budget is spent, at most 300 cards each. Very tight contests ask "
    "for a token sample of 20 cards.",
    "B": "The balanced, weighted method tilted harder toward close contests: more weight on "
    "closeness, less on size, at most 250 cards per contest, and more weight on cards "
    "carrying several contests that still need cards. Very tight contests ask for a token "
    "sample of 20 cards.",
    "plain": "The balanced, weighted method without its weights: no extra weight for close "
    "contests, no weight for cards carrying several contests, no full counts.",
}
#: What all the simulated plans share.
SIMULATED_NOTE = (
    "Simulated plans: a total sample size budget (Budget: the budget rule or the actual "
    "audit's cards); the mean Kaplan-Markov risk of 100 simulated audits, each drawing "
    "discrepancies card by card from those found in Colorado's audits. Targeted contests at "
    "1% (statewide), 5% (congressional, State Board of Education and CU Regent districts) or 10% (others), eased when "
    "they would need more than 2,500 (statewide), 500 (those at 5%) or 300 "
    "(others) ballot cards; they escalate, with no cap on rounds, when discrepancies "
    "leave them over their limits. Every contest, targeted or not, gets a fixed number of "
    "samples, set in advance, and every county examines at least 20 ballot cards."
)
