"""Server-side NPC actions, the combat page's state, and its routes
(app/services/combat_actions.py, combat_view.py, app/routes/combat.py)."""

import json
import re

import pytest

from app.models import Character, Encounter, GamingGroup, RollHistory
from app.services import combat_actions as ca
from app.services import combat_view as cv
from app.services import fight_log
from app.services import npcs
from app.services.per_adventure import per_adventure_abilities, remaining
from tests.div_balance import assert_divs_balanced

GM = "183026066498125825"
PLAYER = {"X-Test-User": "test_user_1:player"}


class ConstRng:
    """Every die shows ``value`` (never 10, so nothing explodes)."""

    def __init__(self, value=5):
        self.value = value

    def randint(self, a, b):
        return self.value


@pytest.fixture
def world(client):
    """A group with one visible PC, one hidden PC, an active fight and one Wave Man."""
    s = client._test_session_factory()
    g = GamingGroup(name="Tuesday")
    s.add(g)
    s.flush()
    pc = Character(name="Yudai", owner_discord_id="test_user_1", gaming_group_id=g.id,
                   school="akodo_bushi", school_ring_choice="Water", parry=3, ring_earth=2,
                   knacks={"double_attack": 1, "feint": 1, "iaijutsu": 1})
    hidden = Character(name="Secret", owner_discord_id="test_user_1", gaming_group_id=g.id, is_hidden=True)
    s.add_all([pc, hidden])
    s.flush()
    enc = npcs.start_encounter(s, g.id, "Ambush")
    (npc,) = npcs.generate(s, g, enc, GM, [{"npc_type": "wave_man", "count": 1, "earned_xp": 50,
                                            "roll_extra": False, "combat_share": 0.74}])
    s.commit()
    yield {"s": s, "g": g, "pc": pc, "hidden": hidden, "enc": enc, "npc": npc}
    s.close()


def _dice(npc, values=(3, 7)):
    npc.action_dice = [{"value": v, "spent": False} for v in values]


def _act(world, kind="other", label="Taunts", **kw):
    """A fight action, as the sheet's roller logs one (fight_log)."""
    fight_log._log(world["s"], world["enc"], world["npc"], kind, label, **kw)


# ---------------------------------------------------------------------------
# Service: helpers
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Rounds
# ---------------------------------------------------------------------------

def test_new_round_rolls_for_fighters_and_clears_the_downed(world):
    s, enc, npc = world["s"], world["enc"], world["npc"]
    g = world["g"]
    (down,) = npcs.generate(s, g, enc, GM, [{"npc_type": "wave_man", "count": 1}])
    npcs.set_status(s, enc, down, "dead")
    down.action_dice = [{"value": 4, "spent": False}]
    rolled = ca.new_round(s, enc, GM, rng=ConstRng(4))
    assert enc.current_round == 1
    assert list(rolled) == [npc.id]
    assert npc.action_dice and all(d["spent"] is False for d in npc.action_dice)
    assert down.action_dice == []
    assert s.query(RollHistory).filter_by(character_id=npc.id, roll_key="initiative").count() == 1


# ---------------------------------------------------------------------------

def test_tn_to_be_hit_is_public_once_the_npc_was_attacked(world):
    """Unknown to players until the NPC has taken damage or parried in this
    fight: either one means somebody attacked it."""
    s, g, npc = world["s"], world["g"], world["npc"]
    assert cv.public_state(s, g)["npcs"][0]["tn_to_be_hit"] is None
    _act(world, kind="attack", label="Attack", total=20)
    assert cv.public_state(s, g)["npcs"][0]["tn_to_be_hit"] is None  # its own attack says nothing
    _act(world, kind="parry", label="Parry", total=20)
    assert cv.public_state(s, g)["npcs"][0]["tn_to_be_hit"] == ca.tn_to_be_hit(npc)


def test_tn_to_be_hit_is_public_once_the_npc_has_wounds(world):
    s, g, enc, npc = world["s"], world["g"], world["enc"], world["npc"]
    npc.current_light_wounds = 5
    s.flush()
    assert cv.public_state(s, g)["npcs"][0]["tn_to_be_hit"] == ca.tn_to_be_hit(npc)
    ca.set_tracking(s, enc, npc, light=0, serious=0)  # the GM undoing a mistake
    assert cv.public_state(s, g)["npcs"][0]["tn_to_be_hit"] is None


# ---------------------------------------------------------------------------
# Wounds
# ---------------------------------------------------------------------------

def test_dying_threshold_counts_permanent_wound_and_great_destiny(world):
    s, g, enc, pc, npc = world["s"], world["g"], world["enc"], world["pc"], world["npc"]
    pc.ring_earth = 3
    pc.disadvantages = ["permanent_wound"]
    s.flush()
    (row,) = cv.gm_state(s, g)["pcs"]
    assert row["max_serious_wounds"] == 5  # 2 x 3, less one
    pc.disadvantages, pc.advantages = [], ["great_destiny"]
    s.flush()
    assert cv.gm_state(s, g)["pcs"][0]["max_serious_wounds"] == 7
    pc.disadvantages = ["permanent_wound"]
    s.flush()
    assert cv.gm_state(s, g)["pcs"][0]["max_serious_wounds"] == 6  # they cancel out

    # The NPC "down" prompt uses the same threshold.
    npc.ring_earth = 2
    npc.disadvantages = ["permanent_wound"]
    assert ca.set_tracking(s, enc, npc, serious=3)["down_prompt"] is True
    npc.disadvantages, npc.advantages = [], ["great_destiny"]
    assert ca.set_tracking(s, enc, npc, serious=4)["down_prompt"] is False
    assert ca.set_tracking(s, enc, npc, serious=5)["down_prompt"] is True


def test_set_tracking(world):
    s, enc, npc = world["s"], world["enc"], world["npc"]
    with pytest.raises(ca.ActionError):
        ca.set_tracking(s, enc, npc, light=-1)
    assert ca.set_tracking(s, enc, npc, light=4, serious=1, void=0) == {"down_prompt": False}
    assert (npc.current_light_wounds, npc.current_serious_wounds, npc.current_void_points) == (4, 1, 0)
    assert ca.set_tracking(s, enc, npc)["down_prompt"] is False
    npcs.set_status(s, enc, npc, "unconscious")
    assert ca.set_tracking(s, enc, npc, serious=20)["down_prompt"] is False  # already down


def test_down_prompt_needs_the_npc_in_the_fight(world):
    npc = world["npc"]
    npc.current_serious_wounds = 99
    assert ca._down_prompt(Encounter(), npc) is False


# ---------------------------------------------------------------------------
# State payloads
# ---------------------------------------------------------------------------

_PUBLIC_NPC_KEYS = {"id", "name", "headshot", "slot", "light_wounds", "serious_wounds", "down",
                    "spent_dice", "unknown_dice", "tn_to_be_hit", "impaired",
                    # None unless a PC in the fight knows it (Kakita 3rd Dan, Kitsuki 4th Dan)
                    "next_action"}


def _spend(npc, *indices, spent=True):
    dice = [dict(d) for d in npc.action_dice]
    for i in indices:
        dice[i]["spent"] = spent
    npc.action_dice = dice


def test_public_state_is_the_allow_list(world):
    s, g, enc = world["s"], world["g"], world["enc"]
    ca.new_round(s, enc, GM, rng=ConstRng(3))
    _act(world, kind="attack", label="Attack", total=20)
    state = cv.public_state(s, g)
    assert set(state) == {"rev", "group", "encounter", "pcs", "npcs", "reach", "duels"}
    assert state["encounter"] == {"name": "Ambush", "round": 1, "phase": 0}
    assert [p["name"] for p in state["pcs"]] == ["Yudai"]  # the hidden PC is not in the fight
    # headshot: the art the group page already shows; slot: where the card
    # stands in the line (npcs.line_slots). Both public (GM, 2026-11-29).
    assert set(state["pcs"][0]) == {"id", "name", "headshot", "slot", "light_wounds", "serious_wounds",
                                     "action_dice", "impaired", "phase_abilities"}
    (row,) = state["npcs"]
    assert set(row) == _PUBLIC_NPC_KEYS  # an NPC's rolls are not public, only its spent dice


def test_players_see_spent_dice_and_the_actions_they_know_of(world):
    """Spent dice are public, with their values; unspent ones never are.
    From round 2, "?" dice stand for the most actions the NPC has spent in
    an earlier round of this fight, and turn into spent dice as it acts."""
    s, g, enc, npc = world["s"], world["g"], world["enc"], world["npc"]
    ca.new_round(s, enc, GM, rng=ConstRng(3))
    assert len(npc.action_dice) >= 2
    row = cv.public_state(s, g)["npcs"][0]
    assert (row["spent_dice"], row["unknown_dice"]) == ([], 0)  # round 1: nothing known yet
    _spend(npc, 0)
    _spend(npc, 0, spent=False)  # changed its mind...
    _spend(npc, 0)               # ...and spent it again: still one action
    _spend(npc, 1)
    s.flush()
    row = cv.public_state(s, g)["npcs"][0]
    assert row["spent_dice"] == [npc.action_dice[0]["value"], npc.action_dice[1]["value"]]
    assert row["unknown_dice"] == 0
    ca.new_round(s, enc, GM, rng=ConstRng(3))
    row = cv.public_state(s, g)["npcs"][0]
    assert (row["spent_dice"], row["unknown_dice"]) == ([], 2)
    _spend(npc, 0)
    s.flush()
    row = cv.public_state(s, g)["npcs"][0]
    assert (row["spent_dice"], row["unknown_dice"]) == ([npc.action_dice[0]["value"]], 1)


def test_players_see_who_is_impaired(world):
    s, g, npc, pc = world["s"], world["g"], world["npc"], world["pc"]
    state = cv.public_state(s, g)
    assert state["npcs"][0]["impaired"] is False and state["pcs"][0]["impaired"] is False
    npc.current_serious_wounds = npc.ring_earth
    pc.current_serious_wounds = pc.ring_earth
    s.flush()
    state = cv.public_state(s, g)
    assert state["npcs"][0]["impaired"] is True and state["pcs"][0]["impaired"] is True


def test_known_actions_are_the_most_spent_in_any_earlier_round(world):
    s, g, enc, npc = world["s"], world["g"], world["enc"], world["npc"]
    ca.new_round(s, enc, GM, rng=ConstRng(3))
    _spend(npc, 0, 1)
    ca.new_round(s, enc, GM, rng=ConstRng(3))
    _spend(npc, 0)
    # A mid-round initiative reroll keeps this round's count out of "known".
    ca.roll_initiative(s, enc, npc, GM, rng=ConstRng(3))
    assert cv.public_state(s, g)["npcs"][0]["unknown_dice"] == 2
    _spend(npc, 0, 1)
    ca.new_round(s, enc, GM, rng=ConstRng(3))
    assert cv.public_state(s, g)["npcs"][0]["unknown_dice"] == 2


def test_public_state_without_a_fight(client):
    s = client._test_session_factory()
    g = GamingGroup(name="Quiet")
    s.add(g)
    s.flush()
    state = cv.public_state(s, g)
    assert state["encounter"] is None and state["npcs"] == [] and state["rev"] == "none"
    assert cv.gm_state(s, g)["encounter"] is None
    s.close()


def test_gm_state_has_everything(world):
    s, g, enc, npc = world["s"], world["g"], world["enc"], world["npc"]
    _dice(npc)
    _act(world, kind="attack", label="Attack", total=20, target=world["pc"].id)
    state = cv.gm_state(s, g)
    assert state["gm"] is True and state["encounter"]["id"] == enc.id
    row = state["npcs"][0]
    for key in ("void", "void_max", "tn_to_be_hit", "action_dice", "status",
                "combat_share", "bonuses", "sheet_url", "max_serious_wounds"):
        assert key in row
    (action,) = state["actions"]
    assert action["target"] == "Yudai" and action["npc"] == npc.name
    before = state["rev"]
    npc.current_light_wounds = 7
    s.flush()
    assert cv.gm_state(s, g)["rev"] != before


def test_bonuses_read_counters_and_toggles():
    c = Character(name="x", school="kitsune_warden",
                  knacks={"absorb_void": 3, "commune": 3, "iaijutsu": 3},
                  skills={"precepts": 2}, advantages=["lucky"],
                  adventure_state={"adventure_raises_used": 1, "lucky_used": True})
    got = {b["id"]: b for b in (remaining(c, a) for a in per_adventure_abilities(c))}
    assert got["adventure_raises"] == {"id": "adventure_raises", "name": got["adventure_raises"]["name"],
                                       "left": 3, "max": 4}
    assert got["lucky_used"]["used"] is True
    assert got["absorb_void"]["left"] == 3


def test_combat_rolls_cover_the_fight_window(world):
    s, g, enc = world["s"], world["g"], world["enc"]
    ca.new_round(s, enc, GM, rng=ConstRng(3))
    s.add(RollHistory(character_id=world["pc"].id, roll_key="attack", actor_discord_id="test_user_1",
                      payload={"title": "Attack", "total": 30, "kept": [{"parts": [10, 4]}], "dropped": []}))
    s.flush()
    rows = cv.combat_rolls(s, g, enc)
    assert [r["is_npc"] for r in rows] == [True, False]
    assert rows[1]["kept"] == [14] and rows[1]["total"] == 30
    npcs.end_encounter(s, enc)
    assert len(cv.combat_rolls(s, g, enc)) == 2
    empty = GamingGroup(name="Empty")
    s.add(empty)
    s.flush()
    lonely = npcs.start_encounter(s, empty.id)
    assert cv.combat_rolls(s, empty, lonely) == []


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

def _url(world, path):
    return f"/groups/{world['g'].id}/combat{path}"


def test_page_and_state_for_gm_and_public(client, world):
    gm_page = client.get(_url(world, ""))
    assert gm_page.status_code == 200 and "Add opponents" in gm_page.text
    public = client.get(_url(world, ""), headers=PLAYER)
    assert public.status_code == 200 and 'data-testid="builder"' in public.text
    assert '"earned_xp"' not in public.text  # the embedded state is the public one
    assert '"earned_xp"' in gm_page.text
    assert client.get(_url(world, "/state")).json()["gm"] is True
    assert "gm" not in client.get(_url(world, "/state"), headers=PLAYER).json()
    assert client.get("/groups/999/combat").status_code == 404
    assert client.get("/groups/999/combat/state").status_code == 404


def test_the_gm_can_open_this_one_tab_as_the_player_view(client, world):
    """?view=player renders exactly what a player gets, for the GM too, so a
    screen-shared tab shows nothing the players may not see; the GM's other
    tabs are untouched."""
    shared = client.get(_url(world, "?view=player"))
    assert shared.status_code == 200
    assert '"earned_xp"' not in shared.text and 'data-testid="builder"' in shared.text
    assert 'data-testid="leave-player-view"' in shared.text
    state = client.get(_url(world, "/state?view=player")).json()
    # What a player who could edit every PC gets: each card shows its
    # player's controls, so a screen share shows players where to click.
    assert all(pc["mine"] for pc in state["pcs"])
    assert state == client.get(_url(world, "/state"), headers=PLAYER).json()
    gm = client.get(_url(world, ""))
    assert 'data-testid="open-player-view"' in gm.text and '"earned_xp"' in gm.text
    # A player asking for it gets what they always get, without the way back.
    player = client.get(_url(world, "?view=player"), headers=PLAYER)
    assert 'data-testid="leave-player-view"' not in player.text
    assert 'data-testid="open-player-view"' not in player.text


def test_combat_rolls_page(client, world):
    assert client.get(_url(world, "/rolls"), headers=PLAYER).status_code == 403
    assert client.get("/groups/999/combat/rolls").status_code == 404
    client.post(_url(world, "/new-round"))
    page = client.get(_url(world, "/rolls"))
    assert page.status_code == 200 and 'data-testid="roll-row"' in page.text
    assert client.get(_url(world, f"/rolls?encounter={world['enc'].id}")).status_code == 200
    s = client._test_session_factory()
    lonely = GamingGroup(name="No fights")
    s.add(lonely)
    s.commit()
    assert "No fights yet" in client.get(f"/groups/{lonely.id}/combat/rolls").text
    s.close()


def test_action_routes_end_to_end(client, world):
    npc_id = world["npc"].id
    assert client.post(_url(world, "/new-round")).json()["round"] == 1
    assert client.post(_url(world, f"/npcs/{npc_id}/initiative")).status_code == 200
    assert client.post(_url(world, f"/npcs/{npc_id}/tracking"), json={"light": 2}).json() == {"down_prompt": False}
    # The old quick-action routes are gone: the sheet's roller makes those rolls.
    for gone in ("attack", "parry", "other", "take-damage", "take-serious-wound"):
        assert client.post(_url(world, f"/npcs/{npc_id}/{gone}"), json={}).status_code in (404, 405)


def test_action_route_errors(client, world):
    npc_id = world["npc"].id
    base = f"/npcs/{npc_id}"
    assert client.post(_url(world, f"{base}/tracking"), json={"void": -1}).status_code == 400
    assert client.post(_url(world, "/npcs/99999/initiative"), json={}).status_code == 404
    assert client.post(_url(world, "/new-round"), json={}, headers=PLAYER).status_code == 403
    assert client.post(_url(world, f"{base}/initiative"), json={}, headers=PLAYER).status_code == 403
    assert client.post("/groups/999/combat/new-round").status_code == 404
    client.post(_url(world, "/end"))
    assert client.post(_url(world, "/new-round")).status_code == 409
    assert client.post(_url(world, f"{base}/initiative"), json={}).status_code == 409


@pytest.mark.parametrize("path", ["initiative", "tracking", "status", "remove", "rebuild", "rename"])
def test_action_routes_404_for_an_npc_not_in_the_fight(client, world, path):
    assert client.post(_url(world, f"/npcs/99999/{path}"), json={}).status_code == 404


def test_public_view_hides_spent_pc_dice(world):
    s, g, pc = world["s"], world["g"], world["pc"]
    pc.action_dice = [{"value": 2, "spent": True}, {"value": 6, "spent": False}]
    s.flush()
    (row,) = cv.public_state(s, g)["pcs"]
    assert row["action_dice"] == [{"value": 6}]


# ---------------------------------------------------------------------------
# The NPC roll overlay (the sheet's own die menu and roll modals)
# ---------------------------------------------------------------------------

def test_npc_roller_overlay_serves_the_sheets_roller(client, world):
    s, npc, pc = world["s"], world["npc"], world["pc"]
    _dice(npc, (3, 7))
    s.commit()
    page = client.get(_url(world, f"/roller/{npc.id}?die=1&x=100&y=50"))
    assert page.status_code == 200
    html = page.text
    assert 'x-data="diceRoller()"' in html and 'id="roll-formulas"' in html
    assert 'data-action-die-menu-item="attack"' in html and 'data-testid="npc-roller"' in html
    assert "<nav" not in html and "<footer" not in html
    targets = re.search(r'id="combat-targets">(.*?)</script>', html, re.S).group(1)
    assert json.loads(targets) == [{"id": pc.id, "name": "Yudai", "parry": 3, "tn": ca.tn_to_be_hit(pc)}]
    assert "lwPlusModal = true" not in html
    assert_divs_balanced(html, "NPC roll overlay")
    wounds = client.get(_url(world, f"/roller/{npc.id}?wounds=1")).text
    assert "Light Wounds" in wounds and "lwPlusModal = true" in wounds
    assert_divs_balanced(wounds, "NPC roll overlay (wounds)")


def test_npc_roller_overlay_is_the_gms_and_only_for_npcs_in_the_fight(client, world):
    s, npc, pc = world["s"], world["npc"], world["pc"]
    assert client.get(_url(world, f"/roller/{npc.id}"), headers=PLAYER).status_code == 403
    assert client.get(_url(world, f"/roller/{world['hidden'].id}")).status_code == 404
    assert client.get(_url(world, "/roller/99999")).status_code == 404
    assert client.get(f"/groups/999/combat/roller/{npc.id}").status_code == 404
    npcs.end_encounter(s, world["enc"])
    s.commit()
    assert client.get(_url(world, f"/roller/{npc.id}")).status_code == 404


# ---------------------------------------------------------------------------
# Standing order (drag to reorder each side)
# ---------------------------------------------------------------------------

@pytest.fixture
def lineup(client, world):
    """A second visible PC and a second NPC, so each side can be reordered."""
    s, g, enc = world["s"], world["g"], world["enc"]
    pc2 = Character(name="Aiko", owner_discord_id="test_user_1", gaming_group_id=g.id,
                    school="akodo_bushi", school_ring_choice="Water",
                    knacks={"double_attack": 1, "feint": 1, "iaijutsu": 1})
    s.add(pc2)
    (npc2,) = npcs.generate(s, g, enc, GM, [{"npc_type": "wave_man", "count": 1, "earned_xp": 50,
                                             "roll_extra": False, "combat_share": 0.74}])
    s.commit()
    return {**world, "pc2": pc2, "npc2": npc2}


def _order(client, world, side, ids, **kw):
    return client.post(_url(world, "/order"), json={"side": side, "ids": ids}, **kw)


def test_each_side_keeps_the_order_the_gm_drags_it_into(client, lineup):
    w = lineup
    s, g = w["s"], w["g"]
    pcs_default = [p["id"] for p in cv.public_state(s, g)["pcs"]]
    assert pcs_default == [w["pc2"].id, w["pc"].id]  # by name: Aiko, Yudai
    assert _order(client, w, "pcs", [w["pc"].id, w["pc2"].id]).status_code == 200
    assert _order(client, w, "npcs", [w["npc2"].id, w["npc"].id]).status_code == 200
    s.expire_all()
    for state in (cv.public_state(s, g), cv.gm_state(s, g)):
        assert [p["id"] for p in state["pcs"]] == [w["pc"].id, w["pc2"].id]
        assert [n["id"] for n in state["npcs"]] == [w["npc2"].id, w["npc"].id]


def test_someone_who_joins_later_stands_at_the_end(client, lineup):
    w = lineup
    s, g, enc = w["s"], w["g"], w["enc"]
    _order(client, w, "npcs", [w["npc2"].id, w["npc"].id])
    (npc3,) = npcs.generate(s, g, enc, GM, [{"npc_type": "wave_man", "count": 1, "earned_xp": 50,
                                             "roll_extra": False, "combat_share": 0.74}])
    s.commit()
    s.expire_all()
    assert [n["id"] for n in cv.public_state(s, g)["npcs"]] == [w["npc2"].id, w["npc"].id, npc3.id]


@pytest.mark.parametrize("side,ids,status", [
    ("pcs", "x", 400),
    ("pcs", ["a"], 400),
    ("left", [], 400),
])
def test_bad_orders_are_refused(client, lineup, side, ids, status):
    assert _order(client, lineup, side, ids).status_code == status


def test_an_order_must_be_exactly_that_sides_members(client, lineup):
    w = lineup
    pcs = [w["pc"].id, w["pc2"].id]
    assert _order(client, w, "pcs", pcs[:1]).status_code == 400                   # one missing
    assert _order(client, w, "pcs", pcs + [w["npc"].id]).status_code == 400       # an NPC on the PC side
    assert _order(client, w, "npcs", [w["npc"].id, w["pc"].id]).status_code == 400  # a PC on the NPC side
    assert _order(client, w, "pcs", [pcs[0], pcs[0]]).status_code == 400          # twice
    assert _order(client, w, "pcs", pcs, headers=PLAYER).status_code == 403
    client.post(_url(w, "/end"))
    assert _order(client, w, "pcs", pcs).status_code == 409


# ---------------------------------------------------------------------------
# Striking distance: undirected PC <-> NPC lines
# ---------------------------------------------------------------------------

def _reach(client, world, pc, npc, on=True, **kw):
    return client.post(_url(world, "/reach"), json={"pc_id": pc, "npc_id": npc, "on": on}, **kw)


def test_the_gm_marks_who_can_strike_whom(client, lineup):
    w = lineup
    s, g = w["s"], w["g"]
    pc, npc, npc2 = w["pc"].id, w["npc"].id, w["npc2"].id
    assert _reach(client, w, pc, npc).status_code == 200
    assert _reach(client, w, pc, npc2).status_code == 200
    assert _reach(client, w, pc, npc).status_code == 200  # twice is still one line
    s.expire_all()
    assert cv.gm_state(s, g)["reach"] == [[pc, npc], [pc, npc2]]
    assert cv.public_state(s, g)["reach"] == [[pc, npc], [pc, npc2]]
    assert _reach(client, w, pc, npc, on=False).status_code == 200
    s.expire_all()
    assert cv.public_state(s, g)["reach"] == [[pc, npc2]]


def test_hidden_lines_reach_no_player(client, lineup):
    w = lineup
    s, g = w["s"], w["g"]
    _reach(client, w, w["pc"].id, w["npc"].id)
    r = client.post(_url(w, "/reach-visible"), json={"visible": False})
    assert r.status_code == 200
    s.expire_all()
    assert cv.public_state(s, g)["reach"] == []
    gm = cv.gm_state(s, g)
    assert gm["show_reach"] is False and gm["reach"] == [[w["pc"].id, w["npc"].id]]  # kept for later
    client.post(_url(w, "/reach-visible"), json={"visible": True})
    s.expire_all()
    assert cv.public_state(s, g)["reach"] == [[w["pc"].id, w["npc"].id]]


def test_a_line_to_someone_who_left_is_not_drawn(client, lineup):
    w = lineup
    s, g = w["s"], w["g"]
    _reach(client, w, w["pc"].id, w["npc2"].id)
    client.post(_url(w, f"/npcs/{w['npc2'].id}/remove"))
    s.expire_all()
    assert cv.public_state(s, g)["reach"] == []


@pytest.mark.parametrize("status", ["unconscious", "dead"])
def test_going_down_clears_that_npcs_lines(client, lineup, status):
    """Knocked out of the fight, an NPC strikes no one: its lines go, others
    stay, and the GM can draw one back."""
    w = lineup
    s, g = w["s"], w["g"]
    pc, pc2, npc, npc2 = w["pc"].id, w["pc2"].id, w["npc"].id, w["npc2"].id
    for a, b in ((pc, npc), (pc2, npc), (pc, npc2)):
        _reach(client, w, a, b)
    assert client.post(_url(w, f"/npcs/{npc}/status"), json={"status": status}).status_code == 200
    s.expire_all()
    assert cv.gm_state(s, g)["reach"] == [[pc, npc2]]
    assert _reach(client, w, pc, npc).status_code == 200
    s.expire_all()
    assert cv.gm_state(s, g)["reach"] == [[pc, npc2], [pc, npc]]


def test_a_fighting_status_keeps_the_lines(client, lineup):
    w = lineup
    s, g = w["s"], w["g"]
    _reach(client, w, w["pc"].id, w["npc"].id)
    client.post(_url(w, f"/npcs/{w['npc'].id}/status"), json={"status": "fighting"})
    s.expire_all()
    assert cv.gm_state(s, g)["reach"] == [[w["pc"].id, w["npc"].id]]


def test_a_line_joins_a_pc_and_an_npc_in_this_fight(client, lineup):
    w = lineup
    pc, pc2, npc = w["pc"].id, w["pc2"].id, w["npc"].id
    assert _reach(client, w, pc, pc2).status_code == 400           # two PCs
    assert _reach(client, w, npc, pc).status_code == 400           # sides swapped
    assert _reach(client, w, w["hidden"].id, npc).status_code == 400
    assert _reach(client, w, "x", npc).status_code == 400
    assert _reach(client, w, pc, npc, headers=PLAYER).status_code == 403
    assert client.post(_url(w, "/reach-visible"), json={"visible": True}, headers=PLAYER).status_code == 403
    client.post(_url(w, "/end"))
    assert _reach(client, w, pc, npc).status_code == 409
    assert client.post(_url(w, "/reach-visible"), json={"visible": True}).status_code == 409


# ---------------------------------------------------------------------------
# Players use their own action dice from the combat page
# ---------------------------------------------------------------------------

OTHER = {"X-Test-User": "test_user_2:other"}


def test_a_player_opens_the_roller_for_their_own_pc(client, world):
    pc = world["pc"]  # owned by test_user_1
    page = client.get(_url(world, f"/roller/{pc.id}?initiative=1&x=10&y=20"), headers=PLAYER)
    assert page.status_code == 200
    assert "openRollMenu('initiative'" in page.text
    targets = re.search(r'id="combat-targets">(.*?)</script>', page.text, re.S).group(1)
    assert json.loads(targets) == []  # no NPC TNs for a player
    assert client.get(_url(world, f"/roller/{pc.id}"), headers=OTHER).status_code == 403
    assert client.get(_url(world, f"/roller/{pc.id}"), headers={"X-Test-User": ""}).status_code == 403
    anon = client.get(_url(world, "/state"), headers={"X-Test-User": ""}).json()["pcs"][0]
    assert "mine" not in anon
    assert client.get(_url(world, f"/roller/{pc.id}")).status_code == 200  # the GM may too


def test_players_get_their_own_pcs_dice_whole(client, world):
    s, g, pc = world["s"], world["g"], world["pc"]
    pc.action_dice = [{"value": 2, "spent": True, "spent_by": "Attack"}, {"value": 6, "spent": False}]
    s.commit()
    mine = client.get(_url(world, "/state"), headers=PLAYER).json()["pcs"][0]
    assert mine["mine"] is True
    assert mine["action_dice"] == [
        {"value": 2, "spent": True, "spent_by": "Attack", "athletics_only": False},
        {"value": 6, "spent": False, "spent_by": "", "athletics_only": False},
    ]
    other = client.get(_url(world, "/state"), headers=OTHER).json()["pcs"][0]
    assert "mine" not in other and other["action_dice"] == [{"value": 6}]
    # The GM's screen-share tab shows every PC as its player sees it.
    shared = client.get(_url(world, "/state?view=player")).json()["pcs"][0]
    assert shared == mine
    page = client.get(_url(world, ""), headers=PLAYER).text
    assert '"mine": true' in page


def test_kakita_options_ride_the_gm_and_own_pc_state(client, world):
    """A Kakita Duelist's phase-0 options (the kebab's interrupt and 5th Dan
    contest) reach the GM and whoever drives the PC - never anyone else."""
    s, pc, npc = world["s"], world["pc"], world["npc"]
    assert cv.kakita_options(pc) is None  # an Akodo
    pc.school, pc.school_ring_choice = "kakita_duelist", "Fire"
    pc.knacks = {"double_attack": 5, "iaijutsu": 5, "lunge": 5}
    pc.adventure_state = {"kakita_5th_dan_used": True}
    npc.school = "kakita_duelist"
    npc.knacks = {"double_attack": 2, "iaijutsu": 2, "lunge": 2}
    s.commit()
    assert cv.kakita_options(pc) == {"fifth_dan": True, "fifth_dan_used": True}
    gm = client.get(_url(world, "/state")).json()
    assert gm["pcs"][0]["kakita"] == {"fifth_dan": True, "fifth_dan_used": True}
    assert gm["npcs"][0]["kakita"] == {"fifth_dan": False, "fifth_dan_used": False}
    mine = client.get(_url(world, "/state"), headers=PLAYER).json()["pcs"][0]
    assert mine["kakita"] == {"fifth_dan": True, "fifth_dan_used": True}
    other = client.get(_url(world, "/state"), headers=OTHER).json()["pcs"][0]
    assert "kakita" not in other


def test_the_roller_opens_a_kakitas_phase_zero_option(client, world):
    s, pc = world["s"], world["pc"]
    # Not a Kakita: the option is ignored, nothing is opened.
    page = client.get(_url(world, f"/roller/{pc.id}?kakita=interrupt"), headers=PLAYER).text
    assert "window._trackingBridge.kakitaPhase0Interrupt();" not in page
    pc.school, pc.school_ring_choice = "kakita_duelist", "Fire"
    pc.knacks = {"double_attack": 5, "iaijutsu": 5, "lunge": 5}
    s.commit()
    page = client.get(_url(world, f"/roller/{pc.id}?kakita=interrupt&x=1&y=2"), headers=PLAYER).text
    assert "window._trackingBridge.kakitaPhase0Interrupt();" in page
    page = client.get(_url(world, f"/roller/{pc.id}?kakita=5th"), headers=PLAYER).text
    assert "window._diceRoller.openKakita5thDanModal();" in page
    page = client.get(_url(world, f"/roller/{pc.id}?kakita=bogus"), headers=PLAYER).text
    assert "window._trackingBridge.kakitaPhase0Interrupt();" not in page
    assert "window._diceRoller.openKakita5thDanModal();" not in page
    assert client.get(_url(world, f"/roller/{pc.id}?kakita=5th"), headers=OTHER).status_code == 403


def test_an_npcs_next_action_is_public_once_a_kakita_who_can_strike_it_knows_it(world):
    """Kakita 3rd Dan: "You know the next action of all potential targets
    within striking range" - and what a PC knows, the table sees (GM,
    2026-10-27). Kitsuki 4th Dan knows everyone's."""
    s, g, enc, pc, npc = world["s"], world["g"], world["enc"], world["pc"], world["npc"]
    _dice(npc, (7, 4, 9))
    npc.action_dice[1]["spent"] = True  # the 4 is spent: next is the 7
    s.commit()
    assert cv.public_state(s, g)["npcs"][0]["next_action"] is None  # an Akodo knows nothing
    pc.school, pc.school_ring_choice = "kakita_duelist", "Fire"
    pc.knacks = {"double_attack": 3, "iaijutsu": 3, "lunge": 3}
    s.commit()
    assert cv.public_state(s, g)["npcs"][0]["next_action"] is None  # 3rd Dan, but out of reach
    npcs.set_reach(s, enc, pc.id, npc.id, True, [pc.id], [npc.id])
    s.commit()
    assert cv.public_state(s, g)["npcs"][0]["next_action"] == {"phase": 7, "known_by": ["Yudai"]}
    enc.current_phase = 8  # the 7 is held: it is still the next action, shown as 7 (GM, 2026-10-27)
    s.commit()
    assert cv.public_state(s, g)["npcs"][0]["next_action"]["phase"] == 7
    npc.action_dice = [{"value": v, "spent": True} for v in (7, 4, 9)]
    s.commit()
    assert cv.public_state(s, g)["npcs"][0]["next_action"]["phase"] == 11  # none left
    pc.knacks = {"double_attack": 2, "iaijutsu": 2, "lunge": 2}
    s.commit()
    assert cv.public_state(s, g)["npcs"][0]["next_action"] is None  # 2nd Dan
    # Kitsuki 4th Dan: every NPC, no striking line needed.
    pc.school, pc.school_ring_choice = "kitsuki_magistrate", "Water"
    from app.game_data import SCHOOLS
    pc.knacks = {k: 4 for k in SCHOOLS["kitsuki_magistrate"].school_knacks}
    enc.reach = []
    s.commit()
    assert cv.public_state(s, g)["npcs"][0]["next_action"]["known_by"] == ["Yudai"]
    npcs.set_status(s, enc, npc, "dead")
    s.commit()
    assert cv.public_state(s, g)["npcs"][0]["next_action"] is None  # out of the fight
