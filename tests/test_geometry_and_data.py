"""Tests for auditviz's arithmetic and contest classification (written 2026-12-09)."""

import doctest

import auditviz.data
import auditviz.geometry
from auditviz.data import contest_class
from auditviz.geometry import cards_needed, is_out_of_reach, reach_margin


def test_doctests():
    for mod in (auditviz.geometry, auditviz.data):
        assert doctest.testmod(mod).failed == 0


def test_reach_boundary_matches_cards_needed():
    m = reach_margin()
    assert abs(cards_needed(m, 0.2) - 400) < 1e-9
    assert is_out_of_reach(m * 0.99, 10_000)
    assert not is_out_of_reach(m * 1.01, 10_000)


def test_arvada_2023_is_reachable():
    # City of Arvada Mayor 2023: 464 votes on 46,729 ballot cards, so 337 cards reach 20% risk,
    # inside the 400-card reach test, though the real audit examined only 50 of its cards.
    assert round(cards_needed(464 / 46_729, 0.2)) == 337
    assert not is_out_of_reach(464 / 46_729, 46_729)


def test_class_precedence():
    assert contest_class({"status": "uncontested"}) == "uncontested"
    assert contest_class({"status": "irv"}) == "irv"
    assert contest_class({"status": "audited", "margin_votes": 0}) == "tie"
    assert (
        contest_class({"status": "audited", "targeted": True, "out_of_reach": True}) == "targeted"
    )
    assert contest_class({"status": "no cards"}) == "no data"


def test_render_doctests() -> None:
    """auditviz.render.pack's doctest (page data packing, 2026-12-09)."""
    import doctest

    import auditviz.render

    assert doctest.testmod(auditviz.render).failed == 0


def test_pack_keeps_values_and_small_lists() -> None:
    from auditviz.render import pack

    rows = [{"a": i, "b": 0.123456789, "c": None if i else "x"} for i in range(60)]
    p = pack({"rows": rows, "few": [{"a": 1}]})
    assert p["few"] == [{"a": 1}]
    assert p["rows"]["__f"] == ["a", "b", "c"]
    assert p["rows"]["__r"][0] == [0, 0.1235, "x"] and p["rows"]["__r"][1] == [1, 0.1235, None]
