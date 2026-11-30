"""What the combat page shows: the GM's tracker and the public view (design 4.5).

``public_state`` is built field by field from an allow-list and never from a
model's ``to_dict``: players see each NPC's name, wounds, whether it is down,
the actions it took this round (kind, target and the roll's TOTAL - D29) and
how many actions it took last round (D22), plus every visible PC's wounds and
remaining action dice (D32). Never an NPC's dice, void, phases, remaining
actions, stats, or how a total was reached. ``tests/test_combat_view.py``
pins the exact key sets.

Both payloads carry ``rev``, which moves whenever anything either view shows
could have changed (the encounter's own ``rev`` plus every combatant's
``tracking_rev``), so the page's poll redraws only when something happened.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Set

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Character, Encounter, EncounterAction, GamingGroup
from app.services import npc_generator as gen
from app.services import npcs
from app.services import fight_log
from app.services.combat_actions import tn_to_be_hit
from app.services.combat_targets import (current_duels, has_iaijutsu, knows_next_actions, knows_parry, next_phase,
                                         phase_abilities, weapon_for)
from app.services.dice import dying_threshold, is_impaired
from app.services.per_adventure import per_adventure_abilities, remaining
from app.services.void_spend import school_dan, void_limits, void_pools


def visible_pcs(db: Session, group: GamingGroup) -> List[Character]:
    """Every visible PC in the group is in the fight (D30)."""
    return (
        db.query(Character)
        .filter(Character.gaming_group_id == group.id, Character.is_hidden.is_(False),
                Character.is_npc.is_not(True))
        .order_by(Character.name)
        .all()
    )


def _actions(db: Session, encounter: Optional[Encounter]) -> List[EncounterAction]:
    if encounter is None:
        return []
    return (
        db.query(EncounterAction)
        .filter(EncounterAction.encounter_id == encounter.id)
        .order_by(EncounterAction.id)
        .all()
    )


def _rev(encounter: Optional[Encounter], people: List[Character]) -> str:
    parts = [f"{encounter.id}.{encounter.rev}" if encounter else "none"]
    # New art moves it too: the cards show headshots.
    parts += [f"{c.id}.{c.tracking_rev or 0}" + (f".{int(c.art_updated_at.timestamp())}" if c.art_updated_at else "")
              for c in people]
    return "-".join(parts)


# A headshot URL is presigned (art_storage.public_url), so a fresh one differs
# on every call: the page, which polls every few seconds, would fetch every
# image again on each redraw. One URL per stored key, renewed daily (they
# live 7 days).
_HEADSHOT_TTL = 24 * 3600
_headshots: Dict[str, Any] = {}


def headshot(character: Character, now: Optional[float] = None) -> Optional[str]:
    """The character's headshot URL, or None when it has no art."""
    from app.main import headshot_url  # app.main imports the routes

    key = character.headshot_s3_key
    if not key:
        return None
    now = time.time() if now is None else now
    cached = _headshots.get(key)
    if cached is None or now - cached[1] > _HEADSHOT_TTL:
        cached = (headshot_url(character), now)
        _headshots[key] = cached
    return cached[0]


def _dice(character: Character, *, spent: bool) -> List[Dict[str, Any]]:
    out = []
    for d in character.action_dice or []:
        if d.get("spent") and not spent:
            continue
        entry = {"value": d.get("value")}
        if spent:  # the GM's view: the sheet's die icon and its tooltip
            entry["spent"] = bool(d.get("spent"))
            entry["spent_by"] = d.get("spent_by") or ""
            entry["athletics_only"] = bool(d.get("athletics_only"))
        out.append(entry)
    return out


# ---------------------------------------------------------------------------
# Public
# ---------------------------------------------------------------------------

def _sides(db: Session, group: GamingGroup):
    """``(encounter, pcs, npc links, slots)``, each side in its standing
    order; ``slots`` is where each card stands in the line (npcs.line_slots)."""
    encounter = npcs.active_encounter(db, group.id)
    pcs = npcs.in_standing_order(encounter, "pcs", visible_pcs(db, group))
    links = npcs.in_standing_order(encounter, "npcs", list(encounter.npcs) if encounter else [],
                                   id_of=lambda link: link.character_id)
    slots = npcs.line_slots(encounter, [pc.id for pc in pcs], [link.character_id for link in links])
    return encounter, pcs, links, slots


def _tn_known(link: Any, own_actions: List[EncounterAction]) -> bool:
    """Players learn an NPC's TN once someone has attacked it: a PC picked
    it as a target (``tn_revealed``), it has wounds from this fight (a
    returning NPC is healed) or it has parried."""
    npc = link.character
    return bool(link.tn_revealed) \
        or (npc.current_light_wounds or 0) + (npc.current_serious_wounds or 0) > 0 \
        or any(a.kind == "parry" for a in own_actions)


def tn_known(db: Session, encounter: Encounter, link: Any) -> bool:
    """Whether players know this NPC's TN in ``encounter``."""
    own = (db.query(EncounterAction)
           .filter(EncounterAction.encounter_id == encounter.id,
                   EncounterAction.character_id == link.character_id,
                   EncounterAction.kind == "parry")
           .all())
    return _tn_known(link, own)


def kakita_options(character: Character) -> Optional[Dict[str, bool]]:
    """A Kakita Duelist's phase-0 options for the combat page's kebab: the
    special ability's iaijutsu interrupt (every Kakita) and the 5th Dan
    contest (once per round). ``None`` for every other school."""
    if character.school != "kakita_duelist":
        return None
    return {
        "fifth_dan": school_dan(character.to_dict()) >= 5,
        "fifth_dan_used": bool((character.adventure_state or {}).get("kakita_5th_dan_used")),
    }


def _public_pc(pc: Character, mine: bool, encounter: Optional[Encounter] = None,
               slot: int = 0) -> Dict[str, Any]:
    out = {
        "id": pc.id,
        "name": pc.name,
        "headshot": headshot(pc),
        "slot": slot,
        "light_wounds": pc.current_light_wounds or 0,
        "serious_wounds": pc.current_serious_wounds or 0,
        "action_dice": _dice(pc, spent=mine),
        "impaired": is_impaired(pc.to_dict()),
        # This phase's posture / blessing: declared choices, public.
        "phase_abilities": phase_abilities(encounter, pc),
    }
    if mine:
        out["mine"] = True
        # Only to whoever drives the PC: what their kebab can offer.
        out["kakita"] = kakita_options(pc)
    return out


def _next_action(link: Any, knowers: List[Character], reach: Set[tuple]) -> Optional[Dict[str, Any]]:
    """An NPC's next action, public once a PC in the fight knows it: a Kakita
    at 3rd Dan who can strike it ("You know the next action of all potential
    targets within striking range") or a Kitsuki at 4th Dan (every character).
    What a PC knows, the table knows (GM, 2026-10-27). A die held from an
    earlier phase shows its own phase; 11 means no action left this round."""
    if link.status != "fighting":
        return None
    names = [pc.name for pc in knowers if (pc.id, link.character_id) in reach or knows_parry(pc)]
    if not names:
        return None
    return {"phase": next_phase(link.character), "known_by": names}


def public_state(db: Session, group: GamingGroup, mine: Optional[Set[int]] = None) -> Dict[str, Any]:
    """The allow-listed view. ``mine``: PCs this viewer can edit - for those
    (their own character) the whole action dice, spent ones included, so
    they can use them from the combat page."""
    own_pcs = mine or set()
    encounter, pcs, links, slots = _sides(db, group)
    actions = _actions(db, encounter)
    current = encounter.current_round if encounter else 0
    knowers = [pc for pc in pcs if knows_next_actions(pc)]
    reach = {tuple(p) for p in (encounter.reach or [])} if encounter is not None else set()
    out_npcs = []
    for link in links:
        npc = link.character
        mine = [a for a in actions if a.character_id == npc.id]
        spent = [d.get("value") for d in npc.action_dice or [] if d.get("spent")]
        out_npcs.append({
            "id": npc.id,
            "name": npc.name,
            # Public on purpose (GM, 2026-11-29): the portrait players
            # already see on the NPC's Obsidian Portal page.
            "headshot": headshot(npc),
            "slot": slots["npcs"][npc.id],
            "light_wounds": npc.current_light_wounds or 0,
            "serious_wounds": npc.current_serious_wounds or 0,
            "down": link.status != "fighting",
            # Spent dice are public (their values too); unspent ones never
            # are. "?" dice: the actions players know of from earlier rounds.
            # The rolls themselves are not public: a die the GM unspends
            # takes its action back, which a roll shown on its own would not.
            "spent_dice": spent,
            "unknown_dice": max(0, fight_log.known_actions(link, current) - len(spent)),
            "tn_to_be_hit": tn_to_be_hit(npc) if _tn_known(link, mine) else None,
            "impaired": is_impaired(npc.to_dict()),  # shown as an orange SW count
            "next_action": _next_action(link, knowers, reach),
        })
    return {
        "rev": _rev(encounter, pcs + [link.character for link in links]),
        "group": {"id": group.id, "name": group.name},
        "encounter": ({"name": encounter.name, "round": current, "phase": encounter.current_phase or 0}
                      if encounter else None),
        "pcs": [_public_pc(pc, pc.id in own_pcs, encounter, slots["pcs"][pc.id]) for pc in pcs],
        "npcs": out_npcs,
        # Who can strike whom, only while the GM shows the lines.
        "reach": (npcs.current_reach(encounter, [pc.id for pc in pcs], [link.character_id for link in links])
                  if encounter is not None and encounter.show_reach else []),
        # Who is in an iaijutsu duel with whom: everyone watching knows.
        "duels": current_duels(encounter, [pc.id for pc in pcs]),
    }


# ---------------------------------------------------------------------------
# GM
# ---------------------------------------------------------------------------

def _combatant(character: Character) -> Dict[str, Any]:
    data = character.to_dict()
    limits = void_limits(data)
    pools = void_pools(character, limits)
    return {
        "id": character.id,
        "name": character.name,
        "headshot": headshot(character),
        "light_wounds": character.current_light_wounds or 0,
        "serious_wounds": character.current_serious_wounds or 0,
        "earth": character.ring_earth,
        "max_serious_wounds": dying_threshold(character),
        "impaired": is_impaired(data),
        "void": pools["regular"],
        "temp_void": pools["temp"],
        "worldliness_void": pools["worldliness"],
        "void_max": limits["void_max"],
        "tn_to_be_hit": tn_to_be_hit(character),
        "parry": character.parry or 1,
        "action_dice": _dice(character, spent=True),
        "kakita": kakita_options(character),
        "bonuses": [remaining(character, a) for a in per_adventure_abilities(character)],
        "sheet_url": f"/characters/{character.id}",
    }


def _gm_action(action: EncounterAction, names: Dict[int, str]) -> Dict[str, Any]:
    return {
        "id": action.id,
        "round": action.round,
        "npc_id": action.character_id,
        "npc": names.get(action.character_id),
        "kind": action.kind,
        "label": action.label,
        "target_id": action.target_character_id,
        "target": names.get(action.target_character_id) if action.target_character_id else None,
        "total": action.total,
        "detail": action.detail or {},
    }


def gm_state(db: Session, group: GamingGroup) -> Dict[str, Any]:
    encounter, pcs, links, slots = _sides(db, group)
    names = {c.id: c.name for c in pcs}
    names.update({link.character_id: link.character.name for link in links})
    out_npcs = []
    for link in links:
        npc = link.character
        g = npc.npc_generation or {}
        out_npcs.append({
            **_combatant(npc),
            "slot": slots["npcs"][npc.id],
            "status": link.status,
            "type": gen.npc_type_label(g.get("npc_type") or npcs._infer_type(npc)),
            "earned_xp": npc.earned_xp or 0,
            "total_xp": (npc.starting_xp or 0) + (npc.earned_xp or 0),
            "combat_share": g.get("combat_share"),
        })

    return {
        "rev": _rev(encounter, pcs + [link.character for link in links]),
        "gm": True,
        "group": {"id": group.id, "name": group.name},
        "encounter": (
            {"id": encounter.id, "name": encounter.name, "round": encounter.current_round,
             "phase": encounter.current_phase or 0}
            if encounter else None
        ),
        "pcs": [{**_combatant(pc), "slot": slots["pcs"][pc.id],
                 "weapon": list(weapon_for(encounter, pc.id) or []) or None,
                 "iaijutsu": has_iaijutsu(pc),
                 "phase_abilities": phase_abilities(encounter, pc)} for pc in pcs],
        "npcs": out_npcs,
        "actions": [_gm_action(a, names) for a in _actions(db, encounter)],
        "reach": npcs.current_reach(encounter, [pc.id for pc in pcs], [link.character_id for link in links]),
        "show_reach": bool(encounter.show_reach) if encounter is not None else True,
        "duels": current_duels(encounter, [pc.id for pc in pcs]),
    }


# ---------------------------------------------------------------------------
# Combat rolls view (D21)
# ---------------------------------------------------------------------------

def combat_rolls(db: Session, group: GamingGroup, encounter: Encounter) -> List[Dict[str, Any]]:
    """Every recorded roll made during ``encounter`` by the group's PCs or the
    fight's NPCs, oldest first, for the GM to eyeball how the dice went."""
    from app.models import EncounterNpc, RollHistory

    npc_ids = {
        cid for (cid,) in db.query(EncounterNpc.character_id)
        .filter(EncounterNpc.encounter_id == encounter.id)
    }
    pc_ids = {c.id for c in db.query(Character.id).filter(Character.gaming_group_id == group.id)}
    ids = npc_ids | pc_ids
    if not ids:
        return []
    # Compare through SQLite's datetime(): created_at is stored as
    # "YYYY-MM-DD HH:MM:SS" while a bound Python datetime carries
    # ".ffffff", and as strings the shorter one sorts first - so a roll in
    # the same second as the fight started would otherwise fall outside it.
    created = func.datetime(RollHistory.created_at)
    q = db.query(RollHistory).filter(
        RollHistory.character_id.in_(ids), created >= func.datetime(encounter.started_at),
    )
    if encounter.ended_at is not None:
        q = q.filter(created <= func.datetime(encounter.ended_at))
    names = {c.id: c.name for c in db.query(Character).filter(Character.id.in_(ids))}
    out = []
    for row in q.order_by(RollHistory.created_at, RollHistory.id):
        payload = row.payload or {}
        out.append({
            "id": row.id,
            "at": row.created_at,
            "character": names.get(row.character_id, "?"),
            "is_npc": row.character_id in npc_ids,
            "title": payload.get("title") or row.roll_key,
            "total": payload.get("total"),
            "kept": [sum(c.get("parts") or [0]) for c in payload.get("kept") or []],
            "dropped": [sum(c.get("parts") or [0]) for c in payload.get("dropped") or []],
            "show_total": payload.get("show_total", True),
        })
    return out
