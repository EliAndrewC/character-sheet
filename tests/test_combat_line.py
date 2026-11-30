"""The combat page's line: where each card stands, shoulder to shoulder
(npcs.line_slots / set_line, the /order route with ``slots``, and the
``slot`` both state payloads carry). The drag's placement is
app/static/js/combat_line.js, tested in tests/js/combat_line.test.js."""

import pytest

from app.models import Character, GamingGroup
from app.services import combat_view as cv
from app.services import npcs

GM = "183026066498125825"
PLAYER = {"X-Test-User": "test_user_1:player"}


@pytest.fixture
def fight(client):
    s = client._test_session_factory()
    g = GamingGroup(name="Tuesday")
    s.add(g)
    s.flush()
    pcs = [Character(name=n, owner_discord_id="test_user_1", gaming_group_id=g.id) for n in ("A", "B", "C")]
    s.add_all(pcs)
    s.flush()
    enc = npcs.start_encounter(s, g.id, "Line")
    made = npcs.generate(s, g, enc, GM, [{"npc_type": "wave_man", "count": 2, "earned_xp": 0,
                                          "roll_extra": False, "names": ["X", "Y"]}])
    s.commit()
    yield {"s": s, "g": g, "enc": enc, "pcs": [p.id for p in pcs], "npcs": [n.id for n in made]}
    s.close()


def _slots(fight):
    return npcs.line_slots(fight["enc"], fight["pcs"], fight["npcs"])


def test_with_nothing_saved_each_side_stacks_from_the_top(fight):
    a, b, c = fight["pcs"]
    x, y = fight["npcs"]
    assert _slots(fight) == {"pcs": {a: 0, b: 2, c: 4}, "npcs": {x: 0, y: 2}}
    assert npcs.line_slots(None, [a], []) == {"pcs": {a: 0}, "npcs": {}}


def test_a_saved_line_is_kept_and_newcomers_stand_below(fight):
    a, b, c = fight["pcs"]
    x, y = fight["npcs"]
    npcs.set_line(fight["s"], fight["enc"], {"pcs": {a: 0, b: 2, c: 4}, "npcs": {str(x): 1, y: 3}},
                  fight["pcs"], fight["npcs"])
    assert _slots(fight)["npcs"] == {x: 1, y: 3}
    # Someone who joined since has no place: just below their side's last.
    assert npcs.line_slots(fight["enc"], fight["pcs"], [x, y, 999])["npcs"] == {x: 1, y: 3, 999: 5}
    # A saved place that would overlap the card above falls back below it.
    fight["enc"].standing_order = {**fight["enc"].standing_order,
                                   "slots": {"pcs": {}, "npcs": {str(x): 3, str(y): 4}}}
    assert _slots(fight)["npcs"] == {x: 3, y: 5}


def test_set_line_compresses_and_orders_each_side(fight):
    a, b, c = fight["pcs"]
    x, y = fight["npcs"]
    rev = fight["enc"].rev
    # Gaps no card covers go; each side's standing order follows its slots.
    npcs.set_line(fight["s"], fight["enc"], {"pcs": {a: 10, b: 2, c: 6}, "npcs": {x: 3, y: 12}},
                  fight["pcs"], fight["npcs"])
    assert _slots(fight) == {"pcs": {b: 0, c: 3, a: 5}, "npcs": {x: 1, y: 7}}
    assert fight["enc"].standing_order["pcs"] == [b, c, a]
    assert fight["enc"].standing_order["npcs"] == [x, y]
    assert fight["enc"].rev == rev + 1


@pytest.mark.parametrize("bad,why", [
    ([], "both sides"),
    ({"pcs": {}}, "both sides"),
    ({"pcs": [], "npcs": {}}, "map character ids"),
    ({"pcs": {"a": 0}, "npcs": {}}, "map character ids"),
    ({"pcs": {"1": 0}, "npcs": {}}, "everyone on that side"),
])
def test_set_line_refuses_a_malformed_line(fight, bad, why):
    with pytest.raises(ValueError, match=why):
        npcs.set_line(fight["s"], fight["enc"], bad, [], [])


@pytest.mark.parametrize("place,why", [(-1, "whole number"), (True, "whole number"), ("2", "whole number"),
                                       (1001, "whole number"), (1, "same place")])
def test_set_line_refuses_bad_places(fight, place, why):
    a, b, c = fight["pcs"]
    x, y = fight["npcs"]
    with pytest.raises(ValueError, match=why):
        npcs.set_line(fight["s"], fight["enc"], {"pcs": {a: 0, b: place, c: 6}, "npcs": {x: 0, y: 2}},
                      fight["pcs"], fight["npcs"])


def test_reordering_one_side_keeps_its_stagger(fight):
    """The narrow-screen drag (and a tab from before the line) posts a side's
    order: that side takes its old places in the new order."""
    a, b, c = fight["pcs"]
    x, y = fight["npcs"]
    npcs.set_line(fight["s"], fight["enc"], {"pcs": {a: 0, b: 2, c: 4}, "npcs": {x: 1, y: 3}},
                  fight["pcs"], fight["npcs"])
    npcs.set_standing_order(fight["s"], fight["enc"], "npcs", [y, x], fight["npcs"])
    assert _slots(fight)["npcs"] == {y: 1, x: 3}
    # Saved places for a different set of members are dropped, not guessed at.
    fight["enc"].standing_order = {**fight["enc"].standing_order,
                                   "slots": {"pcs": {str(a): 0}, "npcs": {str(x): 1, str(y): 3}}}
    npcs.set_standing_order(fight["s"], fight["enc"], "pcs", [c, b, a], fight["pcs"])
    assert "pcs" not in fight["enc"].standing_order["slots"]
    standing = fight["enc"].standing_order["pcs"]  # what _sides passes in
    assert npcs.line_slots(fight["enc"], standing, fight["npcs"])["pcs"] == {c: 0, b: 2, a: 4}
    # With no saved places at all, a reorder saves none.
    fight["enc"].standing_order = {}
    npcs.set_standing_order(fight["s"], fight["enc"], "pcs", [b, a, c], fight["pcs"])
    assert fight["enc"].standing_order["slots"] == {}


def test_both_states_carry_each_cards_slot(fight):
    a, b, c = fight["pcs"]
    x, y = fight["npcs"]
    npcs.set_line(fight["s"], fight["enc"], {"pcs": {a: 0, b: 2, c: 4}, "npcs": {x: 1, y: 3}},
                  fight["pcs"], fight["npcs"])
    for state in (cv.public_state(fight["s"], fight["g"]), cv.gm_state(fight["s"], fight["g"])):
        assert {p["id"]: p["slot"] for p in state["pcs"]} == {a: 0, b: 2, c: 4}
        assert {n["id"]: n["slot"] for n in state["npcs"]} == {x: 1, y: 3}


def test_the_order_route_saves_the_line(client, fight):
    a, b, c = fight["pcs"]
    x, y = fight["npcs"]
    gid = fight["g"].id
    line = {"pcs": {a: 0, b: 2, c: 4}, "npcs": {x: 1, y: 3}}
    assert client.post(f"/groups/{gid}/combat/order", json={"slots": line}, headers=PLAYER).status_code == 403
    r = client.post(f"/groups/{gid}/combat/order", json={"slots": line})
    assert r.status_code == 200, r.text
    state = client.get(f"/groups/{gid}/combat/state").json()
    assert [n["slot"] for n in state["npcs"]] == [1, 3]
    r = client.post(f"/groups/{gid}/combat/order", json={"slots": {"pcs": {a: 0}, "npcs": {}}})
    assert r.status_code == 400 and "everyone" in r.json()["error"]
    # The side-order form still works.
    r = client.post(f"/groups/{gid}/combat/order", json={"side": "npcs", "ids": [y, x]})
    assert r.status_code == 200
    assert [n["id"] for n in client.get(f"/groups/{gid}/combat/state").json()["npcs"]] == [y, x]
