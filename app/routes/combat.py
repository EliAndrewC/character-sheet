"""The combat page and the GM's encounter / NPC routes (combat-design/design.md).

``GET /groups/{group_id}/combat`` is public (D27): the GM, logged in, gets the
tracker; everyone else gets the public view. Everything that changes state is
admin-only and answers JSON, except a player's own attack target
(``/fight/{pc_id}``, ``combat_targets``), which needs only edit access to that PC.

Write routes follow the house rule for read-modify-write atomicity: this
router prefetches the body (``prefetch_body``), so a handler runs from its
first query to its commit without yielding.
"""

from __future__ import annotations

import asyncio

from typing import Any, Dict, List, Optional, Set

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db, prefetch_body
from app.models import Character, Encounter, GamingGroup, User
from app.services import combat_actions as actions
from app.services import combat_targets
from app.services import combat_view
from app.services import npc_generator as gen
from app.services import npcs
from app.services import op_characters
from app.services.auth import can_edit_character, get_all_editors, is_admin
from app.services.npc_backport import backport_all
from app.services.npc_art import headshot_from_op
from app.services.npc_names import fetch_names

router = APIRouter(dependencies=[Depends(prefetch_body)])


def _templates():
    from app.main import templates
    return templates


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _gm_id(request: Request) -> Optional[str]:
    viewer = npcs.viewer_id(request)
    return viewer if viewer and is_admin(viewer) else None


def _error(message: str, status: int = 400) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


async def _body(request: Request) -> Dict[str, Any]:
    try:
        data = await request.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _load(db: Session, group_id: int, request: Request):
    """``(gm_id, group, error_response)`` for an admin-only route."""
    gm = _gm_id(request)
    if gm is None:
        return None, None, _error("Admin access required", 403)
    group = db.query(GamingGroup).filter(GamingGroup.id == group_id).first()
    if group is None:
        return gm, None, _error("No such group", 404)
    return gm, group, None


def _npc(db: Session, group: GamingGroup, npc_id: int) -> Optional[Character]:
    return (
        db.query(Character)
        .filter(Character.id == npc_id, Character.is_npc.is_(True),
                Character.npc_group_id == group.id)
        .first()
    )


def _active(db: Session, group: GamingGroup) -> Optional[Encounter]:
    return npcs.active_encounter(db, group.id)


# ---------------------------------------------------------------------------
# Encounters
# ---------------------------------------------------------------------------

@router.get("/groups/{group_id}/combat/npc-types")
def npc_type_options(group_id: int, request: Request, db: Session = Depends(get_db)):
    """What the encounter builder offers, and its defaults."""
    _, _, err = _load(db, group_id, request)
    if err:
        return err
    low, high = gen.combat_share_bounds()
    return {
        "types": [{"id": t, "label": label} for t, label in gen.npc_type_options()],
        "combat_share": {"default": gen.default_combat_share(), "min": low, "max": high},
    }


@router.post("/groups/{group_id}/combat/start")
async def start(group_id: int, request: Request, db: Session = Depends(get_db)):
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    body = await _body(request)
    try:
        encounter = npcs.start_encounter(db, group.id, str(body.get("name") or ""),
                                         replace=bool(body.get("replace")))
        combat_targets.seed_weapons(db, encounter)
    except npcs.EncounterConflict as exc:
        return JSONResponse(
            {"error": "fight_in_progress", "message": f"{exc} is still going. End it first?"},
            status_code=409,
        )
    db.commit()
    return {"encounter_id": encounter.id}


@router.post("/groups/{group_id}/combat/end")
def end(group_id: int, request: Request, db: Session = Depends(get_db)):
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    if encounter is None:
        return _error("No fight in progress", 404)
    npcs.end_encounter(db, encounter)
    db.commit()
    return {"status": "ended"}


@router.get("/groups/{group_id}/combat/op-character")
async def op_character(group_id: int, request: Request, ref: str = "",
                       db: Session = Depends(get_db)):
    """A builder row from an Obsidian Portal character (D46-D47): the GM
    pastes a link or a name, reviews what came back, then generates. Writes
    nothing, so the wait on gm-assistant sits outside any read-modify-write."""
    _, _, err = _load(db, group_id, request)
    if err:
        return err
    ref = ref.strip()
    if not ref:
        return _error("Paste an Obsidian Portal link or a character's name")
    try:
        facts = await op_characters.fetch_op_character(ref)
    except op_characters.OpLookupError as exc:
        return JSONResponse({"error": str(exc), "candidates": exc.candidates}, status_code=400)
    return {"row": op_characters.builder_row(facts)}


@router.post("/groups/{group_id}/combat/generate")
async def generate(group_id: int, request: Request, db: Session = Depends(get_db)):
    gm, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    if encounter is None:
        return _error("Start a fight first", 409)
    body = await _body(request)
    rows = body.get("rows")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        return _error("Nothing to generate")
    try:
        plans = [npcs._plan_row(row) for row in rows]
    except ValueError as exc:
        return _error(str(exc))
    # Names are fetched BEFORE any row is written: the network wait must not
    # sit inside the handler's read-modify-write (see database.prefetch_body).
    picked = [n for p in plans for n in p["names"]]
    for plan in plans:
        missing = plan["count"] - len(plan["names"])
        if missing > 0:
            suggested = await fetch_names(missing, gen.is_peasant_type(plan["npc_type"]), avoid=picked)
            plan["names"] = plan["names"] + suggested
            picked += suggested
    try:
        created = npcs.generate(db, group, encounter, gm, plans)
    except ValueError as exc:
        return _error(str(exc))
    db.commit()
    # Only after the commit: gm-assistant can be slow or down, and the NPCs
    # are already saved whatever it answers. A row from an Obsidian Portal
    # record also brings that record's portrait (npc_art).
    built = iter(created)
    from_op = []
    for row, plan in zip(rows, plans):
        made = [next(built) for _ in range(plan["count"])]
        slug = row.get("op_slug")
        if isinstance(slug, str) and slug.strip():
            from_op += [(npc, slug.strip()) for npc in made]
    backport, headshots = await asyncio.gather(
        backport_all(created), asyncio.gather(*(headshot_from_op(npc, slug) for npc, slug in from_op)))
    if from_op:
        db.commit()
    return {"created": [{"id": c.id, "name": c.name} for c in created],
            "backport": backport + [h for h in headshots if h["status"] != "saved"]}


# ---------------------------------------------------------------------------
# NPCs in the fight
# ---------------------------------------------------------------------------

@router.post("/groups/{group_id}/combat/order")
async def standing_order(group_id: int, request: Request, db: Session = Depends(get_db)):
    """The GM dragged one side into a new order: ``{"side": "pcs" | "npcs",
    "ids": [...]}``, exactly that side's members. Both views follow it."""
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    if encounter is None:
        return _error("No fight in progress", 409)
    body = await _body(request)
    pcs = [pc.id for pc in combat_view.visible_pcs(db, group)]
    npc_ids = [link.character_id for link in encounter.npcs]
    try:
        if "slots" in body:  # the line: where every card stands (npcs.set_line)
            npcs.set_line(db, encounter, body["slots"], pcs, npc_ids)
        else:
            side = body.get("side")
            npcs.set_standing_order(db, encounter, side, body.get("ids"), pcs if side == "pcs" else npc_ids)
    except ValueError as exc:
        return _error(str(exc))
    db.commit()
    return {"status": "ok"}


@router.post("/groups/{group_id}/combat/reach")
async def reach(group_id: int, request: Request, db: Session = Depends(get_db)):
    """``{"pc_id", "npc_id", "on"}``: they can (or no longer) strike each other."""
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    if encounter is None:
        return _error("No fight in progress", 409)
    body = await _body(request)
    try:
        npcs.set_reach(db, encounter, body.get("pc_id"), body.get("npc_id"), bool(body.get("on", True)),
                       [pc.id for pc in combat_view.visible_pcs(db, group)],
                       [link.character_id for link in encounter.npcs])
    except ValueError as exc:
        return _error(str(exc))
    db.commit()
    return {"status": "ok"}


@router.post("/groups/{group_id}/combat/reach-visible")
async def reach_visible(group_id: int, request: Request, db: Session = Depends(get_db)):
    """``{"visible"}``: draw the striking lines (for everyone) or hide them."""
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    if encounter is None:
        return _error("No fight in progress", 409)
    body = await _body(request)
    encounter.show_reach = bool(body.get("visible"))
    npcs.touch(encounter)
    db.commit()
    return {"status": "ok"}


@router.post("/groups/{group_id}/combat/weapon")
async def weapon(group_id: int, request: Request, db: Session = Depends(get_db)):
    """``{"pc_id", "rolled", "kept"}``: the weapon dice that PC's attacks
    roll damage with in this fight; ``rolled: null`` clears it."""
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    if encounter is None:
        return _error("No fight in progress", 409)
    body = await _body(request)
    try:
        combat_targets.set_weapon(db, encounter, body.get("pc_id"), body.get("rolled"), body.get("kept"),
                                  [pc.id for pc in combat_view.visible_pcs(db, group)])
    except ValueError as exc:
        return _error(str(exc))
    db.commit()
    return {"status": "ok"}


@router.post("/groups/{group_id}/combat/duel")
async def duel(group_id: int, request: Request, db: Session = Depends(get_db)):
    """``{"pc_id", "npc_id"}``: that PC is in an iaijutsu duel with that NPC;
    ``npc_id: null`` ends it."""
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    if encounter is None:
        return _error("No fight in progress", 409)
    body = await _body(request)
    try:
        combat_targets.set_duel(db, encounter, body.get("pc_id"), body.get("npc_id"),
                                [pc.id for pc in combat_view.visible_pcs(db, group)])
    except ValueError as exc:
        return _error(str(exc))
    db.commit()
    return {"status": "ok"}


@router.post("/groups/{group_id}/combat/phase")
async def phase(group_id: int, request: Request, db: Session = Depends(get_db)):
    """``{"delta": 1}`` / ``{"delta": -1}``: the GM moves the fight's phase
    (0-10). Only the GM."""
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    if encounter is None:
        return _error("No fight in progress", 409)
    body = await _body(request)
    try:
        now = combat_targets.set_phase(db, encounter, body.get("delta"))
    except ValueError as exc:
        return _error(str(exc))
    db.commit()
    return {"phase": now}


@router.post("/groups/{group_id}/combat/fight/{pc_id}/blessing")
async def blessing(group_id: int, pc_id: int, request: Request, db: Session = Depends(get_db)):
    """``{"kind": "wound_check"}`` (or null): a Priest's "Bless a combat
    phase" pick for the fight's current phase. The GM or the PC's editor."""
    _, pc, err = _fight_pc(db, group_id, pc_id, request)
    if err:
        return err
    encounter = combat_targets.pc_encounter(db, pc)
    if encounter is None:
        return _error("No fight in progress", 409)
    body = await _body(request)
    try:
        done = combat_targets.set_blessing(db, encounter, pc, body.get("kind"))
    except ValueError as exc:
        return _error(str(exc))
    db.commit()
    # The sheet adopts the snapshot: a Kitsune's free raise was spent.
    from app.services.tracking import tracking_snapshot

    return {"status": "ok", **done, "tracking": tracking_snapshot(pc)}


@router.post("/groups/{group_id}/combat/npcs/{npc_id}/status")
async def set_status(group_id: int, npc_id: int, request: Request, db: Session = Depends(get_db)):
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter, npc = _active(db, group), _npc(db, group, npc_id)
    if encounter is None or npc is None:
        return _error("Not found", 404)
    body = await _body(request)
    try:
        npcs.set_status(db, encounter, npc, str(body.get("status") or ""))
    except ValueError as exc:
        return _error(str(exc))
    except LookupError as exc:
        return _error(str(exc), 404)
    db.commit()
    return {"status": body["status"]}


@router.post("/groups/{group_id}/combat/npcs/{npc_id}/remove")
def remove(group_id: int, npc_id: int, request: Request, db: Session = Depends(get_db)):
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter, npc = _active(db, group), _npc(db, group, npc_id)
    if encounter is None or npc is None:
        return _error("Not found", 404)
    try:
        npcs.remove_from_encounter(db, encounter, npc)
    except LookupError as exc:
        return _error(str(exc), 404)
    db.commit()
    return {"status": "removed"}


@router.post("/groups/{group_id}/combat/npcs/{npc_id}/rebuild")
async def rebuild(group_id: int, npc_id: int, request: Request, db: Session = Depends(get_db)):
    """The GM's per-NPC overrides after generation: earned XP and / or combat share."""
    gm, group, err = _load(db, group_id, request)
    if err:
        return err
    npc = _npc(db, group, npc_id)
    if npc is None:
        return _error("Not found", 404)
    body = await _body(request)
    try:
        earned = body.get("earned_xp")
        earned = None if earned in (None, "") else npcs._int(earned, "earned XP")
        if earned is not None and not 0 <= earned <= 2000:
            raise ValueError("earned XP must be between 0 and 2000")
        share = body.get("combat_share")
        share = None if share in (None, "") else npcs._share(share)
    except ValueError as exc:
        return _error(str(exc))
    npcs.rebuild_npc(db, npc, earned_xp=earned, combat_share=share, author_discord_id=gm)
    encounter = _active(db, group)
    if encounter is not None:
        npcs.touch(encounter)
    db.commit()
    return {"earned_xp": npc.earned_xp, "combat_share": npc.npc_generation["combat_share"],
            "backport": await backport_all([npc])}


@router.post("/groups/{group_id}/combat/npcs/{npc_id}/headshot")
async def headshot(group_id: int, npc_id: int, request: Request, db: Session = Depends(get_db)):
    """Give an NPC the portrait of its Obsidian Portal record, looked up by
    ``ref`` (a link, slug or name; the NPC's own name when absent). For NPCs
    built before generate brought portraits, and for a new portrait."""
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    npc = _npc(db, group, npc_id)
    if npc is None:
        return _error("Not found", 404)
    body = await _body(request)
    ref = str(body.get("ref") or "").strip() or npc.name
    outcome = await headshot_from_op(npc, ref)
    if outcome["status"] != "saved":
        return JSONResponse({"error": outcome["message"], "headshot": outcome}, status_code=400)
    db.commit()
    return {"headshot": outcome}


@router.post("/groups/{group_id}/combat/npcs/{npc_id}/rename")
async def rename(group_id: int, npc_id: int, request: Request, db: Session = Depends(get_db)):
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    npc = _npc(db, group, npc_id)
    if npc is None:
        return _error("Not found", 404)
    body = await _body(request)
    name = str(body.get("name") or "").strip()[:80]
    if not name:
        return _error("A name is required")
    renamed = name != npc.name
    npc.name = name
    encounter = _active(db, group)
    if encounter is not None:
        npcs.touch(encounter)
    db.commit()
    # A new name can be a different Obsidian Portal page.
    return {"name": name, "backport": await backport_all([npc] if renamed else [])}


# ---------------------------------------------------------------------------
# Roster
# ---------------------------------------------------------------------------

@router.get("/groups/{group_id}/combat/roster")
def roster(group_id: int, request: Request, db: Session = Depends(get_db)):
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    in_fight = {link.character_id for link in encounter.npcs} if encounter else set()
    return {"npcs": [
        {
            "id": c.id, "name": c.name,
            "type": gen.npc_type_label((c.npc_generation or {}).get("npc_type") or npcs._infer_type(c)),
            "earned_xp": c.earned_xp or 0,
            "status": npcs.last_status(db, c),
            "in_fight": c.id in in_fight,
        }
        for c in npcs.roster(db, group.id)
    ]}


@router.post("/groups/{group_id}/combat/roster/{npc_id}/bring-back")
async def bring_back(group_id: int, npc_id: int, request: Request, db: Session = Depends(get_db)):
    gm, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter, npc = _active(db, group), _npc(db, group, npc_id)
    if npc is None:
        return _error("Not found", 404)
    if encounter is None:
        return _error("Start a fight first", 409)
    body = await _body(request)
    try:
        gained = npcs._int(body.get("gained_xp") or 0, "gained XP")
        npcs.bring_back(db, encounter, npc, gained_xp=gained, author_discord_id=gm)
    except ValueError as exc:
        return _error(str(exc))
    db.commit()
    # Brought back with no XP, the stats did not change.
    return {"id": npc.id, "earned_xp": npc.earned_xp,
            "backport": await backport_all([npc] if gained > 0 else [])}


@router.post("/groups/{group_id}/combat/roster/{npc_id}/delete")
def delete(group_id: int, npc_id: int, request: Request, db: Session = Depends(get_db)):
    _, group, err = _load(db, group_id, request)
    if err:
        return err
    npc = _npc(db, group, npc_id)
    if npc is None:
        return _error("Not found", 404)
    npcs.delete_npc(db, npc)
    db.commit()
    return {"status": "deleted"}


# ---------------------------------------------------------------------------
# NPC rounds and corrections (design 4.4); NPC rolls use the sheet's roller
# ---------------------------------------------------------------------------

def _opt_int(body: Dict[str, Any], key: str, default: Optional[int] = None) -> Optional[int]:
    value = body.get(key)
    if value in (None, ""):
        return default
    return npcs._int(value, key.replace("_", " "))


async def _action_context(group_id: int, npc_id: int, request: Request, db: Session):
    """``(gm, group, encounter, npc, body, error)`` for an NPC action."""
    gm, group, err = _load(db, group_id, request)
    if err:
        return None, None, None, None, None, err
    encounter, npc = _active(db, group), _npc(db, group, npc_id)
    if encounter is None:
        return None, None, None, None, None, _error("No fight in progress", 409)
    if npc is None or npcs.link_for(encounter, npc.id) is None:
        return None, None, None, None, None, _error("That NPC is not in this fight", 404)
    return gm, group, encounter, npc, await _body(request), None


# Error paths return without committing; the request's session is closed
# afterwards, which discards anything flushed. (No explicit rollback: it adds
# nothing here, and in the test harness it would roll back the shared outer
# transaction.)
def _done(db: Session, result: Dict[str, Any]) -> Dict[str, Any]:
    db.commit()
    return result


@router.post("/groups/{group_id}/combat/new-round")
def new_round(group_id: int, request: Request, db: Session = Depends(get_db)):
    gm, group, err = _load(db, group_id, request)
    if err:
        return err
    encounter = _active(db, group)
    if encounter is None:
        return _error("No fight in progress", 409)
    rolled = actions.new_round(db, encounter, gm)
    return _done(db, {"round": encounter.current_round,
                      "action_dice": {str(k): v for k, v in rolled.items()}})


@router.post("/groups/{group_id}/combat/npcs/{npc_id}/initiative")
async def initiative(group_id: int, npc_id: int, request: Request, db: Session = Depends(get_db)):
    gm, _, encounter, npc, _, err = await _action_context(group_id, npc_id, request, db)
    if err:
        return err
    return _done(db, {"action_dice": actions.roll_initiative(db, encounter, npc, gm)})


@router.post("/groups/{group_id}/combat/npcs/{npc_id}/tracking")
async def set_tracking(group_id: int, npc_id: int, request: Request, db: Session = Depends(get_db)):
    _, _, encounter, npc, body, err = await _action_context(group_id, npc_id, request, db)
    if err:
        return err
    try:
        result = actions.set_tracking(
            db, encounter, npc, light=_opt_int(body, "light"),
            serious=_opt_int(body, "serious"), void=_opt_int(body, "void"),
        )
    except ValueError as exc:
        return _error(str(exc))
    return _done(db, result)


# ---------------------------------------------------------------------------
# Pages (design 4.5)
# ---------------------------------------------------------------------------

def _group_or_404(db: Session, group_id: int) -> Optional[GamingGroup]:
    return db.query(GamingGroup).filter(GamingGroup.id == group_id).first()


@router.get("/groups/{group_id}/combat", response_class=HTMLResponse)
def combat_page(group_id: int, request: Request, view: Optional[str] = None,
                db: Session = Depends(get_db)):
    """Public (D27). The GM, logged in, gets the tracker; everyone else -
    logged in or not - gets the same public view.

    ``?view=player`` gives the GM the public view in THIS tab only (the URL
    is the toggle, so the GM's other tabs keep the tracker): a tab to share
    on screen. It is rendered from the public state, so nothing GM-only
    reaches it, and it polls ``/state?view=player``."""
    group = _group_or_404(db, group_id)
    if group is None:
        return HTMLResponse("Group not found", status_code=404)
    is_gm = _gm_id(request) is not None
    player_view = view == "player"
    gm = is_gm and not player_view
    state = combat_view.gm_state(db, group) if gm else combat_view.public_state(
        db, group, mine=_player_pcs(db, request, group, combat_view.visible_pcs(db, group)))
    low, high = gen.combat_share_bounds()
    context = {
        "group": group, "gm": gm, "state": state,
        "gm_in_player_view": is_gm and player_view,
        "npc_types": [{"id": t, "label": label} for t, label in gen.npc_type_options()] if gm else [],
        "share": {"default": round(100 * gen.default_combat_share()), "min": round(100 * low), "max": round(100 * high)},
    }
    return _templates().TemplateResponse(request=request, name="group_combat.html", context=context)


def _can_edit(db: Session, viewer: Optional[str], character: Character) -> bool:
    if not viewer:
        return False
    owner = db.query(User).filter(User.discord_id == character.owner_discord_id).first()
    editors = get_all_editors(character.editor_discord_ids or [], (owner.granted_account_ids or []) if owner else [])
    return can_edit_character(viewer, character.owner_discord_id, editors)


def _player_pcs(db: Session, request: Request, group: GamingGroup, pcs: List[Character]) -> Set[int]:
    """The PCs a viewer may drive from the player view: their own, or any
    they can edit. The GM's own player-view tab (the only way the GM gets
    here) gets every PC, so a screen-shared tab shows each player where
    they can click (GM, 2026-11-01); the GM may drive any PC anyway."""
    if _gm_id(request) is not None:
        return {pc.id for pc in pcs}
    viewer = npcs.viewer_id(request)
    return {pc.id for pc in pcs if _can_edit(db, viewer, pc)}


@router.get("/groups/{group_id}/combat/roller/{who_id}", response_class=HTMLResponse)
def roller(group_id: int, who_id: int, request: Request, die: Optional[int] = None,
           wounds: bool = False, initiative: bool = False, kakita: Optional[str] = None,
           x: int = 0, y: int = 0, db: Session = Depends(get_db)):
    """The roll overlay: one character's sheet's own die menu, light-wounds
    modal or initiative menu and its roll modals, laid over the combat page
    in an iframe (the combat page has no roller of its own). ``die`` opens
    that action die's menu at ``(x, y)``; ``wounds`` the light-wounds modal,
    whose wound check is the sheet's; ``initiative`` the sheet's initiative
    menu at ``(x, y)``; ``kakita`` a Kakita Duelist's phase-0 option from the
    card's kebab: ``interrupt`` (the sheet's Phase 0 Interrupt: spend the 2
    highest dice, open the iaijutsu attack) or ``5th`` (its 5th Dan contest).

    For an NPC in the fight: the GM. For a visible PC of the group: the GM,
    or anyone who can edit that PC (a player driving their own action dice).
    Rolls go through the ordinary roll routes; ``fight_log`` turns an NPC's
    into fight actions."""
    from app.routes.pages import sheet_context

    group = _group_or_404(db, group_id)
    if group is None:
        return HTMLResponse("Group not found", status_code=404)
    who = db.get(Character, who_id)
    encounter = _active(db, group)
    gm = _gm_id(request) is not None
    pcs = combat_view.visible_pcs(db, group)
    if who is not None and who.is_npc:
        if encounter is None or who.npc_group_id != group.id or npcs.link_for(encounter, who.id) is None:
            return HTMLResponse("Not in the fight", status_code=404)
        allowed = gm
    elif who is not None and who.id in {pc.id for pc in pcs}:
        allowed = gm or _can_edit(db, npcs.viewer_id(request), who)
    else:
        return HTMLResponse("Not in the fight", status_code=404)
    if not allowed:
        return HTMLResponse("Not yours to roll for", status_code=403)
    context = sheet_context(request, who, db)
    context.update(
        bare_page=True, group=group, roller_die=die, roller_wounds=wounds,
        roller_initiative=initiative, roller_x=max(0, x), roller_y=max(0, y),
        roller_kakita=kakita if kakita in ("interrupt", "5th") and who.school == "kakita_duelist" else None,
        # An NPC's attack modal offers the fight's PCs as targets. A PC's
        # offers none: an NPC's TN is the GM's to reveal.
        combat_targets=[
            {"id": pc.id, "name": pc.name, "parry": pc.parry or 0, "tn": actions.tn_to_be_hit(pc)}
            for pc in pcs
        ] if who.is_npc else [],
    )
    return _templates().TemplateResponse(request=request, name="combat_npc_roller.html", context=context)


def _fight_pc(db: Session, group_id: int, pc_id: int, request: Request):
    """``(group, pc, error)`` for a PC's own fight routes: a visible PC of
    the group, and the GM or anyone who can edit it."""
    group = _group_or_404(db, group_id)
    pc = db.get(Character, pc_id)
    if group is None or pc is None or pc.id not in {c.id for c in combat_view.visible_pcs(db, group)}:
        return None, None, _error("Not in the fight", 404)
    if _gm_id(request) is None and not _can_edit(db, npcs.viewer_id(request), pc):
        return None, None, _error("Not yours to attack with", 403)
    return group, pc, None


@router.get("/groups/{group_id}/combat/fight/{pc_id}")
def fight(group_id: int, pc_id: int, request: Request, db: Session = Depends(get_db)):
    """The attack modal's "who are you attacking?" step: the fight's NPCs
    (TNs only where players know them) and the PC's weapon, or
    ``{"fight": null}`` when there is no fight."""
    _, pc, err = _fight_pc(db, group_id, pc_id, request)
    if err:
        return err
    return {"fight": combat_targets.for_pc(db, pc)}


@router.post("/groups/{group_id}/combat/fight/{pc_id}/reveal")
async def reveal(group_id: int, pc_id: int, request: Request, db: Session = Depends(get_db)):
    """``{"npc_id"}``: the PC attacks this NPC, so its TN is known from now
    on (an operation: never a conflict). Answers the TN."""
    _, pc, err = _fight_pc(db, group_id, pc_id, request)
    if err:
        return err
    encounter = combat_targets.pc_encounter(db, pc)
    if encounter is None:
        return _error("No fight in progress", 409)
    body = await _body(request)
    try:
        target = combat_targets.reveal(db, encounter, body.get("npc_id"))
    except LookupError as exc:
        return _error(str(exc), 404)
    db.commit()
    return {"target": target}


@router.get("/groups/{group_id}/combat/state")
def combat_state(group_id: int, request: Request, view: Optional[str] = None,
                 db: Session = Depends(get_db)):
    """What the page polls. The GM's full state, or the public allow-list
    (always, for a ``?view=player`` tab)."""
    group = _group_or_404(db, group_id)
    if group is None:
        return _error("No such group", 404)
    if _gm_id(request) is not None and view != "player":
        return combat_view.gm_state(db, group)
    return combat_view.public_state(
        db, group, mine=_player_pcs(db, request, group, combat_view.visible_pcs(db, group)))


@router.get("/groups/{group_id}/combat/rolls", response_class=HTMLResponse)
def combat_rolls(group_id: int, request: Request, encounter: Optional[int] = None,
                 db: Session = Depends(get_db)):
    """The GM's combat rolls view (D21): every roll made during one fight,
    PCs' and NPCs', in order."""
    if _gm_id(request) is None:
        return HTMLResponse("Admin access required", status_code=403)
    group = _group_or_404(db, group_id)
    if group is None:
        return HTMLResponse("Group not found", status_code=404)
    fights = (
        db.query(Encounter).filter(Encounter.gaming_group_id == group.id)
        .order_by(Encounter.id.desc()).all()
    )
    chosen = next((f for f in fights if f.id == encounter), fights[0] if fights else None)
    rows = combat_view.combat_rolls(db, group, chosen) if chosen else []
    return _templates().TemplateResponse(
        request=request, name="group_combat_rolls.html",
        context={"group": group, "fights": fights, "chosen": chosen, "rows": rows},
    )
