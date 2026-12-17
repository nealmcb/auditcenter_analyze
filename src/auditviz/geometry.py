"""The comparison-audit arithmetic behind the reachability plane's lines and regions.

Written 2026-12-09 for idea 3 of the visualization plan. With no
discrepancies, a ballot-level comparison audit of a contest with diluted margin ``m`` (margin in
votes over the contest's ballot cards) needs about ``2 * gamma * ln(1/alpha) / m`` ballot cards
to reach risk ``alpha`` (the same formula as the analysis pipeline's). On a
plane of margin share (x) against ballot cards (y):

* the cards needed depend on x alone, so lines of equal cards needed are vertical;
* a full hand count of ``N`` cards is cheaper once ``N * m`` (the margin in votes) falls below
  ``2 * gamma * ln(1/alpha)``, about 7.3 votes at 3% risk: a diagonal;
* a share ``r`` of the contest's cards is needed along the diagonal ``N * m = k / r``;
* a contest is out of reach (REACH = 400 cards at 20% risk)
  when it has more than 400 ballot cards and needs more than 400 cards to reach 20%: the
  upper-left rectangle left of ``m = 2 * gamma * ln 5 / 400`` (0.84%) and above 400 cards.
"""

from __future__ import annotations

import math

GAMMA = 1.03905
REACH_CARDS = 400
REACH_RISK = 0.20


def k(alpha: float, gamma: float = GAMMA) -> float:
    """``2 * gamma * ln(1/alpha)``: margin in votes at which a full count costs the same as the
    sample, and the numerator of the cards-needed formula.

    >>> round(k(0.03), 3), round(k(0.20), 3)
    (7.287, 3.345)
    """
    return 2 * gamma * math.log(1 / alpha)


def cards_needed(margin_share: float, alpha: float) -> float:
    """Ballot cards needed at ``alpha`` with no discrepancies, uncapped.

    >>> round(cards_needed(0.01, 0.03))
    729
    """
    return k(alpha) / margin_share


def margin_for_cards(cards: float, alpha: float) -> float:
    """The margin share at which ``cards`` ballot cards reach ``alpha``.

    >>> round(margin_for_cards(400, 0.2) * 100, 3)
    0.836
    """
    return k(alpha) / cards


def reach_margin() -> float:
    """Margin share below which a contest of more than 400 ballot cards is out of reach."""
    return margin_for_cards(REACH_CARDS, REACH_RISK)


def is_out_of_reach(margin_share: float, cards: float) -> bool:
    """The analysis pipeline's out-of-reach test at REACH.

    >>> is_out_of_reach(0.002, 50_000), is_out_of_reach(0.002, 300), is_out_of_reach(0.05, 50_000)
    (True, False, False)
    """
    return cards > REACH_CARDS and math.ceil(cards_needed(margin_share, REACH_RISK)) > REACH_CARDS


def share_diagonal(rate: float, alpha: float, xs: list[float]) -> list[float]:
    """Ballot cards ``N`` along the line where a share ``rate`` of a contest's cards is needed to
    reach ``alpha``: ``N = k(alpha) / (rate * m)`` for each margin share ``m`` in ``xs``.

    >>> [round(v) for v in share_diagonal(1.0, 0.03, [0.01, 0.1])]
    [729, 73]
    """
    return [k(alpha) / (rate * m) for m in xs]
