"""Effective status computation for Honor, Rank, Recognition, and Stipend.

Advantages and disadvantages can modify these values in specific contexts.
This module computes the base values and all contextual modifiers.
"""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.game_data import CAMPAIGN_STIPEND_RANK, GROUP_EFFECTS
from app.services.professions import profession_money_bonus
from app.services.rolls import compute_dan


def _group_modifiers(modifiers: List[dict]) -> List[dict]:
    """Collapse a list of modifiers down to one entry per short_label,
    summing the values. Two Good Reputation awards (each +1 "for
    identification") become a single +2 "identification" pill instead
    of two side-by-side pills with identical labels. Group effects
    from multiple party members (e.g. several characters with Family
    Reckoning) likewise combine into one ``Family Reckoning`` pill -
    and if the contributions net to zero (e.g. one Righteous Sting and
    one Venomous Sting from different members), the pill is dropped
    entirely so the View Sheet doesn't render a useless ``+0.0``.

    A modifier may set ``pill_label`` to a string that overrides its
    ``short_label`` *for pill grouping only*. The expanded breakdown
    still uses the original ``short_label`` / ``context`` so the user
    can see the per-source detail. This is how Imperial Favor's
    ``imperial family`` and ``imperial post`` modifiers collapse into
    a single ``for Imperials`` pill while remaining distinct rows in
    the expanded view."""
    by_label: dict = {}
    for m in modifiers:
        label = m.get("pill_label") or m.get("short_label") or m.get("source", "")
        by_label[label] = by_label.get(label, 0.0) + m.get("value", 0.0)
    return [
        {"short_label": k, "value": v}
        for k, v in by_label.items()
        if v != 0
    ]


@dataclass
class EffectiveStatus:
    rank: float = 1.0
    recognition: float = 1.0
    honor: float = 1.0
    stipend: int = 0
    # Accumulated percentage from profession abilities, 0 when none apply.
    profession_money_bonus: int = 0
    rank_modifiers: List[dict] = field(default_factory=list)
    recognition_modifiers: List[dict] = field(default_factory=list)
    honor_modifiers: List[dict] = field(default_factory=list)
    stipend_modifiers: List[dict] = field(default_factory=list)

    def rank_pills(self) -> List[dict]:
        """Top-line pills for the Rank row on the View Sheet - one entry
        per distinct short_label, with values summed."""
        return _group_modifiers(self.rank_modifiers)

    def recognition_pills(self) -> List[dict]:
        return _group_modifiers(self.recognition_modifiers)


def compute_effective_status(
    character_data: dict,
    party_members: Optional[List[dict]] = None,
) -> EffectiveStatus:
    """Compute effective status for one character.

    ``party_members`` is an optional list of OTHER characters in the same
    gaming group. Each element is a dict with keys ``name``, ``advantages``,
    ``disadvantages``, ``campaign_advantages``, ``campaign_disadvantages``.
    Group-wide effects from those party members add Rank modifiers to this
    character's status (alongside the character's own modifiers).
    """
    rank = character_data.get("rank", 1.0)
    recognition = character_data.get("recognition", 1.0)
    honor = character_data.get("honor", 1.0)
    advantages = character_data.get("advantages", [])
    disadvantages = character_data.get("disadvantages", [])
    campaign_advantages = character_data.get("campaign_advantages", [])
    campaign_disadvantages = character_data.get("campaign_disadvantages") or []
    school = character_data.get("school", "")

    status = EffectiveStatus(rank=rank, recognition=recognition, honor=honor)

    # --- Stipend calculation (Wasp campaign rules) ---
    stipend_rank = CAMPAIGN_STIPEND_RANK
    status.stipend_modifiers.append({
        "source": "Wasp campaign base",
        "detail": f"considered {CAMPAIGN_STIPEND_RANK}th rank",
    })

    if "household_wealth" in campaign_advantages:
        stipend_rank = 10
        status.stipend_modifiers.append({
            "source": "Household Wealth",
            "detail": "base stipend rank 10",
        })

    knacks = character_data.get("knacks", {}) or {}
    dan = compute_dan(knacks) if knacks else 0
    # Shosuro Actor 4th Dan used to carry the same +5; the GM replaced it
    # (rules commit 66fed2f, 2026-12-01). Don't re-add it.
    if school == "merchant" and dan >= 4:
        stipend_rank += 5
        status.stipend_modifiers.append({
            "source": "Merchant (4th Dan)",
            "detail": "+5 stipend rank",
        })

    status.stipend = int(stipend_rank) ** 2

    # Profession money bonuses multiply the finished stipend, so this comes
    # after every modifier that moves the rank (part 3, R9). Applying it
    # earlier would multiply the wrong base.
    money_bonus = profession_money_bonus(character_data)
    if money_bonus:
        status.stipend = int(status.stipend * (100 + money_bonus) / 100)
        status.profession_money_bonus = money_bonus
        status.stipend_modifiers.append({
            "source": "Profession abilities",
            "detail": f"+{money_bonus}% (rounded down)",
        })

    # --- GM-awarded reputations (from rank_recognition_awards) ---
    awards = character_data.get("rank_recognition_awards") or []
    for award in awards:
        award_type = award.get("type", "rank_recognition")
        source_text = award.get("source") or "unknown"
        if award_type == "good_reputation":
            status.recognition_modifiers.append({
                "field": "recognition",
                "context": "for identification",
                "value": 1.0,
                "source": f"Good Reputation ({source_text})",
                "short_label": "identification",
            })
            status.rank_modifiers.append({
                "field": "rank",
                "context": "with those familiar with your reputation",
                "value": 2.0,
                "source": f"Good Reputation ({source_text})",
                "short_label": "reputation",
            })
        elif award_type == "bad_reputation":
            status.recognition_modifiers.append({
                "field": "recognition",
                "context": "for identification",
                "value": 1.0,
                "source": f"Bad Reputation ({source_text})",
                "short_label": "identification",
            })
            status.rank_modifiers.append({
                "field": "rank",
                "context": "with those aware of your reputation",
                "value": -1.5,
                "source": f"Bad Reputation ({source_text})",
                "short_label": "reputation",
            })

    # --- Advantages ---
    if "good_reputation" in advantages:
        status.recognition_modifiers.append({
            "field": "recognition",
            "context": "for identification",
            "value": 1.0,
            "source": "Good Reputation",
            "short_label": "identification",
        })
        status.rank_modifiers.append({
            "field": "rank",
            "context": "with those familiar with your reputation",
            "value": 2.0,
            "source": "Good Reputation",
            "short_label": "reputation",
        })

    # Highest Regard (Wasp campaign): +2.0 to Rank and Recognition when
    # dealing with other Wasp samurai. Single pill on each axis.
    if "highest_regard" in campaign_advantages:
        status.rank_modifiers.append({
            "field": "rank",
            "context": "with other Wasp samurai",
            "value": 2.0,
            "source": "Highest Regard",
            "short_label": "for Wasp",
        })
        status.recognition_modifiers.append({
            "field": "recognition",
            "context": "with other Wasp samurai",
            "value": 2.0,
            "source": "Highest Regard",
            "short_label": "for Wasp",
        })

    # Minor Clan Major Ally (one per clan; mutually exclusive in
    # practice but the code doesn't enforce that). Each variant adds
    # +3.0 to Rank and Recognition when dealing with members of the
    # named clan.
    _MINOR_CLAN_NAMES = {
        "minor_clan_major_ally_sparrow": "Sparrow",
        "minor_clan_major_ally_fox": "Fox",
        "minor_clan_major_ally_mantis": "Mantis",
    }
    for adv_id, clan in _MINOR_CLAN_NAMES.items():
        if adv_id in campaign_advantages:
            status.rank_modifiers.append({
                "field": "rank",
                "context": f"with members of the {clan} clan",
                "value": 3.0,
                "source": f"Minor Clan Major Ally: {clan}",
                "short_label": f"for {clan}",
            })
            status.recognition_modifiers.append({
                "field": "recognition",
                "context": f"with members of the {clan} clan",
                "value": 3.0,
                "source": f"Minor Clan Major Ally: {clan}",
                "short_label": f"for {clan}",
            })

    if "imperial_favor" in advantages:
        # The pill_label folds family + post into one combined pill on
        # the View Sheet's collapsed line ("+4.0 for Imperials") while
        # the expanded breakdown still spells out each context.
        status.rank_modifiers.append({
            "field": "rank",
            "context": "with Imperial family members",
            "value": 3.0,
            "source": "Imperial Favor",
            "short_label": "imperial family",
            "pill_label": "for Imperials",
        })
        status.recognition_modifiers.append({
            "field": "recognition",
            "context": "with Imperial family members",
            "value": 3.0,
            "source": "Imperial Favor",
            "short_label": "imperial family",
            "pill_label": "for Imperials",
        })
        status.rank_modifiers.append({
            "field": "rank",
            "context": "with Imperial post holders",
            "value": 1.0,
            "source": "Imperial Favor",
            "short_label": "imperial post",
            "pill_label": "for Imperials",
        })
        status.recognition_modifiers.append({
            "field": "recognition",
            "context": "with Imperial post holders",
            "value": 1.0,
            "source": "Imperial Favor",
            "short_label": "imperial post",
            "pill_label": "for Imperials",
        })

    # --- Campaign disadvantages ---
    # Peasantborn floors the character's effective Rank to 0 whenever a
    # government official compares them to a samurai-born person. The
    # modifier carries ``value = -rank`` so the rank widget's
    # single-pill absolute display ("character.rank + p.value")
    # computes to 0 - the widget special-cases an absolute of 0 to
    # render as "0 in court" rather than "0.0".
    if "peasantborn" in campaign_disadvantages:
        self_name = character_data.get("name") or "this character"
        status.rank_modifiers.append({
            "field": "rank",
            "context": "in court vs samurai-born",
            "value": -rank,
            "source": "Peasantborn",
            "short_label": "in court",
            "description": (
                f"{self_name} is never considered to be of peer "
                "standing with any samurai-born person."
            ),
        })

    # --- Disadvantages ---
    if "bad_reputation" in disadvantages:
        status.recognition_modifiers.append({
            "field": "recognition",
            "context": "for identification",
            "value": 1.0,
            "source": "Bad Reputation",
            "short_label": "identification",
        })
        status.rank_modifiers.append({
            "field": "rank",
            "context": "with those aware of your reputation",
            "value": -1.5,
            "source": "Bad Reputation",
            "short_label": "reputation",
        })

    # --- Party-wide Rank modifiers (self + other members in the group) ---
    # These effects apply to the ENTIRE party, including the character who
    # has the advantage/disadvantage. We check the character's own IDs first,
    # then loop over other party members.
    self_name = character_data.get("name", "you")
    all_self_ids = advantages + disadvantages + campaign_advantages + (
        character_data.get("campaign_disadvantages") or []
    )
    for effect_id in all_self_ids:
        effect = GROUP_EFFECTS.get(effect_id)
        if not effect or "rank_modifier" not in effect:
            continue
        # The taker's own rank modifier can differ from the value
        # everyone else in the party gets - e.g. Family Reckoning
        # gives the taker +/-2.0 and every other member +/-1.0. The
        # ``self_rank_modifier`` field overrides the default when
        # present.
        self_mod = effect.get("self_rank_modifier") or effect["rank_modifier"]
        delta, context_template = self_mod
        short_label = effect.get("short_label", effect["name"])
        status.rank_modifiers.append({
            "field": "rank",
            "context": context_template.format(name=self_name),
            "value": delta,
            "source": effect["name"],
            "short_label": short_label,
        })

    if party_members:
        for member in party_members:
            member_ids = (
                (member.get("advantages") or [])
                + (member.get("disadvantages") or [])
                + (member.get("campaign_advantages") or [])
                + (member.get("campaign_disadvantages") or [])
            )
            for effect_id in member_ids:
                effect = GROUP_EFFECTS.get(effect_id)
                if not effect or "rank_modifier" not in effect:
                    continue
                delta, context_template = effect["rank_modifier"]
                member_name = member.get("name", "a party member")
                short_label = effect.get("short_label", effect["name"])
                status.rank_modifiers.append({
                    "field": "rank",
                    "context": context_template.format(name=member_name),
                    "value": delta,
                    "source": f"{member_name}'s {effect['name']}",
                    "short_label": short_label,
                })

    return status


# ---------------------------------------------------------------------------
# Money ledger
# ---------------------------------------------------------------------------
#
# Players track koku across the campaign via a per-character ledger:
# the locked "Spring equinox stipend disbursal" entry (computed from the
# current stipend) plus any user-added income / expense rows. The
# locked entry isn't persisted - it's derived from
# ``effective.stipend`` at render time so it always reflects the
# character's current stipend value.

# Stable id assigned to the locked Spring equinox disbursal entry. The
# frontend uses this to short-circuit delete attempts and the route
# layer uses it to refuse a delete-by-id with a 400.
SPRING_DISBURSAL_ID = "spring-equinox-disbursal"

# Label rendered on the locked entry. Single source of truth so the
# clicktest and the template can pin on the same string.
SPRING_DISBURSAL_LABEL = "Spring equinox stipend disbursal"


# Half-up rounding to the nearest hundredth-koku (i.e. the zeni, the
# copper coin worth 1/100 koku). Used for every koku amount the player
# sees on the Money widget: the Spring equinox disbursal AND every
# ledger entry. Sub-zeni precision (the sen, 1/1000 koku) is
# deliberately not tracked - even poor samurai rarely bother counting
# their sen.
#
# ``round(x, 2)`` is unsuitable - it uses banker's rounding and is
# sensitive to binary-float representation (``round(1.005, 2) ==
# 1.0``), neither of which match the player-visible rule we want
# ("1.005 rounds up to 1.01"). The floor-after-shift trick gives clean
# half-up behaviour; the inner ``round(..., 6)`` first scrubs the
# representation noise that shifting by 100 exposes (``1.005 * 100 ==
# 100.49999999999999``), which would otherwise round the value *down*.
def round_to_hundredth(amount: float) -> float:
    """Round ``amount`` half-up to the nearest hundredth. 1.655 -> 1.66,
    1.654 -> 1.65, 20.25 -> 20.25, 0 -> 0.0."""
    return math.floor(round(float(amount) * 100, 6) + 0.5) / 100


def spring_disbursal_amount(stipend: int) -> float:
    """25% of the annual stipend, rounded to the nearest hundredth-koku.

    Example: an 81-koku stipend disburses ``81 / 4 = 20.25`` koku at
    the Spring equinox; a 16-koku stipend disburses 4.0. A quarter of
    a whole number of koku always lands exactly on a hundredth, so the
    rounding here never actually discards anything - it just keeps the
    return value in the same units as every other figure on the widget.
    """
    if stipend <= 0:
        return 0.0
    return round_to_hundredth(stipend / 4)


def compute_money_state(
    stipend: int,
    ledger: Optional[List[Dict[str, Any]]],
) -> Dict[str, Any]:
    """Derive the player-visible money snapshot from the stipend and
    the persisted ledger of user-added entries.

    Returns a dict with:
      * ``stipend``      - the annual stipend, echoed for convenience.
      * ``on_hand``      - running koku total: locked initial disbursal
                           plus all income entries, minus all expense
                           entries.
      * ``entries``      - the full ledger including the locked Spring
                           equinox disbursal at the front. Each entry
                           carries ``id``, ``kind``, ``label``,
                           ``amount``, and a ``locked`` flag so the
                           template can suppress the delete button on
                           the disbursal row.

    The locked entry is rebuilt fresh each call from the current
    stipend; we do not persist it to the database. That means a stipend
    change (e.g. the player gains Household Wealth) updates the
    disbursal amount retroactively, which matches the in-world reading
    that "this is what your next disbursal would be".
    """
    initial_amount = spring_disbursal_amount(stipend)
    locked_entry: Dict[str, Any] = {
        "id": SPRING_DISBURSAL_ID,
        "kind": "income",
        "label": SPRING_DISBURSAL_LABEL,
        "amount": initial_amount,
        "locked": True,
    }
    entries: List[Dict[str, Any]] = [locked_entry]
    # Accumulate in hundredth-koku (zeni) integer units so a long
    # ledger of 0.01 / 0.25 / etc. entries doesn't drift via float
    # addition. Convert back at the end.
    on_hand_zeni = int(round(initial_amount * 100))
    for raw in (ledger or []):
        if not isinstance(raw, dict):
            continue
        kind = raw.get("kind")
        if kind not in ("income", "expense"):
            continue
        try:
            amount = round_to_hundredth(raw.get("amount", 0))
        except (TypeError, ValueError):
            continue
        if amount <= 0:
            # Defensive: amounts are stored as positive numbers; the
            # sign comes from ``kind``. Zero is also malformed (a
            # zero entry is meaningless) and a negative is corrupt.
            continue
        label = raw.get("label")
        if not isinstance(label, str):
            label = ""
        entry_id = raw.get("id")
        if not isinstance(entry_id, str) or not entry_id:
            entry_id = uuid.uuid4().hex
        entries.append({
            "id": entry_id,
            "kind": kind,
            "label": label,
            "amount": amount,
            "locked": False,
        })
        delta_zeni = int(round(amount * 100))
        if kind == "income":
            on_hand_zeni += delta_zeni
        else:
            on_hand_zeni -= delta_zeni
    return {
        "stipend": stipend,
        "on_hand": on_hand_zeni / 100,
        "entries": entries,
    }


def public_money_state(state: Dict[str, Any]) -> Dict[str, Any]:
    """Return a stipend-only view of ``state`` for non-editor viewers.

    The stipend (and its calculation, which the template renders
    separately from this dict) is public information about a
    character; the cash-on-hand and the ledger of income / expense
    entries are private. Strip everything but the stipend before the
    state crosses into the rendered HTML, so a non-editor can't read
    the private fields from page source or DevTools.
    """
    return {"stipend": int(state.get("stipend", 0))}


def new_ledger_entry(kind: str, label: str, amount: float) -> Dict[str, Any]:
    """Build a fresh entry dict suitable for appending to
    ``Character.money_ledger``. Used by the add-entry route after
    validating the inbound payload. The amount is rounded half-up to
    the nearest hundredth-koku (zeni) so a 1.644 input persists as
    1.64."""
    return {
        "id": uuid.uuid4().hex,
        "kind": kind,
        "label": label,
        "amount": round_to_hundredth(amount),
    }
