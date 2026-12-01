"""
L7R (Legend of the Five Rings Homebrew) Character Builder - Game Data Module

All game rules, schools, skills, advantages, disadvantages, knacks, spells,
and cost calculations are defined here as pure Python dataclasses and constants.
No database or framework imports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


# ---------------------------------------------------------------------------
# RINGS
# ---------------------------------------------------------------------------

class Ring(str, Enum):
    AIR = "Air"
    FIRE = "Fire"
    EARTH = "Earth"
    WATER = "Water"
    VOID = "Void"


RING_NAMES: List[str] = [r.value for r in Ring]

RING_DEFAULT = 2
RING_SCHOOL_DEFAULT = 3
RING_MAX_NORMAL = 5
RING_MAX_SCHOOL = 6


def ring_raise_cost(new_value: int) -> int:
    """Cost in XP to raise a ring to *new_value*."""
    return 5 * new_value


# ---------------------------------------------------------------------------
# SKILL COSTS
# ---------------------------------------------------------------------------

BASIC_SKILL_COSTS: Dict[int, int] = {
    # new_rank -> xp cost
    1: 2,
    2: 2,
    3: 3,
    4: 3,
    5: 3,
}

ADVANCED_SKILL_COSTS: Dict[int, int] = {
    1: 4,
    2: 4,
    3: 6,
    4: 8,
    5: 10,
}

KNACK_COSTS = ADVANCED_SKILL_COSTS  # knacks use advanced cost table

SKILL_MAX = 5
KNACK_MAX = 5

# ---------------------------------------------------------------------------
# NPC XP PROFILE BANDS
# ---------------------------------------------------------------------------
# Low / medium / high cutoffs for the three-number XP profile a GM sees when
# building a character: the share of total spent XP that goes to combat, to
# rings, and to school knacks (the latter two are freestanding shares, not parts
# of a 100% split). A share <= the low cutoff reads as "low", > the high cutoff
# as "high", in between as "medium".
#
# Cutoffs are the 33rd / 67th percentiles of a 19-character reference population
# (the live party plus the past-campaign PCs), computed in
# analysis/xp_profile_ranges.py and documented in analysis/CombatVsNonCombatXP.md
# (rounded to whole percents here).
#
# rings% drifts UP with total XP and knacks% drifts DOWN (knacks are front-
# loaded, rings are bought throughout a campaign), so those two are banded
# separately for "developing" vs "veteran" characters, split at
# XP_PROFILE_TIER_BREAK total spent XP. combat% is XP-stable, so it keeps one
# band. A metric whose value is a (low, high) tuple is not tiered; a dict is
# keyed by tier.
XP_PROFILE_TIER_BREAK = 300  # total spent XP: <= is "developing", > is "veteran"
XP_PROFILE_BANDS: "Dict[str, object]" = {
    "combat": (69.0, 75.0),
    "rings": {"developing": (26.0, 30.0), "veteran": (37.0, 39.0)},
    "knacks": {"developing": (22.0, 26.0), "veteran": (18.0, 19.0)},
}

# The combat share of every real character measured in
# analysis/CombatVsNonCombatXP.md (each character's final state, n=19),
# as fractions. The GM's NPC generator (services/npc_generator.py) draws an
# NPC's combat share as target + (one of these - their median), clamped to
# [min, max] of this list (combat-design/design.md D6/D14). Regenerate with
# ``PYTHONPATH=. python3 analysis/xp_profile_ranges.py --npc-combat-shares``;
# tests/test_npc_generator.py fails if this drifts from the analysis.
NPC_COMBAT_SHARE_SAMPLES: List[float] = [
    0.532, 0.587, 0.596, 0.654, 0.67, 0.67, 0.693, 0.699, 0.715, 0.741,
    0.742, 0.745, 0.747, 0.775, 0.785, 0.796, 0.819, 0.824, 0.91,
]


def skill_raise_cost(new_rank: int, is_advanced: bool) -> int:
    """Return XP cost to raise a skill (or knack) to *new_rank*."""
    table = ADVANCED_SKILL_COSTS if is_advanced else BASIC_SKILL_COSTS
    return table[new_rank]


def total_skill_cost(target_rank: int, is_advanced: bool) -> int:
    """Total XP from rank 0 to *target_rank*."""
    table = ADVANCED_SKILL_COSTS if is_advanced else BASIC_SKILL_COSTS
    return sum(table[r] for r in range(1, target_rank + 1))


# ---------------------------------------------------------------------------
# HONOR / RANK / RECOGNITION
# ---------------------------------------------------------------------------

HONOR_START = 1.0
HONOR_MAX = 5.0
HONOR_COST_PER_HALF = 1  # 1 XP per 0.5 Honor

RANK_START = 7.5  # Wasp campaign starting Rank (free, locked)
RANK_COST_PER_HALF = 1  # same as Honor

RECOGNITION_START = 7.5  # Wasp campaign starting Recognition (free)
CAMPAIGN_STIPEND_RANK = 4  # Wasp campaign: characters considered 4th rank for stipend

# Wasp clan lineages. Each Wasp character belongs to one of these three
# canonical lineages, or a free-form "Other" the player types in. The
# editor's dropdown and the View Sheet's display both render the
# description as a tooltip so the player can read it without re-opening
# the rules. Keep this dict the single source of truth: edit and sheet
# templates pull from here so the text never drifts between pages.
WASP_LINEAGES: "Dict[str, str]" = {
    "Tsuruchi": (
        "This is the lineage made up primarily of members of the original "
        "Shin lineage, plus other members of the Scorpion clan who joined "
        "the Wasp."
    ),
    "Kyoma": (
        "This is the lineage joined by substantially all of the samurai "
        "from other clans (and more than a few ronin) who joined the Wasp "
        "clan after its founding. The Kyoma lineage has significantly less "
        "internal cohesion than either of the other Wasp lineages; unlike "
        "the Tsuruchi lineage there is no common ancestry traced through "
        "the common Shin lineage, and unlike the Ami lineage there is no "
        "commonality of having come from peasant stock before being "
        "elevated into the samurai caste."
    ),
    "Ami": (
        "Tsuruchi Ami is the wife of Tsuruchi Takuan, and the head of the "
        "Ami lineage. This is commonly referred to as the \"peasantborn\" "
        "lineage, as most of the samurai in this lineage were either the "
        "peasant yoriki who assisted Tsuruchi in his days as an Imperial "
        "bounty hunter, or the mercenaries who fought under him when he "
        "retook Hachinaga Keep from his treacherous uncle. Takuan was "
        "Tsuruchi's most accomplished peasant assistant, and the only "
        "peasantborn Wasp samurai to merit a Crane wife."
    ),
}

# Mutually exclusive advantage/disadvantage pairs.
# Each tuple is (id_a, name_a, id_b, name_b).  Spans regular and campaign lists.
# Advantages/disadvantages that require extra detail fields.
# Each entry maps an ID to a dict describing what's needed:
#   "text": label for the freeform text field
#   "skills": True if the player must select skills (multi for many, single for one)
#   "player": True if the player must select another player character
ADVANTAGE_DETAIL_FIELDS = {
    "virtue": {"text": "Which virtue?"},
    "jealousy": {"text": "Which skill do you measure yourself by?"},
    "unconventional": {"text": "What aspect of bushido?"},
    "good_reputation": {"text": "What are you known for?"},
    "bad_reputation": {"text": "What are you known for?"},
    "dark_secret": {"text": "What is your secret?", "player": True},
    "driven": {"text": "What is your ultimate goal?"},
    "higher_purpose": {"text": "What is your cause?", "skills": "multi"},
    # Specialization is the only advantage that may be taken multiple times -
    # it has its own dedicated sub-section in the editor (one row per
    # instance) backed by Character.specializations, so it does NOT appear
    # in the per-advantage detail-field renderer above.
}

EXCLUSIVE_PAIRS = [
    ("vain", "Vain", "unkempt", "Unkempt"),
    ("imperial_favor", "Imperial Favor", "imperial_disdain", "Imperial Disdain"),
    ("quick_healer", "Quick Healer", "slow_healer", "Slow Healer"),
    ("virtue", "Virtue", "unconventional", "Unconventional"),
    ("wealthy", "Wealthy", "poor", "Poor"),
    ("family_reckoning_righteous_sting", "Family Reckoning: Righteous Sting",
     "family_reckoning_venomous_sting", "Family Reckoning: Venomous Sting"),
]
RECOGNITION_MAX_FACTOR = 1.5  # up to 150% of Rank
RECOGNITION_COST_PER_ONE = 1  # 1 XP per 1.0 Recognition
RECOGNITION_HALVE_START_XP = 3  # 3 XP to halve starting Recognition


# ---------------------------------------------------------------------------
# CAMPAIGN PLAYER ROSTER
# Discord ID -> default display name for all campaign participants.
# Used to pre-seed User records and populate the owner dropdown.
# ---------------------------------------------------------------------------
CAMPAIGN_PLAYERS = {
    "183026066498125825": "Eli",
    "282617191147241474": "Chris R.",
    "143899133680418818": "Phil",
    "551647271423574026": "Julie",
    "316306960855072769": "Marshall",
    "832037313558609930": "Alex",
    "829461716525514762": "Patrick",
    "741082265404047481": "Craig",
    "209412082351734785": "Sean",
    "153227112633860097": "Chris",
    "213078006250340353": "Joel",
    "193187249708335105": "Jack",
    "test_user_1": "Test User 1",
    "test_user_2": "Test User 2",
}


# ---------------------------------------------------------------------------
# COMBAT REFERENCE
# ---------------------------------------------------------------------------

COMBAT_SKILLS = {
    "attack": {
        "name": "Attack",
        "ring": "Fire",
        "start": 1,
        "max": 5,
        "cost_table": ADVANCED_SKILL_COSTS,
        "description": (
            "Roll Attack + Fire to hit. TN to hit = 5 + 5 * defender's Parry skill. "
            "Extra damage die for every 5 points exceeding the TN."
        ),
        "roll_description": "Roll Attack + Fire.",
    },
    "parry": {
        "name": "Parry",
        "ring": "Air",
        "start": 1,
        "max": 5,
        "cost_table": ADVANCED_SKILL_COSTS,
        "description": (
            "Roll Parry + Air to deflect an attack. TN = attacker's roll result. "
            "Your TN to be hit = 5 + 5 * Parry. Declaring parry before attack roll grants a free raise."
        ),
        "roll_description": "Roll Parry + Air. Your TN to be hit: 5 + 5 * Parry.",
    },
}

COMBAT_SKILL_START = 1
COMBAT_SKILL_MAX = 5


COMBAT_REFERENCE = {
    "attack_ring": Ring.FIRE,
    "attack_skill_start": 1,
    "tn_to_hit_formula": "5 + 5 * defender_parry",
    "parry_ring": Ring.AIR,
    "parry_skill_start": 1,
    "parry_tn": "attacker_roll_result",
    "wound_check_roll": "(Water+1)k(Water)",
    "wound_check_tn": "light_wound_total",
    "initiative_roll": "(Void+1) dice, keep all but highest, no reroll 10s",
    "void_points_max": "lowest_ring",
    "void_regen": "1 per 8 hours sleep",
    "impaired_threshold": "serious_wounds >= Earth",
    "mortally_wounded_threshold": "serious_wounds >= 2 * Earth",
    "weapons": {
        "katana": "4k2",
        "spear": "3k2",
        "wakizashi": "3k2",
        "knife": "2k2",
        "unarmed": "0k2",
    },
    "damage_formula": "weapon_dice + Fire_ring rolled dice",
}


# ---------------------------------------------------------------------------
# DATA CLASSES
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    ring: Ring
    category: str  # "social" or "knowledge"
    is_advanced: bool
    description: str
    roll_description: str
    # Full canonical rules text from upstream rules/02-skills.md. Hard
    # paragraph wraps from the source markdown are normalized so the text
    # reflows; paragraph breaks are preserved as `\n\n` and rendered with
    # `whitespace-pre-line`. ASCII tables (heraldry, manipulation) are
    # converted to bullet lists so they read cleanly on narrow screens.
    rules_text: str = ""


@dataclass(frozen=True)
class SchoolKnack:
    id: str
    name: str
    ring: Optional[str]  # Ring value, "varies", or None
    description: str
    rules_text: str = ""  # full canonical rules text from upstream rules repo


@dataclass(frozen=True)
class School:
    id: str
    name: str
    school_ring: str  # Ring value or special like "any non-Void"
    category: str  # bushi, counterattack, duelist, monk, investigator, court, artisan, spellcaster
    special_ability: str
    school_knacks: List[str]  # list of knack ids
    techniques: Dict[int, str]  # dan level -> description


@dataclass(frozen=True)
class ProfessionAbility:
    """One line item from a profession's list in rules/09-professions.md.

    ``ordinal`` is the ability's 1-based position in that list, and is the
    stable handle used in design docs, code comments and test names (the
    Wave Man abilities are referred to as W1-W10 throughout).

    ``implemented`` says the sheet applies this ability's math.
    ``reference_only`` says it is rendered as rules text for the player to
    relay to the GM, because it modifies what an *opponent* rolls and this
    app models one character's own rolls. The two are not opposites: W1 is
    both implemented (its first clause raises your attack) and carries a
    reference-text second clause about the defender's parry.
    """

    id: str
    ordinal: int
    name: str
    text: str
    # Whether this ability can be taken at all. Profession-level
    # availability is the usual gate, but one ability can be held back
    # inside an otherwise-live profession: the Worker's
    # advanced-skills-as-basic is campaign-specific, as its own
    # parenthetical says, so it renders greyed out rather than vanishing.
    available: bool = True
    implemented: bool = False
    reference_only: bool = False
    money_bonus: Optional[str] = None
    ritual_time: Optional[str] = None


@dataclass(frozen=True)
class Profession:
    """A profession, taken *instead of* a school (see design doc D1).

    A profession character has no School Ring, no school knacks and no Dan
    (D7); they may still buy foreign school knacks like anyone else (D8).
    Abilities cost no XP - they unlock on total XP (D2/D3) and each may be
    taken up to ``max_per_ability`` times (D4).
    """

    id: str
    name: str
    abilities: List[ProfessionAbility]
    rules_anchor: str
    # Three states, because the campaign needs three (design doc part 2, P6):
    #   "available" - abilities are in the pool and can be taken
    #   "preview"   - shown greyed out so players can see what is coming,
    #                 but not takeable
    #   "hidden"    - absent from the UI entirely. Ninja abilities are
    #                 special and have to be unlocked; that is a separate
    #                 feature, so they are not surfaced at all yet.
    availability: str = "preview"
    max_per_ability: int = 2

    @property
    def is_available(self) -> bool:
        """Can a character take these abilities?"""
        return self.availability == "available"

    @property
    def is_visible(self) -> bool:
        """Should the editor render this profession's block at all?"""
        return self.availability in ("available", "preview")

    @property
    def takeable_abilities(self) -> List["ProfessionAbility"]:
        """Abilities a character may actually pick from this profession."""
        return [a for a in self.abilities if a.available]

    @property
    def max_total_picks(self) -> int:
        return self.max_per_ability * len(self.takeable_abilities)



@dataclass(frozen=True)
class Advantage:
    id: str
    name: str
    xp_cost: int
    description: str


@dataclass(frozen=True)
class Disadvantage:
    id: str
    name: str
    xp_value: int
    description: str


@dataclass(frozen=True)
class Spell:
    id: str
    name: str
    element: Ring
    mastery_level: int
    description: str


# ---------------------------------------------------------------------------
# SKILLS
# ---------------------------------------------------------------------------

_SKILLS_LIST: List[Skill] = [
    # --- Social Skills (Basic, rolled with Air) ---
    Skill(
        id="bragging",
        name="Bragging",
        ring=Ring.AIR,
        category="social",
        is_advanced=False,
        description=(
            "Open roll to convince someone of your talent or qualifications. "
            "Bonus equals twice your Recognition plus twice your Honor."
        ),
        roll_description="Roll Bragging + Air. Bonus: +2x Recognition + 2x Honor.",
        rules_text=(
            "Make an open bragging roll whenever you want to convince someone "
            "that you're very talented or well qualified in some area. This can "
            "represent bragging about either your skill in general or one of "
            "your specific accomplishments. Either way, you receive a bonus of "
            "twice your character's Recognition plus twice your character's "
            "Honor."
            "\n\n"
            "When you argue with another character about who is better at "
            "something, make a contested bragging roll. Sum the Honor and "
            "Recognition scores of each character and give the character with "
            "the higher total an additional bonus equal to twice the "
            "difference. When bragging on behalf of someone else, use your "
            "Honor and their Recognition. GMs are always encouraged to also "
            "assign free raises to either side based on the circumstances."
        ),
    ),
    Skill(
        id="etiquette",
        name="Etiquette",
        ring=Ring.AIR,
        category="social",
        is_advanced=False,
        description=(
            "Open roll for formal situations and first impressions."
        ),
        roll_description="Roll Etiquette + Air.",
        rules_text=(
            "Protocol is extremely important in Rokugan, particularly for "
            "encounters which are formal and/or with people you've just met. "
            "In these situations, make an open etiquette roll to act suitably "
            "genteel. GMs will often use this as the basis for the first "
            "impression your characters make on an NPC."
        ),
    ),
    Skill(
        id="intimidation",
        name="Intimidation",
        ring=Ring.AIR,
        category="social",
        is_advanced=False,
        description=(
            "Open roll for threats. The GM sets hidden thresholds that "
            "determine the degree of success."
        ),
        roll_description="Roll Intimidation + Air. GM sets hidden thresholds.",
        rules_text=(
            "Make an open intimidation roll when you wish to either make overt "
            "threats or be implicitly menacing. This can represent either "
            "direct threat of physical violence or more subtle consequences. "
            "For example, when interrogating a particular NPC, the GM might "
            "decide that a roll of 25 will unsettle the them, a roll of 40 "
            "will make them very concerned, and a roll of 55 will really shake "
            "them up. GMs should decide these figures in advanced based on the "
            "circumstances, but without telling players the final numbers. "
            "This is an exception to the general rule that players get to know "
            "their TNs."
        ),
    ),
    Skill(
        id="sincerity",
        name="Sincerity",
        ring=Ring.AIR,
        category="social",
        is_advanced=False,
        description=(
            "Contested vs interrogation when lying. Open roll for commitments. "
            "Bonus equals twice your Honor on open rolls."
        ),
        roll_description=(
            "Roll Sincerity + Air. Contested vs Interrogation when lying. "
            "Bonus: +2x Honor on open rolls."
        ),
        rules_text=(
            "The most common use of this skill is to lie; in this case it is "
            "rolled contested against interrogation. However, you also make an "
            "open roll when making a statement of commitment or convincing "
            "argument which depends on an NPC believing that you're sincere. "
            "You receive a bonus of twice your honor to all open sincerity "
            "rolls."
        ),
    ),
    Skill(
        id="sneaking",
        name="Sneaking",
        ring=Ring.AIR,
        category="social",
        is_advanced=False,
        description=(
            "Open roll to be unremarkable. Contested vs investigation to stay hidden."
        ),
        roll_description=(
            "Roll Sneaking + Air. Open to be unremarkable; contested vs Investigation to stay hidden."
        ),
        rules_text=(
            "Your character might occasionally wish to go somewhere without "
            "being remembered or perhaps without being seen at all. Make an "
            "open roll when your character has minor interactions with NPCs "
            "but doesn't wish to be remembered; the greater the roll the more "
            "unremarkable and forgettable the encounter. Roll this contested "
            "against the investigation of potential observers when trying to "
            "remain completely hidden. In either case GMs should often grant "
            "situational free raises to either side."
        ),
    ),
    Skill(
        id="tact",
        name="Tact",
        ring=Ring.AIR,
        category="social",
        is_advanced=False,
        description=(
            "Open roll before saying something offensive. Contested vs manipulation."
        ),
        roll_description="Roll Tact + Air. Contested vs Manipulation.",
        rules_text=(
            "Sometimes you have to speak unpleasant truths and/or say things "
            "which might not be well received. Make an open tact roll before "
            "saying something which you know might offend someone. If you say "
            "something which inadvertently irritates an NPC, the GM may let "
            "you say something to recover and then call for a tact roll with a "
            "TN based on the emotions of the NPC and how well you improvised. "
            "You also use tact in contested rolls against the manipulation "
            "skill."
        ),
    ),

    # --- Social Skills (Advanced, rolled with Air) ---
    Skill(
        id="acting",
        name="Acting",
        ring=Ring.AIR,
        category="social",
        is_advanced=True,
        description=(
            "Grants 1 free raise per rank on sincerity, intimidation, and sneaking rolls. "
            "Contested vs interrogation for impersonation."
        ),
        roll_description=(
            "Roll Acting + Air. Grants 1 free raise per rank on sincerity, intimidation, sneaking. "
            "Contested vs Interrogation for impersonation."
        ),
        rules_text=(
            "The main use of acting is helping your basic skills; you receive "
            "one free raise on all sincerity, intimidation, and sneaking rolls "
            "which are used to blend into crowds for every point of acting "
            "your character has. However, less scrupulous characters can also "
            "use it to pretend to be from another social class. In this case, "
            "roll acting contested against the interrogation of anyone "
            "speaking to the character using it."
        ),
    ),
    Skill(
        id="interrogation",
        name="Interrogation",
        ring=Ring.AIR,
        category="social",
        is_advanced=True,
        description=(
            "Contested vs sincerity to detect lies. "
            "Excess of 10+ reveals concealment; 20+ reveals motivations."
        ),
        roll_description=(
            "Roll Interrogation + Air. Contested vs Sincerity. "
            "10+ excess reveals concealment; 20+ excess reveals motivations."
        ),
        rules_text=(
            "Roll this contested against the sincerity of an NPC when you "
            "wish to detect whether they're lying. If you are speaking to them "
            "casually rather than grilling them, they get 4 free raises. If "
            "instead you are clearly interrogating them but they are telling a "
            "lie which they believe you are incapable of proving wrong, they "
            "get 2 free raises. GMs are also encouraged to assign situational "
            "free raises to the interrogator when the other person is scared, "
            "feels guilty, etc."
            "\n\n"
            "This skill is rolled once for each line of questioning. When you "
            "ask questions that get closer to the truth and continue to force "
            "the other side to lie, you receive free raises. Conversely, when "
            "the liar manages to steer the conversation to things which they "
            "have ready answers for or don't have to lie at all, they receive "
            "free raises."
            "\n\n"
            "Exceeding the opposing sincerity roll tells you whether the other "
            "person is lying. Exceeding it by at least 10 tells you whether "
            "they're concealing information even if they're not lying "
            "outright. Exceeding it by at least 20 lets you perceive their "
            "specific motivations whether they're lying or not."
        ),
    ),
    Skill(
        id="manipulation",
        name="Manipulation",
        ring=Ring.AIR,
        category="social",
        is_advanced=True,
        description=(
            "Contested vs tact. Success forces acknowledgment, retraction, or "
            "apology based on margin of success."
        ),
        roll_description=(
            "Roll Manipulation + Air. Contested vs Tact. "
            "Success forces acknowledgment/retraction/apology based on margin."
        ),
        rules_text=(
            "Roll this skill contested against another character's tact when "
            "you wish to demand an explanation for something that character "
            "said. This can involve twisting their words to seem insulting, or "
            "even make it look like they're saying something they didn't "
            "intend to. After declaring exactly what you are responding to and "
            "how your character is reacting, roll this contested against the "
            "other person's tact. GMs are encouraged to assign free raises to "
            "either side based on the circumstances. Success varies based on "
            "the amount your roll exceeded theirs, according to the following "
            "table:"
            "\n\n"
            "• Delta <10: They are forced to admit you have a point, but "
            "may restate their own."
            "\n"
            "• Delta 10-20: They must alter their original statement to "
            "respond to what you said."
            "\n"
            "• Delta 20-30: They must retract their original argument "
            "but may make a different one."
            "\n"
            "• Delta 30-40: They must retract their statement and "
            "concede that you're right."
            "\n"
            "• Delta 40-50: They must apologize to you for what they "
            "said or look bad."
        ),
    ),

    # --- Knowledge Skills (Basic, rolled with Water) ---
    Skill(
        id="culture",
        name="Culture",
        ring=Ring.WATER,
        category="knowledge",
        is_advanced=False,
        description=(
            "Open roll for arts, fashion, and literature. "
            "Gift purchasing gets free raises equal to your commerce skill."
        ),
        roll_description=(
            "Roll Culture + Water. Free raises on gift purchases = Commerce skill."
        ),
        rules_text=(
            "Being cultured is very important to the samurai caste. This "
            "ranges from knowing which arts and fashions are in style to being "
            "well versed in literature and drama. Make open rolls to discuss "
            "or make decisions about anything covered by this skill."
            "\n\n"
            "This includes buying gifts; rolling this skill allows you to "
            "purchase gifts specifically tailored to the recipient, which can "
            "both impress them as well as save you money. Make an open roll "
            "when buying a gift and give yourself a number of free raises "
            "equal to your commerce. You are able to buy an equivalently good "
            "gift by spending X% less, where X is your roll minus 25 (minimum "
            "0)."
        ),
    ),
    Skill(
        id="heraldry",
        name="Heraldry",
        ring=Ring.WATER,
        category="knowledge",
        is_advanced=False,
        description=(
            "TN-based (25-95) modified by familiarity, research, and Recognition."
        ),
        roll_description=(
            "Roll Heraldry + Water. TN 25-95 modified by familiarity, research, Recognition."
        ),
        rules_text=(
            "When dealing with any House, it pays to know the local politics, "
            "especially alliances and feuds between its officials. GMs should "
            "take the question being asked and assign a base TN according to "
            "the chart below, with three potential modifications to the TN:"
            "\n• up to +/- 20 based on how familiar the PCs are with the House"
            "\n• up to -20 if the PCs are able to conduct specific research "
            "about a target"
            "\n• +/- 5 for each point of Recognition below/above normal for "
            "the target's station"
            "\n\n"
            "Information gained by TN:"
            "\n• TN 25: domain size, wealth, neighbors"
            "\n• TN 35: basic history, political and military alliances"
            "\n• TN 45: internal lineage and ministry politics"
            "\n• TN 55: individual top officials - chancellors and ministers "
            "and their families"
            "\n• TN 65: provinces and governors, lineage sub-branches, major "
            "merchant houses"
            "\n• TN 75: provincial politics within the provincial ministries "
            "and lineages"
            "\n• TN 85: counties, county politics, county magistrates, and "
            "their relationships"
            "\n• TN 95: small local stories and institutions, samurai without "
            "noteworthy posts"
        ),
    ),
    Skill(
        id="investigation",
        name="Investigation",
        ring=Ring.WATER,
        category="knowledge",
        is_advanced=False,
        description=(
            "Finding clues, forgeries, codes. The GM does NOT reveal the TN "
            "(exception to normal rules)."
        ),
        roll_description=(
            "Roll Investigation + Water. GM does NOT reveal TN (special exception)."
        ),
        rules_text=(
            "Finding criminals often requires many skills, from looking for "
            "clues to identifying forgeries to breaking codes to following "
            "tracks of a fleeing suspect. Rolls you make with this skill have "
            "TNs, but the GM will not reveal them; this is an exception to "
            "the rule that TNs are known to players."
        ),
    ),
    Skill(
        id="law",
        name="Law",
        ring=Ring.WATER,
        category="knowledge",
        is_advanced=False,
        description=(
            "Open or contested roll for legality arguments. "
            "Can compel NPC compliance."
        ),
        roll_description="Roll Law + Water. Open/contested for legality arguments.",
        rules_text=(
            "Rokugani law gives enormous discretion to magistrate, so what "
            "you're forbidden or permitted do often depends on whether you "
            "can convince NPCs that your actions are legitimate. Conversely, "
            "you may try to compel NPCs to take some action by claiming that "
            "it's legally mandated. Either way, make open rolls for "
            "information and unopposed arguments, and make contested rolls "
            "when debating law with another character."
        ),
    ),
    Skill(
        id="precepts",
        name="Precepts",
        ring=Ring.WATER,
        category="knowledge",
        is_advanced=False,
        description=(
            "Arguing righteousness via bushido and Shinsei. "
            "Bonus equals twice your Honor."
        ),
        roll_description="Roll Precepts + Water. Bonus: +2x Honor.",
        rules_text=(
            "Samurai live and die by what they believe to be right, and their "
            "sense of morality is based on a thousand years of writings on "
            "ethical living. Use this to argue that your position is the most "
            "righteous by citing tenants of bushido, sayings of Shinsei, etc. "
            "Make open rolls when your argument is unopposed and contested "
            "rolls when someone argues against you. You receive a bonus of "
            "twice your honor to all precepts rolls."
        ),
    ),
    Skill(
        id="strategy",
        name="Strategy",
        ring=Ring.WATER,
        category="knowledge",
        is_advanced=False,
        description=(
            "Tactics, troop command, Shadowlands creatures, skill games. "
            "Contested for battles and games."
        ),
        roll_description="Roll Strategy + Water. Contested for battles/games.",
        rules_text=(
            "This skill grants an understanding of tactics as well as how to "
            "actually command forces of troops, police, etc. It also gives a "
            "working knowledge of bandits, mercenaries, and creatures from "
            "the Shadowlands. Finally, it's used for games of skill such as "
            "shogi or go. Roll this contested when engaged in a game or "
            "battle or when arguing against someone, and roll open otherwise."
        ),
    ),

    # --- Knowledge Skills (Advanced, rolled with Water) ---
    Skill(
        id="commerce",
        name="Commerce",
        ring=Ring.WATER,
        category="knowledge",
        is_advanced=True,
        description="Money, taxes, business. Open or contested.",
        roll_description="Roll Commerce + Water. Open/contested.",
        rules_text=(
            "Most samurai have only the vaguest notion of how money even "
            "works; their needs are provided for by their daimyo. This skill "
            "grants an understanding of how money, taxes, and businesses all "
            "function and interact. Roll this open for information or to make "
            "an unopposed argument, and contested if someone argues against "
            "you."
        ),
    ),
    Skill(
        id="history",
        name="History",
        ring=Ring.WATER,
        category="knowledge",
        is_advanced=True,
        description=(
            "Grants 1 free raise per rank on culture, law, and strategy rolls. "
            "Also grants free raises on heraldry rolls about places, families, "
            "and institutions (not specific individuals). "
            "Open or contested for citing historical examples."
        ),
        roll_description=(
            "Roll History + Water. Grants 1 free raise/rank on culture, law, strategy. "
            "Also heraldry (places/families/institutions only). Open/contested for examples."
        ),
        rules_text=(
            "With over 1,000 years of history, you'll rarely encounter "
            "situations in Rokugan which haven't happened before. Make an "
            "open roll with this skill to cite a historical example in an "
            "unopposed argument, and roll contested when someone argues "
            "against you."
            "\n\n"
            "This also aids your basic skills; you receive one free raise on "
            "all culture, law, and strategy rolls for every point of history "
            "your character has. You also receive these free raises on "
            "heraldry rolls, but these free raises on heraldry only apply to "
            "your knowledge of places and families and institutions rather "
            "than specific individuals."
        ),
    ),
    Skill(
        id="underworld",
        name="Underworld",
        ring=Ring.WATER,
        category="knowledge",
        is_advanced=True,
        description=(
            "Knowledge of bandits, smugglers, bloodspeakers, and ninja. "
            "Open or contested."
        ),
        roll_description="Roll Underworld + Water. Open/contested.",
        rules_text=(
            "Bandits, smugglers, bloodspeakers, opium dens, gambling houses, "
            "and even ninja are rife throughout Rokugan. This skill grants "
            "understanding of how these groups function and how they interact "
            "with one another. This skill is rolled open for information and "
            "unopposed arguments, and rolled contested when someone debates "
            "you."
        ),
    ),
]

SKILLS: Dict[str, Skill] = {s.id: s for s in _SKILLS_LIST}


# ---------------------------------------------------------------------------
# SCHOOL KNACKS
# ---------------------------------------------------------------------------

_KNACKS_LIST: List[SchoolKnack] = [
    SchoolKnack(
        id="absorb_void",
        name="Absorb Void",
        ring=None,
        description=(
            "Per-adventure ability to absorb and redirect void energy. "
            "Used by Isawa shugenja. Not rolled."
        ),
        rules_text=(
            "A number of times per adventure equal to your rank in this knack, you may draw void from your surroundings and regain a spent void point.  If you target a character when doing this, that character loses a void point; if that character has no void points then the next time they would regain one they do not.  You may do this either while conversing with that character or when attacking or being attacked by that character in combat, but you may not target the same character more than once per day."
        ),
    ),
    SchoolKnack(
        id="athletics",
        name="Athletics",
        ring="varies",
        description=(
            "Physical feats of agility, climbing, running, swimming, and acrobatics."
        ),
        rules_text=(
            "When performing physical actions which are not covered by skills (e.g. running, climbing, swimming, etc) everyone rolls (2 * Ring)k(Ring).  Characters with the athletics knack roll extra dice on such rolls equal to their rank in this knack."
            "\n\n"
            "Additionally, you may substitute this knack for your attack or parry when making those rolls, i.e. (athletics + Fire)k(Fire) or (athletics + Air)k(Air).  This comes at a penalty: if you use it to attack, your TN to hit is increased by 5 times the defender's parry skill, and if you use it to parry, then your TN is raised by 5 times the attack skill of the attacker."
        ),
    ),
    SchoolKnack(
        id="commune",
        name="Commune",
        # Commune is rolled with the character's SCHOOL RING (GM ruling
        # 2026-09-20; SCHOOL_RING_KNACK_IDS is what makes the code do that).
        # "varies" stays as the catalog value because it is only ever the
        # FALLBACK, for a character whose school ring cannot be resolved.
        # ``rules_text`` below still carries the older "Ring of the element"
        # wording on purpose: it quotes rules/05-school_knacks.md, whose
        # matching edit had not been published when this was written.
        ring="varies",
        description=(
            "Ask the elemental kami what they have witnessed. "
            "Costs a void point, and is rolled with your School Ring."
        ),
        rules_text=(
            "You may ask the elemental spirits about events which they have recently witnessed.  Spend a void point and roll this knack with the Ring of the element of the spirits you are questioning.  This is an open roll, and the GM weighs it against the time passed since the events in question and how much has happened here since then."
            "\n\n"
            "Different elemental spirits perceive humans differently and give different types of information about them.  Fire spirits read surface thoughts, Air spirits sense emotional states, Earth spirits perceive the motives behind actions, and Water spirits see the directions of comings and goings.  The higher your roll, the more details about these things you receive."
        ),
    ),
    SchoolKnack(
        id="conviction",
        name="Conviction",
        ring=None,
        description=(
            "Inner spiritual resolve. Used by monks and priests to fuel "
            "special abilities and resist spiritual corruption."
        ),
        rules_text=(
            "You receive 2X points per day, where X is equal to the rank of this knack.  After you make any roll, you may spend up to X of these points to raise the roll by the number of points spent."
        ),
    ),
    SchoolKnack(
        id="counterattack",
        name="Counterattack",
        ring=Ring.FIRE.value,
        description=(
            "Attack made in response to being attacked. Rolled with Fire. "
            "Normally costs 2 action dice as an interrupt action; "
            "some schools reduce this to 1."
        ),
        rules_text=(
            "When an opponent attacks you, roll this knack to make an attack against them before they roll theirs.  If you counterattack an attack directed at someone else, the TN is raised by 5 times the attacker's parry skill.  You may counterattack as an interrupt action."
        ),
    ),
    SchoolKnack(
        id="detect_taint",
        name="Detect Taint",
        ring=Ring.EARTH.value,
        description=(
            "Sense the presence and degree of Shadowlands Taint in a target. "
            "Rolled with Earth."
        ),
        rules_text=(
            "This knack is used to detect the Shadowlands Taint in humans.  To use it, you must spend a full minute concentrating on someone, who cannot leave your sight during this time.  Success is automatic against anyone without the ability to conceal their Shadowlands Taint, although you must still roll the knack every time."
            "\n\n"
            "Against bloodspeakers, this is a contested roll against their Fear knack.  If successful, the GM secretly rolls 1k1, and the Witch Hunter successfully detects the Shadowlands Taint if the roll is greater than twice the bloodspeaker's School Rank."
            "\n\n"
            "The following bonuses and penalties apply to the contested roll:\n"
            "- The bloodspeaker gets a bonus of 10 * (7 - X) to their roll, where X is the bloodspeaker's Shadowlands Taint.\n"
            "- If forced to swallow a piece of jade, this bonus is eliminated entirely.\n"
            "- If stabbed by a jade object enough to draw blood during the roll, bloodspeakers can't reroll 10s.\n"
            "- Because servants of the Dark Lord cannot stand to be bound, if you tie the hands of a bloodspeaker, they are unable to receive any other bonuses to their roll, such as their Desire knack, or their Rank 3 Technique.\n"
            "- By tying a bloodspeaker's arms tightly to their body as well as tightly tying their legs together, Witch Hunters receive two free raises per hour in which the bloodspeaker was tied in this manner before the detect Taint roll is made.\n"
            "- By spending extra time concentrating on a single target, the Witch Hunter receives two free raises per hour."
        ),
    ),
    SchoolKnack(
        id="discern_honor",
        name="Discern Honor",
        ring=None,
        description=(
            "Sense the approximate Honor level of another character. "
            "No roll required; passive ability."
        ),
        rules_text=(
            "By engaging another character in conversation you may gain insight into that character's Honor.  When you use this knack the GM tells you that character's honor + 0.5 * (1k1 - 5).  After each conversation past the first, you get a more accurate idea of their honor, and the GM tells you a number which is 0.X closer to the truth, where X is your rank in this knack."
        ),
    ),
    SchoolKnack(
        id="double_attack",
        name="Double Attack",
        ring=Ring.FIRE.value,
        description=(
            "Make two attacks in a single action. Rolled with Fire. "
            "Each attack is rolled separately."
        ),
        rules_text=(
            "The TN to hit your target is raised by 20.  If successful, roll extra damage dice as if the TN hadn't been raised, and inflict a serious wound in addition to the normal damage roll.  On an unsuccessful parry, this extra serious wound becomes 2 extra rolled damage dice, or 4 extra rolled damage dice if someone else unsuccessfully parried for the target."
        ),
    ),
    SchoolKnack(
        id="dragon_tattoo",
        name="Dragon Tattoo",
        ring=None,
        description=(
            "Mystical tattoos of the Togashi order that grant supernatural abilities. "
            "Each tattoo has a unique effect."
        ),
        rules_text=(
            "At the beginning of each combat round, you may breathe spiritual fire which extends around you 10 feet in every direction.  These flames do not harm physical objects, except that they deal (2X)k1 damage to any characters you choose to be harmed, where X is your rank in this knack."
        ),
    ),
    SchoolKnack(
        id="feint",
        name="Feint",
        ring=Ring.FIRE.value,
        description=(
            "A deceptive attack that sets up future strikes. Rolled with Fire. "
            "May grant temporary void points or TN reductions depending on school."
        ),
        rules_text=(
            "This attack does no damage, but if successful it yields a temporary void point which may be used this round.  Your highest action is then moved to the current phase.  The target is not told whether the attack against them is a feint until after they see whether it hits, and after any parries are resolved."
        ),
    ),
    SchoolKnack(
        id="iaijutsu",
        name="Iaijutsu",
        ring=Ring.FIRE.value,
        description=(
            "The art of the draw-cut. Rolled with Fire for the strike. "
            "The iaijutsu stance phase uses Air. "
            "Used in formal duels and surprise attacks."
        ),
        rules_text=(
            "The iaijutsu rules are explained with the other combat rules."
        ),
    ),
    SchoolKnack(
        id="kharmic_spin",
        name="Kharmic Spin",
        ring=Ring.VOID.value,
        description=(
            "Manipulate fate and kharmic energy. Rolled with Void. "
            "Used by Isawa Ishi shugenja."
        ),
        rules_text=(
            "Spend a void and roll this knack to swap the highest and second highest Ring ranks of the target character for the remainder of one conversation or fight.  In the case of a tie for the second-highest Ring, the target chooses which Ring is switched with the highest one.  You roll this knack against a secret TN equal to 5 times the sum of the ranks of the target character's two highest Rings.  You may do this either while conversing with that character or when attacking or being attacked by that character in combat, but you may not target the same character more than once per day."
        ),
    ),
    SchoolKnack(
        id="lunge",
        name="Lunge",
        ring=Ring.FIRE.value,
        description=(
            "An aggressive, committed attack that sacrifices defense for offense. "
            "Rolled with Fire."
        ),
        rules_text=(
            "Roll this knack instead of attack when attacking someone to roll an extra die of damage if you hit.  Everyone fighting you gets a free raise on their next attack against you this round."
        ),
    ),
    SchoolKnack(
        id="oppose_knowledge",
        name="Oppose Knowledge",
        ring=Ring.AIR.value,
        description=(
            "Counter or undermine another character's knowledge-based arguments. "
            "Rolled with Air."
        ),
        rules_text=(
            "You have such command over factual arguments that you can trip others up.  Once per conversation you may target a character, roll this knack, and divide the result by 5, rounding down.  Subtract that amount from all skill rolls made by that character for the rest of the conversation which roll with Water."
        ),
    ),
    SchoolKnack(
        id="oppose_social",
        name="Oppose Social",
        ring=Ring.WATER.value,
        description=(
            "Counter or undermine another character's social maneuvers. "
            "Rolled with Water."
        ),
        rules_text=(
            "You have such command over social situations that you can trip others up.  Once per conversation you may target a character, roll this knack, and divide the result by 5, rounding down.  Subtract that amount from all skill rolls made by that character for the rest of the conversation which roll with Air."
        ),
    ),
    SchoolKnack(
        id="otherworldliness",
        name="Otherworldliness",
        ring=None,
        description=(
            "An aura of spiritual detachment and mystical presence. "
            "Passive social effect; no roll required."
        ),
        rules_text=(
            "When rolling a basic skill, you may increase the skill's rank by one, to a maximum of five.  This may be done multiple times on the same roll, but only a number of times per adventure equal to twice your rank in this knack."
        ),
    ),
    SchoolKnack(
        id="pontificate",
        name="Pontificate",
        ring="Water or Air",
        description=(
            "Deliver lengthy speeches and sermons that inspire or persuade. "
            "Rolled with Water or Air, whichever is higher."
        ),
        rules_text=(
            "Once per conversation, you may use your practiced aura of knowledgeable confidence to roll this knack instead of any basic skill when making an uncontested roll.  This knack may be rolled with either Water or Air, whichever is higher at the time it is rolled."
        ),
    ),
    SchoolKnack(
        id="presence",
        name="Presence",
        ring=Ring.WATER.value,
        description=(
            "Project authority and command attention in a scene. "
            "Rolled with Water."
        ),
        rules_text=(
            "Once per conversation, you may use your practiced presence of "
            "authority to roll this knack instead of any skill when making a "
            "contested roll initiated by another character."
        ),
    ),
    SchoolKnack(
        id="spellcasting",
        name="Spellcasting",
        ring="varies",
        description=(
            "Cast elemental spells. Rolled with the ring of the element being cast. "
            "Requires the Shugenja school."
        ),
        rules_text=(
            "To cast a spell, you spend actions equal to its mastery level minus 2.  You then roll this knack with the Ring of that spell's element against a TN of its mastery level times 5.  You may not cast the same spell more than once per combat round."
            "\n\n"
            "After you roll, you lose void points equal to its mastery level.  For every 5 by which you exceed the TN, this cost is lowered by 1, to a minimum of 1.  If you end up not having enough void points, then all of your void points are lost and you fail to cast the spell."
        ),
    ),
    SchoolKnack(
        id="worldliness",
        name="Worldliness",
        ring=None,
        description=(
            "Broad familiarity with the customs, practices, and ways of the world. "
            "Passive benefit; no roll required."
        ),
        rules_text=(
            "Each adventure, you may spend a number of extra void points equal "
            "to the rank of this knack."
        ),
    ),
]

SCHOOL_KNACKS: Dict[str, SchoolKnack] = {k.id: k for k in _KNACKS_LIST}

# Knacks that are NOT eligible to be taken as foreign school knacks. Their
# mechanical effects depend on training that's only available within their home
# schools (spell-casting, taint detection, the Tattooed Order's tattoos, etc.).
SUPERNATURAL_KNACK_IDS: frozenset = frozenset({
    "absorb_void",
    "commune",
    "detect_taint",
    "dragon_tattoo",
    "spellcasting",
})


def eligible_foreign_knack_ids(school_id: str, taken_foreign_ids) -> List[str]:
    """Return the sorted list of knack ids the character may add as foreign knacks.

    Excludes:
      - the character's own school's three knacks (already free at rank 1),
      - every supernatural knack (not learnable outside its home school),
      - any foreign knack already on the character (no duplicates).
    Sorted by display name for stable picker ordering.
    """
    school = SCHOOLS.get(school_id) if school_id else None
    own = set(school.school_knacks) if school else set()
    taken = set(taken_foreign_ids or [])
    candidates = [
        kid for kid in SCHOOL_KNACKS
        if kid not in own
        and kid not in taken
        and kid not in SUPERNATURAL_KNACK_IDS
    ]
    candidates.sort(key=lambda kid: SCHOOL_KNACKS[kid].name)
    return candidates


# ---------------------------------------------------------------------------
# SCHOOLS
# ---------------------------------------------------------------------------

_SCHOOLS_LIST: List[School] = [
    # ======================== BUSHI SCHOOLS ========================

    School(
        id="akodo_bushi",
        name="Akodo Bushi",
        school_ring=Ring.WATER.value,
        category="bushi",
        special_ability=(
            "You get four temporary void points after a successful feint "
            "and one void point after an unsuccessful feint."
        ),
        school_knacks=["double_attack", "feint", "iaijutsu"],
        techniques={
            1: "Roll one extra die on attack, double attack, and wound checks.",
            2: "You get a free raise on wound checks.",
            3: (
                "After you exceed the TN of a wound check, divide the difference between your wound check and the damage roll by 5, rounding down.  You may add that number multiplied by X to any future type of attack roll this combat, where X is your attack skill."
            ),
            4: (
                "Raise your current and maximum Water by 1.  Raising your Water now costs 5 fewer XP.  After making any combat roll for which void points may be spent, you may spend void points to receive a free raise for each void point spent.  Void points spent this way are not subject to the normal limit on how many void points may be spent on a single roll."
            ),
            5: (
                "After you take damage, you may spend void points to deal 10 light wounds to the attacker for each void point spent, up to the amount of damage you took."
            ),
        },
    ),

    School(
        id="bayushi_bushi",
        name="Bayushi Bushi",
        school_ring=Ring.FIRE.value,
        category="bushi",
        special_ability=(
            "When spending void points on all types of attack rolls, add 1k1 to "
            "the damage rolls of those attacks per void point spent."
        ),
        school_knacks=["double_attack", "feint", "iaijutsu"],
        techniques={
            1: "Roll one extra die on iaijutsu, double attack, and wound checks.",
            2: "You get a free raise on double attack rolls.",
            3: (
                "Your feints do Xk1 damage, where X is your attack skill.  You don't roll extra damage dice from your Fire or from exceeding the TN, but your Special Ability may increase the damage."
            ),
            4: (
                "Raise your current and maximum Fire by 1.  Raising your Fire now costs 5 fewer XP.  After a successful or unsuccessful feint, you may apply a free raise to a future attack roll of any type this combat after seeing your roll."
            ),
            5: (
                "When you fail a wound check, calculate your serious wounds as "
                "if you had half your number of light wounds (rounded down)."
            ),
        },
    ),

    School(
        id="hida_bushi",
        name="Hida Bushi",
        school_ring=Ring.WATER.value,
        category="bushi",
        special_ability=(
            "You may counterattack as an interrupt action by spending only one action die, but if you do so then the attacker gets a free raise on their attack roll."
        ),
        # rules/04-schools.md: counterattack, double attack, iaijutsu. This
        # read "lunge" instead of "double_attack" until 2026-08-29; corrected
        # against the rules with the GM, who confirmed no character had taken
        # the school yet, so no build was affected.
        school_knacks=["counterattack", "double_attack", "iaijutsu"],
        techniques={
            1: "Roll one extra die on attack, counterattack, and wound checks.",
            2: "You get a free raise on counterattack rolls.",
            3: (
                "You may re-roll 2X dice on each counterattack roll or X dice on any other type of attack roll, where X is your attack skill.  When impaired, your number of extra dice on these rolls is divided in half (rounded up), but you reroll 10s on these rolls despite being impaired."
            ),
            4: (
                "Raise your current and maximum Water by 1.  Raising your Water now costs 5 fewer XP.  Instead of making a wound check, you may choose to take 2 serious wounds to reduce your light wounds to 0.  You may not do this during the iaijutsu phase of a duel."
            ),
            5: (
                "When you counterattack successfully, note the quantity X by which the counterattack roll exceeded its TN.  Add X to your wound check on the damage from the attack you counterattacked.  You may choose to counterattack after seeing the attacker's damage roll, but that roll goes through even if your counterattack impairs or kills the attacker."
            ),
        },
    ),

    School(
        id="mirumoto_bushi",
        name="Mirumoto Bushi",
        school_ring=Ring.VOID.value,
        category="bushi",
        special_ability=(
            "Your successful or unsuccessful parries give you a temporary void point."
        ),
        school_knacks=["counterattack", "double_attack", "iaijutsu"],
        techniques={
            1: "Roll one extra die on parry, double attack, and wound checks.",
            2: "You get a free raise on parry rolls.",
            3: (
                "At the beginning of each round, you get 2X points, where X is your attack skill.  Each point may be spent to decrease the phase of one of your actions by 1 in order to parry, or to provide a bonus of +2 on a parry or any type of attack after seeing your roll."
            ),
            4: (
                "Raise your current and maximum Void by 1.  Raising your Void now costs 5 fewer XP.  Failed parries against your double attacks do not prevent the automatic serious wound, and against your regular attacks the number of extra rolled damage dice the failed parry reduced is cut in half (rounded down)."
            ),
            5: "Your void points provide an extra +10 when spent on combat rolls.",
        },
    ),

    School(
        id="matsu_bushi",
        name="Matsu Bushi",
        school_ring=Ring.FIRE.value,
        category="bushi",
        special_ability=(
            "You always roll 10 dice when rolling initiative, keeping the "
            "usual number as action dice."
        ),
        school_knacks=["double_attack", "iaijutsu", "lunge"],
        techniques={
            1: "Roll one extra die on double attack, iaijutsu, and wound checks.",
            2: "You get a free raise on iaijutsu rolls.",
            3: (
                "When you spend a void point, you may add 3X to any future wound check this combat after seeing your roll, where X is your attack skill."
            ),
            4: (
                "Raise your current and maximum Fire by 1.  Raising your Fire now costs 5 fewer XP.  When you miss the TN on a double attack roll by less than 20, you are still considered to have hit, but you deal no extra damage."
            ),
            5: (
                "After you deal light wounds which result in the target taking one or more serious wounds, their light wound total is reset to 15 instead of 0."
            ),
        },
    ),

    School(
        id="otaku_bushi",
        name="Otaku Bushi",
        school_ring=Ring.FIRE.value,
        category="bushi",
        special_ability=(
            "After an attack against you is completely resolved, you may make "
            "a lunge attack at your attacker as an interrupt action at the cost "
            "of one action die."
        ),
        school_knacks=["double_attack", "iaijutsu", "lunge"],
        techniques={
            1: "Roll one extra die on iaijutsu, lunge, and wound checks.",
            2: "You get a free raise on wound checks.",
            3: (
                "After resolving any kind of successful or unsuccessful attack against a target, increase that character's next X action dice this turn by (6 - that character's Fire) min 1, where X is your attack skill, to a maximum of phase 10."
            ),
            4: (
                "Raise your current and maximum Fire by 1.  Raising your Fire now costs 5 fewer XP.  When you lunge, you always roll the extra damage die provided by the lunge knack even if your attack is unsuccessfully parried, and the next attack against you no longer provides the attacker with a free raise."
            ),
            5: (
                "After a successful attack or lunge roll, you may decrease the number of rolled damage dice by 10, to a minimum of 2, to automatically deal a serious wound to your target.  You may only do this once per damage roll."
            ),
        },
    ),

    School(
        id="shinjo_bushi",
        name="Shinjo Bushi",
        school_ring=Ring.AIR.value,
        category="bushi",
        special_ability=(
            "Each action you take in combat has a bonus of 2X, where X is the "
            "number of phases for which the action die was held."
        ),
        school_knacks=["double_attack", "iaijutsu", "lunge"],
        techniques={
            1: "Roll one extra die on initiative, parry, and wound checks.",
            2: "You get a free raise on parry rolls.",
            3: (
                "After a successful or unsuccessful parry, your action dice are decreased by X, where X is your attack skill.  Action dice are considered to have been held since their newly lowered value, which may be a negative number."
            ),
            4: (
                "Raise your current and maximum Air by 1.  Raising your Air now costs 5 fewer XP.  Your highest action die is set to 1 at the beginning of each combat round."
            ),
            5: (
                "After you successfully parry, you may add X to a future wound "
                "check this combat after seeing your roll, where X is the amount "
                "by which your parry roll exceeded its TN."
            ),
        },
    ),

    School(
        id="yogo_warden",
        name="Yogo Warden",
        school_ring=Ring.EARTH.value,
        category="bushi",
        special_ability=(
            "Gain a temporary void point every time you take a serious wound."
        ),
        school_knacks=["double_attack", "iaijutsu", "feint"],
        techniques={
            1: "Roll one extra die on attack, damage, and wound checks.",
            2: "You get a free raise on wound checks.",
            3: (
                "Whenever you spend a void point, reduce your current light "
                "wound total by 2X, where X is your attack skill."
            ),
            4: (
                "Raise your current and maximum Earth by 1.  Raising your Earth now costs 5 fewer XP.  You get an extra free raise for each void point you spend on wound checks."
            ),
            5: "TBD",
        },
    ),

    School(
        id="mantis_wave_treader",
        name="Mantis Wave-Treader",
        school_ring="Any",
        category="bushi",
        special_ability=(
            "Each phase you select an \"offensive\" or \"defensive\" posture.  While fighting with an offensive posture, you get a free raise on attack and damage rolls, and while fighting in a defensive posture you get a free raise on wound checks and your TN to be hit is increased by 5."
        ),
        school_knacks=["athletics", "iaijutsu", "worldliness"],
        techniques={
            1: "Roll one extra die on initiative, athletics, and wound checks.",
            2: "You get a free raise on any one type of roll.",
            3: (
                "After making an attack roll during a phase in which you have chosen an offensive posture, you may spend one action die from any phase to give yourself +X to attack and damage rolls for the rest of the round, where X is your attack skill.  After seeing the result of an attack roll made against you while fighting with a defensive posture, you may spend one action die from any phase to increase your wound checks and TN to be hit by X for the remainder of the round, where X is your attack skill."
            ),
            4: (
                "Raise your current and maximum School Ring by 1.  Raising your School Ring now costs 5 fewer XP.  Begin each combat round with an athletics action die set to 1, which may only be spent on movement, athletics actions, or your 3rd Dan technique."
            ),
            5: (
                "For each phase in which you declare an offensive posture, you gain +1 to attack and damage rolls for the remainder of the round.  For each phase in which you choose a defensive posture, you gain +1 to your wound checks and your TN to be hit for the remainder of the round."
            ),
        },
    ),

    School(
        id="kitsune_warden",
        name="Kitsune Warden",
        school_ring="any non-Void",
        category="bushi",
        special_ability=(
            "Once per target per combat round or conversation, you may "
            "substitute your School Ring in place of the usual ring when "
            "making a roll involving that target."
        ),
        school_knacks=["absorb_void", "commune", "iaijutsu"],
        techniques={
            1: "Roll one extra die on any three types of rolls.",
            2: "You get a free raise on any one type of roll.",
            3: (
                "Each adventure you get 2X free raises, where X is your precepts skill, which may be spent after seeing your roll on attack, wound checks, and any three skills.  You may not spend more than X of these free raises on a single roll.  You may also perform priest rituals at the cost of one free raise per ritual."
            ),
            4: (
                "Raise your current and maximum School Ring by 1.  Raising your School Ring now costs 5 fewer XP.  When you would roll fewer than 10 dice on athletics actions (i.e. when you roll (2 * Ring)k(Ring) for physical actions), roll 10 dice instead."
            ),
            5: (
                "Select a spell from the shugenja spell list from your School Ring's element.  Gain a modified version of that spell."
            ),
        },
    ),

    # =================== COUNTERATTACK SCHOOLS ====================

    School(
        id="daidoji_yojimbo",
        name="Daidoji Yojimbo",
        school_ring=Ring.WATER.value,
        category="counterattack",
        special_ability=(
            "You may counterattack as an interrupt action by spending only one action die, but if you do so then your target gets a free raise on their wound check if you hit.  You may counterattack for other characters at no penalty."
        ),
        school_knacks=["counterattack", "double_attack", "iaijutsu"],
        techniques={
            1: "Roll one extra die on attack, counterattack, and wound checks.",
            2: "You get a free raise on counterattack rolls.",
            3: (
                "When you counterattack, add X free raises to the wound check "
                "from the original attack, where X is your attack skill."
            ),
            4: (
                "Raise your current and maximum Water by 1.  Raising your Water now costs 5 fewer XP.  You may choose to take the damage from a hit dealt to an adjacent character before damage has been rolled."
            ),
            5: (
                "After you or a character for whom you've counterattacked makes a wound check, lower the TN to hit the attacker the next time they are attacked by the amount by which the wound check exceeded the damage roll.  This can lower the TN to a negative number."
            ),
        },
    ),

    School(
        id="shiba_bushi",
        name="Shiba Bushi",
        school_ring=Ring.AIR.value,
        category="counterattack",
        special_ability=(
            "You may parry as an interrupt action by spending your lowest action die, and you may parry attacks directed at other characters with no penalty."
        ),
        school_knacks=["counterattack", "double_attack", "iaijutsu"],
        techniques={
            1: "Roll one extra die on double attack, parry, and wound checks.",
            2: "You get a free raise on parry rolls.",
            3: (
                "Your successful or unsuccessful parry rolls deal (2X)k1 damage, where X is your attack skill.  You don't roll extra damage dice from your Fire or from exceeding the TN."
            ),
            4: (
                "Raise your current and maximum Air by 1.  Raising your Air now costs 5 fewer XP.  You roll an extra 3k1 on wound checks."
            ),
            5: (
                "After you successfully parry, the TN to hit the parried attacker on the next attack directed at them this combat is lowered by the amount by which your parry roll exceeded its TN.  This can lower the TN to a negative number."
            ),
        },
    ),

    # ===================== DUELIST SCHOOLS ========================

    School(
        id="isawa_duelist",
        name="Isawa Duelist",
        school_ring=Ring.WATER.value,
        category="duelist",
        special_ability=(
            "You add your Water instead of Fire to your rolled damage dice."
        ),
        school_knacks=["double_attack", "iaijutsu", "lunge"],
        techniques={
            1: "Roll one extra die on double attack, lunge, and wound checks.",
            2: "You get a free raise on wound checks.",
            3: (
                "After you make any type of attack roll, you may lower your TN to be hit by 5 for the next time that you are attacked this round to get a bonus of 3X on your attack roll, where X is your attack skill.  If a successful or unsuccessful parry is made against your attack, you do not suffer the TN penalty."
            ),
            4: (
                "Raise your current and maximum Water by 1.  Raising your Water now costs 5 fewer XP.  Once per round, you may lunge as an interrupt action at the cost of one action die."
            ),
            5: (
                "After a successful wound check, you may add X to a future wound "
                "check this combat, where X is the amount by which the wound "
                "check exceeded the light wound total."
            ),
        },
    ),

    School(
        id="kakita_duelist",
        name="Kakita Duelist",
        school_ring=Ring.FIRE.value,
        category="duelist",
        special_ability=(
            "Your 10s on initiative rolls are considered to be in a special Phase 0.  You may use interrupt actions to attack using iaijutsu, and any Phase 0 attacks use iaijutsu."
        ),
        school_knacks=["double_attack", "iaijutsu", "lunge"],
        techniques={
            1: "Roll one extra die on double attack, iaijutsu, and initiative rolls.",
            2: "You get a free raise on iaijutsu rolls.",
            3: (
                "Your attacks of all types get a bonus of X for each phase before the target's next action occurs, where X is your attack skill.  If a target does not have an action remaining in this round, they are considered to act in phase 11.  You know the next action of all potential targets within striking range."
            ),
            4: (
                "Raise your current and maximum Fire by 1.  Raising your Fire now costs 5 fewer XP.  You get a free raise on damage rolls from any strike which used iaijutsu."
            ),
            5: (
                "At the beginning of phase 0 in each combat round, make a contested iaijutsu roll against an opponent.  If the opponent doesn't have iaijutsu, they may roll attack instead, and you get an extra free raise.  Make a damage roll against this opponent; if you won the contested roll then roll 1 extra damage die for every 5 by which your roll exceeded your opponent's, and if you lost then roll 1 fewer damage die for every 5 by which their roll exceeded yours."
            ),
        },
    ),

    # ====================== MONK SCHOOLS ==========================

    School(
        id="brotherhood_of_shinsei_monk",
        name="Brotherhood of Shinsei Monk",
        school_ring="any non-Void",
        category="monk",
        special_ability=(
            "You roll and keep one extra die for damage rolls from unarmed attacks."
        ),
        school_knacks=["conviction", "otherworldliness", "worldliness"],
        techniques={
            1: "Roll one extra die on attack, damage, and wound checks.",
            2: "You get a free raise on attack rolls.",
            3: (
                "Each adventure you get 2X free raises, where X is your precepts skill, which may be spent after seeing your roll on history, law, precepts, wound checks, and attack.  You may not spend more than X of these free raises on a single roll.  These free raises may also be spent on action dice at any time, lowering a single die by 5 phases."
            ),
            4: (
                "Raise your current and maximum School Ring by 1.  Raising your School Ring now costs 5 fewer XP.  Failed parry attempts do not lower your rolled damage dice."
            ),
            5: (
                "Once per round after you have been attacked but before damage is rolled, you may spend an action die from any phase to attack your attacker.  If your attack roll is at least as high as your attacker's then the attack against you is canceled; your attack continues and you hit/miss and roll damage as normal."
            ),
        },
    ),

    School(
        id="togashi_ise_zumi",
        name="Togashi Ise Zumi",
        school_ring=Ring.VOID.value,
        category="monk",
        special_ability=(
            "Roll either 1 or 3 extra action dice at the beginning of each combat round.  If you roll 1 die, it may only be spent on athletics actions; if you roll 3 dice, all of your action dice may only be spent on athletics actions."
        ),
        school_knacks=["athletics", "conviction", "dragon_tattoo"],
        techniques={
            1: "Roll one extra die on athletics, initiative, and wound checks.",
            2: "You get a free raise on athletics rolls.",
            3: (
                "Each day you get 4X free raises to spend after seeing your roll on athletics, where X is your precepts skill.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum Void by 1.  Raising your School Ring now costs 5 fewer XP.  You may reroll any contested roll once after seeing your roll, but you must keep the new roll even if it's lower than the original roll."
            ),
            5: "At any time, you may spend one void point to heal 2 serious wounds.",
        },
    ),

    # ============== INVESTIGATOR / SUPPORT SCHOOLS ================

    School(
        id="hiruma_scout",
        name="Hiruma Scout",
        school_ring=Ring.AIR.value,
        category="investigator",
        special_ability=(
            "The two allies fighting on your left and right have their TN to "
            "be hit raised by 5."
        ),
        school_knacks=["double_attack", "iaijutsu", "lunge"],
        techniques={
            1: "Roll one extra die on initiative, parry, and wound checks.",
            2: "You get a free raise on parry rolls.",
            3: (
                "After making a successful or unsuccessful parry, add 2X to your next attack roll for any type of attack and to the damage roll for that attack if it hits, where X is your attack skill.  After your successful or unsuccessful parry resolves, you may immediately lunge as an interrupt action at the cost of one action die without suffering the normal lunge penalty."
            ),
            4: (
                "Raise your current and maximum Air by 1.  Raising your Air now costs 5 fewer XP.  After rolling initiative, lower your action dice by 2, to a minimum of 1."
            ),
            5: (
                "After making a successful or unsuccessful parry roll, the "
                "attacker deals 10 fewer light wounds on their next 2 "
                "damage rolls."
            ),
        },
    ),

    School(
        id="kitsuki_magistrate",
        name="Kitsuki Magistrate",
        school_ring=Ring.WATER.value,
        category="investigator",
        special_ability=(
            "You use Water for interrogation rolls, and you add twice your Water to attack rolls."
        ),
        school_knacks=["discern_honor", "iaijutsu", "presence"],
        techniques={
            1: "Roll one extra die on investigation, interrogation, and wound checks.",
            2: "You get a free raise on interrogation rolls.",
            3: (
                "Each adventure you get 2X free raises, where X is your investigation skill, which may be spent after seeing your roll on interrogation, intimidation, law, underworld, attack, and wound checks.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum Water by 1.  Raising your Water now costs 5 fewer XP.  You automatically know the Void, parry, and phase of the next action of each character during combat, and you know the result of contested rolls made against you out of combat."
            ),
            5: (
                "Your presence is so overwhelming that the Air, Fire, and Water Rings of chosen characters are reduced by 1.  You may do this to any one character, or you may do it to multiple characters so long as the sum of their experience does not exceed your experience.  This does not work during the iaijutsu phase of a duel, and it does not stack with other Kitsuki Magistrates targeting the same character."
            ),
        },
    ),

    School(
        id="kuni_witch_hunter",
        name="Kuni Witch Hunter",
        school_ring=Ring.EARTH.value,
        category="investigator",
        special_ability=(
            "You may never become Tainted.  Roll an extra (X+1)k(X+1) on wound checks, where X is the Shadowlands Taint of the attacker (rounded down to the nearest whole number)."
        ),
        school_knacks=["detect_taint", "iaijutsu", "presence"],
        techniques={
            1: "Roll one extra die on damage, interrogation, and wound checks.",
            2: "You get a free raise on interrogation rolls.",
            3: (
                "Each adventure you get 2X free raises, where X is your investigation skill, which may be spent after seeing your roll on interrogation, intimidation, law, underworld, attack, and wound checks.  You may also spend these free raises after seeing your roll on damage rolls against targets with the Shadowlands Taint.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum Earth by 1.  Raising your Earth now costs 5 fewer XP.  Roll an extra action die in combat, which may not be used to attack targets without the Shadowlands Taint."
            ),
            5: (
                "After you take light wounds and resolve your wound check, you may choose to inflict that number of light wounds on the attacker who dealt them and take half that amount yourself.  If the attacker has the Shadowlands Taint, then you may also use an attack in the current phase to add to that damage."
            ),
        },
    ),

    # ================ COURT & MERCHANT SCHOOLS ====================

    School(
        id="courtier",
        name="Courtier",
        school_ring=Ring.AIR.value,
        category="court",
        special_ability="Add your Air to attack and damage rolls.",
        school_knacks=["discern_honor", "oppose_social", "worldliness"],
        techniques={
            1: "Roll one extra die on tact, manipulation, and wound checks.",
            2: "You get a free raise on manipulation rolls.",
            3: (
                "Each adventure you get 2X free raises, where X is your tact skill, which may be spent after seeing your roll on heraldry, manipulation, sincerity, tact, attack, and wound checks.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum Air by 1.  Raising your Air now costs 5 fewer XP.  Once per target per conversation or fight, you get a temporary void point after a successful attack or manipulation roll."
            ),
            5: (
                "Add your Air to TN and contested rolls.  This stacks with your Special Ability for attack rolls."
            ),
        },
    ),

    School(
        id="doji_artisan",
        name="Doji Artisan",
        school_ring="Air or Water",
        category="court",
        special_ability=(
            "You may spend a void point to counterattack as an interrupt action at the cost of one action die; this void point still gives your counterattack +1k1.  Your counterattack rolls receive a bonus equal to the attacker's roll divided by 5 (rounded down)."
        ),
        school_knacks=["counterattack", "oppose_social", "worldliness"],
        techniques={
            1: "Roll one extra die on counterattack, manipulation, and wound checks.",
            2: "You get a free raise on manipulation rolls.",
            3: (
                "Each adventure you get 2X free raises, where X is your culture skill, which may be spent after seeing your roll on bragging, culture, heraldry, manipulation, counterattack, and wound checks.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum School Ring by 1.  Raising your School Ring now costs 5 fewer XP.  When attacking a target who has not attacked you this round, or counterattacking a target who is attacking you for the first time this round, you receive a bonus equal to the current phase."
            ),
            5: (
                "Add (X-10) / 5 to TN and contested rolls, where X is the TN or your opponent's roll."
            ),
        },
    ),

    School(
        id="ide_diplomat",
        name="Ide Diplomat",
        school_ring="any non-Void",
        category="court",
        special_ability=(
            "After a feint which met its TN, lower the TN of the target by 10 "
            "the next time they are attacked, even if the feint was parried."
        ),
        school_knacks=["double_attack", "feint", "worldliness"],
        techniques={
            1: "Roll one extra die on precepts and any two types of rolls.",
            2: "You get a free raise on any one type of roll.",
            3: (
                "After seeing the result of any TN or contested skill roll, you may spend a void point to subtract Xk1 from the roll, where X is your tact skill.  You know the result of TN and contested rolls except sincerity and interrogation."
            ),
            4: (
                "Raise your current and maximum School Ring by 1.  Raising your School Ring now costs 5 fewer XP.  You regain an extra void point every night."
            ),
            5: (
                "Gain a temporary void point whenever you spend a void point "
                "that was not gained from this technique."
            ),
        },
    ),

    School(
        id="merchant",
        name="Merchant",
        school_ring=Ring.WATER.value,
        category="court",
        special_ability=(
            "You may spend void points after seeing your initial roll."
        ),
        school_knacks=["discern_honor", "oppose_knowledge", "worldliness"],
        techniques={
            1: "Roll one extra die on interrogation, sincerity, and wound checks.",
            2: "You get a free raise on interrogation rolls.",
            3: (
                "Each adventure you get 2X free raises, where X is your sincerity skill, which may be spent after seeing your roll on commerce, heraldry, interrogation, sincerity, attack, and wound checks.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum Water by 1.  Raising your Water now costs 5 fewer XP.  Your Rank is considered 5.0 higher for the purpose of calculating your stipend."
            ),
            5: (
                "After making any non-initiative roll, you may reroll some of the dice so long as the dice being rerolled add up to at least 5\\*(X-1) where X is the number of dice being rerolled.  You may only do this once per roll.  As per your Special Ability, you may spend void points before and/or after this reroll."
            ),
        },
    ),

    School(
        id="suzume_overseer",
        name="Suzume Overseer",
        school_ring=Ring.WATER.value,
        category="court",
        # The Suzume family of the Sparrow clan is drawn from Crane clan
        # Doji Artisans and merchants - their school techniques are literally
        # those other schools' techniques applied without claim.
        special_ability=(
            "You may spend void points after you see the results of your "
            "initial roll."
        ),
        school_knacks=["oppose_social", "pontificate", "worldliness"],
        techniques={
            1: "Roll one extra die on precepts, commerce, and wound checks.",
            2: "You get a free raise on any one type of roll.",
            3: (
                "Each adventure you get 2X free raises, where X is your precepts skill, which may be spent after seeing your roll on commerce, heraldry, sincerity, tact, attack, and wound checks.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum Water by 1.  Raising your School Ring now costs 5 fewer XP.  Your skill is considered 2 higher for the purpose of computing free raises for any contested roll you did not initiate."
            ),
            5: (
                "When making any TN or contested roll, you receive a bonus equal to (X-10) / 5 where X is the TN or result of your opponent's contested roll."
            ),
        },
    ),

    School(
        id="shosuro_actor",
        name="Shosuro Actor",
        school_ring=Ring.AIR.value,
        category="court",
        special_ability=(
            "Roll extra dice equal to your acting on attack, parry, and wound checks."
        ),
        school_knacks=["athletics", "discern_honor", "pontificate"],
        techniques={
            1: "Roll one extra die on attack, sincerity, and wound checks.",
            2: "You get a free raise on acting, sincerity, and sneaking rolls.",
            3: (
                "Each adventure you get 2X free raises, where X is your sincerity skill, which may be spent after seeing your roll on acting, heraldry, sincerity, sneaking, attack, and wound checks.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum Air by 1.  Raising your Air now costs 5 fewer XP.  You are always considered to have spent an action die on movement, and you may move between opponents once per round without generating provoked attacks against you."
            ),
            5: (
                "Add your lowest three dice to non-initiative rolls.  (Some dice may be counted twice.)"
            ),
        },
    ),

    # =============== ARTISAN / KNOWLEDGE SCHOOLS ===================

    School(
        id="ikoma_bard",
        name="Ikoma Bard",
        school_ring="any non-Void",
        category="artisan",
        special_ability=(
            "Once per round before making an attack roll against a target, you may force the target to spend their next available action die to attempt to parry your attack.  The target does not get a free raise for pre-declaring the parry."
        ),
        school_knacks=["discern_honor", "oppose_knowledge", "oppose_social"],
        techniques={
            1: "Roll one extra die on attack, bragging, and wound checks.",
            2: "You get a free raise on attack rolls.",
            3: (
                "Each adventure you get 2X free raises, where X is your bragging skill, which may be spent after seeing your roll on bragging, culture, heraldry, intimidation, attack, and wound checks.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum School Ring by 1.  Raising your School Ring now costs 5 fewer XP.  When making a damage roll for an unparried attack for which you are not keeping extra damage dice, you always roll 10 dice."
            ),
            5: (
                "Once per conversation or combat round, you can apply an oppose knack or your Special ability an additional time.  You may use your Special Ability after seeing the result of any type of attack roll made against you before damage is rolled, which cancels the attack and uses the attack roll as the parry roll used to defend against your attack."
            ),
        },
    ),

    # ================== SPELLCASTER SCHOOLS =======================

    School(
        id="isawa_ishi",
        name="Isawa Ishi",
        school_ring=Ring.VOID.value,
        category="spellcaster",
        special_ability=(
            "Your maximum number of void points is equal to your highest Ring plus your school rank.  After a full night's rest, your Absorb Void school knack resets to full usage and you regain spent void points equal to your lowest Ring.  A partial night's rest restores 1 spent void point and 1 use of Absorb Void per 90 minutes of sleep, up to your normal per-night totals.  However, you may not spend more void points on a single roll than your lowest Ring minus 1."
        ),
        school_knacks=["absorb_void", "kharmic_spin", "otherworldliness"],
        techniques={
            1: "Roll one extra die on precepts and any two types of rolls.",
            2: "You get a free raise on rolls for any one skill.",
            3: (
                "After another character makes a roll for which void points may be spent, you may spend one void point to roll Xk1 and add the result to their total, where X is your precepts skill.  You may only do this once per roll."
            ),
            4: (
                "Raise your current and maximum Void by 1.  Raising your Void now costs 5 fewer XP.  Characters opposing you in contested rolls may not spend void points.  If someone is opposing both you and someone else, they may spend void points, but the bonus will only count against other characters opposing them."
            ),
            5: (
                "You may completely negate another character's school or profession for the remainder of a conversation or fight.  Against characters with a school, you must spend void points equal to twice their school rank.  Against characters with no school, you must spend void points equal to their experience divided by 50 (rounded down).  This is instantaneous and does not require spending an action."
            ),
        },
    ),

    School(
        id="priest",
        name="Priest",
        school_ring="any non-Void",
        category="spellcaster",
        special_ability=(
            "You have all 10 rituals listed under the Priest profession."
        ),
        school_knacks=["conviction", "otherworldliness", "pontificate"],
        techniques={
            1: (
                "Roll one extra die on precepts, any one skill, and any one "
                "type of combat roll."
            ),
            2: (
                "You and your allies get a free raise on rolls for which you receive an Honor bonus (bragging, precepts, and open sincerity)."
            ),
            3: (
                "Roll X dice at the beginning of combat, where X is your precepts skill.  You may swap any of these dice for any rolled die on any attack, parry, wound check, or damage roll.  You may swap any of these dice for any lower die on any of those types of rolls made by any ally."
            ),
            4: (
                "Raise your current and maximum School Ring by 1.  Raising your School Ring now costs 5 fewer XP.  You and your allies get a free raise on contested rolls for which your opponent has an equal or higher skill rank."
            ),
            5: (
                "You may spend the points from your conviction knack on your allies' rolls, and your conviction points refresh after each conversation and combat round."
            ),
        },
    ),

    School(
        id="shugenja",
        name="Shugenja",
        school_ring="any non-Void",
        category="spellcaster",
        special_ability=(
            "Your maximum number of void points is equal to your highest Ring plus your school rank.  You regain a number of void points equal to your lowest Ring after a full night's rest, and one void point per 2 hours for a partial night.  However, you may not spend more void points on any one roll than your lowest Ring minus 1."
        ),
        school_knacks=["commune", "pontificate", "spellcasting"],
        techniques={
            1: (
                "Roll one extra die on precepts and when rolling commune or spellcasting with your School Ring."
            ),
            2: (
                "You get a free raise on precepts and when rolling commune or spellcasting with your School Ring."
            ),
            3: (
                "Each adventure you get 2X free raises, where X is your precepts skill, which may be spent after seeing your roll on bragging, intimidation, precepts, tact, wound checks, and when rolling commune or spellcasting with your School Ring.  You may not spend more than X of these free raises on a single roll."
            ),
            4: (
                "Raise your current and maximum School Ring by 1.  Raising your School Ring now costs 5 fewer XP.  You may cast one spell per round as an interrupt action."
            ),
            5: (
                "Your non-Void Rings are considered 1 higher when rolling commune and spellcasting."
            ),
        },
    ),
]

SCHOOLS: Dict[str, School] = {s.id: s for s in _SCHOOLS_LIST}


# Knacks whose catalog ring is "varies" in the abstract but is pinned to the
# character's School Ring in practice. Commune is rolled with the Ring of the
# element of the spirits questioned; a character who has it as a school knack
# is trained to commune with the kami of their own school element, so their
# commune rolls always use their School Ring (GM ruling, 2026-08-08).
# Spellcasting deliberately stays "varies": a shugenja casts spells drawn from
# several elements, so its ring is per-spell rather than per-character.
SCHOOL_RING_KNACK_IDS: frozenset = frozenset({"commune"})


def effective_knack_ring(
    knack_id: str, school_id: str, school_ring_choice: str = ""
) -> Optional[str]:
    """Return the Ring one character actually rolls a knack with.

    For most knacks this is just the catalog value (a fixed Ring, ``"varies"``,
    or ``None`` for passive knacks). For the school-ring-pinned knacks in
    ``SCHOOL_RING_KNACK_IDS`` it resolves to the character's School Ring, i.e.
    ``school_ring_choice`` (which the editor fills in for fixed-ring schools
    too). Falls back to the catalog value when the pinning can't be resolved:
    unknown school, knack not native to it, or no School Ring recorded yet on
    a draft.
    """
    knack = SCHOOL_KNACKS.get(knack_id)
    catalog_ring = knack.ring if knack is not None else None
    if knack_id not in SCHOOL_RING_KNACK_IDS:
        return catalog_ring
    school = SCHOOLS.get(school_id)
    if school is None or knack_id not in school.school_knacks:
        return catalog_ring
    choice = (school_ring_choice or "").strip()
    if choice in RING_NAMES:
        return choice
    return catalog_ring


# ---------------------------------------------------------------------------
# ADVANTAGES
# ---------------------------------------------------------------------------

_ADVANTAGES_LIST: List[Advantage] = [
    Advantage("charming", "Charming", 2,
              "You get a free raise on etiquette and culture rolls."),
    Advantage("discerning", "Discerning", 5,
              "You get a free raise on interrogation rolls and 2 free raises on investigation rolls."),
    Advantage("fierce", "Fierce", 2,
              "You get a free raise on bragging and intimidation rolls."),
    Advantage("genealogist", "Genealogist", 2,
              "You get 2 free raises on heraldry rolls."),
    Advantage("good_reputation", "Good Reputation", 3,
              "Your Recognition is considered 1.0 higher for the purposes of being recognized, "
              "and your Rank is considered to be 2.0 higher when dealing with anyone who knows your reputation."),
    Advantage("great_destiny", "Great Destiny", 8,
              "It takes one additional serious wound to kill you."),
    Advantage("higher_purpose", "Higher Purpose", 2,
              "You are devoted to some noble cause, and you get a free raise on any roll made "
              "to advocate a position which furthers this cause."),
    Advantage("imperial_favor", "Imperial Favor", 2,
              "Your Rank and Recognition are considered to be 3.0 higher when dealing with anyone "
              "from an Imperial family, and are considered 1.0 higher when dealing with anyone else "
              "serving in Imperial posts."),
    Advantage("kind_eye", "Kind Eye", 3,
              "You get 4 free raises on tact and open sincerity rolls when talking to peasant characters "
              "such as servants who are often treated badly by samurai."),
    Advantage("lucky", "Lucky", 5,
              "You may re-roll any roll once per adventure."),
    Advantage("quick_healer", "Quick Healer", 3,
              "You heal two serious wounds instead of one the first night after being wounded."),
    Advantage("specialization", "Specialization", 2,
              "You get 2 free raises to a chosen subset of a skill, to be discussed with the GM. "
              "This may be taken multiple times."),
    Advantage("strength_of_the_earth", "Strength of the Earth", 8,
              "You get a free raise on wound checks."),
    Advantage("tactician", "Tactician", 2,
              "You get a free raise on strategy and history rolls."),
    Advantage("virtue", "Virtue", 3,
              "You have cultivated a particular virtue, such as courage or loyalty. When someone uses "
              "the discern Honor knack on you, instead of adding 0.5 × (1k1 − 5) they add the absolute "
              "value of that."),
    Advantage("wealthy", "Wealthy", 2,
              "Disabled for Wasp Campaign - all characters are considered 4th rank for stipend "
              "(16 koku/year). Take Household Wealth instead. "
              "Normal rules: Your Rank is considered to be 3.0 higher when calculating your stipend."),
    Advantage("worldly", "Worldly", 4,
              "You get a free raise on commerce and underworld rolls."),
]

ADVANTAGES: Dict[str, Advantage] = {a.id: a for a in _ADVANTAGES_LIST}


# ---------------------------------------------------------------------------
# DISADVANTAGES
# ---------------------------------------------------------------------------

_DISADVANTAGES_LIST: List[Disadvantage] = [
    Disadvantage("bad_reputation", "Bad Reputation", 3,
                 "Your Recognition is considered 1.0 higher for the purposes of being recognized, "
                 "but your Rank is considered 1.5 lower to anyone who knows about this reputation."),
    Disadvantage("contrary", "Contrary", 5,
                 "You cannot remain a neutral third party in any disagreement; you must actively take a side."),
    Disadvantage("dark_secret", "Dark Secret", 6,
                 "You have done something in the past which is considered disgraceful, and one of the PCs "
                 "and a small number of NPCs (chosen by the GM) know about it. Characters who know your "
                 "secret treat you as if your Rank and Recognition were 6.0 lower."),
    Disadvantage("discordant", "Discordant", 12,
                 "You are spiritually unbalanced in a way that affects the harmony of the five elements. "
                 "Because of this, you may not spend void points on skills."),
    Disadvantage("driven", "Driven", 5,
                 "You have some ultimate goal which you want to achieve so badly that you'll disregard "
                 "the adventure goal in order to pursue it."),
    Disadvantage("emotional", "Emotional", 3,
                 "You do not exhibit the emotional reserve appropriate to a samurai. Instead, you are very "
                 "quick to let your emotions show, which will make some people uncomfortable. NPCs will tend "
                 "to not address your character directly and instead talk to other PCs in conversations."),
    Disadvantage("humble", "Humble", 2,
                 "Bragging rolls about your accomplishments are unaffected by this disadvantage, as are "
                 "the Rank and Recognition bonuses you receive for them. However, while you may speak well "
                 "of your accomplishments, you are self-deprecating about your skills and talents. Rokugan "
                 "considers humility a vice, or at least an unfortunate eccentricity, so this will be "
                 "frowned upon by many."),
    Disadvantage("jealousy", "Jealousy", 3,
                 "You have some skill by which you measure yourself against everyone else. You must "
                 "constantly size up everyone you meet to determine roughly how they fare compared to you "
                 "at this skill."),
    Disadvantage("long_temper", "Long Temper", 5,
                 "You hold grudges over perceived insults, especially over matters of honor. Although you "
                 "need not react immediately, you will not forget the insult and will burn with the need "
                 "to extract payback."),
    Disadvantage("meddler", "Meddler", 2,
                 "You want to know everything that's going on and investigate every interesting event "
                 "around. Any intriguing goings on simply have to be looked into, no matter how sensitive "
                 "the issue."),
    Disadvantage("permanent_wound", "Permanent Wound", 12,
                 "It takes one fewer serious wound to kill you. You may not take the Great Destiny advantage."),
    Disadvantage("poor", "Poor", 4,
                 "Disabled for Wasp Campaign - all characters are considered 4th rank for stipend "
                 "(16 koku/year). Normal rules: Divide your Rank in half for the purpose of calculating "
                 "your stipend."),
    Disadvantage("proud", "Proud", 2,
                 "You are a shameless self-promoter who will never be self-deprecating or play down "
                 "accomplishments. You will never directly apologize or admit a mistake even when actually "
                 "at fault."),
    Disadvantage("slow_healer", "Slow Healer", 3,
                 "You do not heal the first night after being wounded, but heal normally after that."),
    Disadvantage("short_temper", "Short Temper", 8,
                 "You are easily insulted and must react immediately against perceived slights, "
                 "particularly when they are related to matters of honor."),
    Disadvantage("thoughtless", "Thoughtless", 5,
                 "You don't think before you speak, and sometimes you cross lines you didn't see. "
                 "People have 4 free raises when using Manipulation on you, and 2 free raises when "
                 "rolling Manipulation against anyone on your side of an argument."),
    Disadvantage("transparent", "Transparent", 12,
                 "You are always considered to have rolled a 5 on sincerity rolls when lying or "
                 "otherwise concealing information."),
    Disadvantage("unconventional", "Unconventional", 4,
                 "You have a slightly unusual way of approaching some aspect of bushido which can "
                 "sometimes make you seem less honorable than you are at first. Whenever someone uses the "
                 "discern Honor knack on you, instead of adding 0.5 × (1k1 − 5) to your honor, the GM "
                 "subtracts the absolute value of that number."),
    Disadvantage("unkempt", "Unkempt", 4,
                 "You are less diligent about cleanliness and grooming than is considered proper. As a "
                 "result, some characters will view you as uncivilized or undisciplined, and you get a "
                 "-10 penalty to all culture rolls."),
    Disadvantage("unlucky", "Unlucky", 8,
                 "Once per adventure, the GM may apply a -5 penalty to any non-initiative roll."),
    Disadvantage("vain", "Vain", 2,
                 "You clearly care a great deal about your appearance, which to some is unseemly and unmanly."),
    Disadvantage("withdrawn", "Withdrawn", 4,
                 "You are very reserved and only speak when you feel you have something to say, and even "
                 "then you express it as succinctly as possible without giving much regard to social niceties. "
                 "As a result, your etiquette and open sincerity rolls are never considered to be higher than 15."),
]

DISADVANTAGES: Dict[str, Disadvantage] = {d.id: d for d in _DISADVANTAGES_LIST}


# ---------------------------------------------------------------------------
# SPELLS
# ---------------------------------------------------------------------------

_SPELLS_LIST: List[Spell] = [
    # Air spells
    Spell("stifling_wind", "Stifling Wind", Ring.AIR, 3,
          "A blast of air that hampers movement and disrupts concentration."),
    Spell("wind_borne_speed", "Wind-Borne Speed", Ring.AIR, 4,
          "The winds carry you with supernatural swiftness."),
    Spell("gift_of_the_wind_spirits", "Gift of the Wind Spirits", Ring.AIR, 5,
          "The wind spirits grant a powerful boon of their choosing."),

    # Earth spells
    Spell("jade_strike", "Jade Strike", Ring.EARTH, 3,
          "A bolt of pure jade energy effective against Tainted creatures."),
    Spell("earths_protection", "Earth's Protection", Ring.EARTH, 4,
          "The earth rises to shield you from harm."),
    Spell("path_of_the_zokujin", "Path of the Zokujin", Ring.EARTH, 5,
          "Channel the ancient power of the zokujin to reshape stone and earth."),

    # Fire spells
    Spell("the_fires_from_within", "The Fires From Within", Ring.FIRE, 3,
          "Channel inner fire into a damaging blast of flame."),
    Spell("the_fires_that_cleanse", "The Fires That Cleanse", Ring.FIRE, 4,
          "Purifying flames that burn away corruption and impurity."),
    Spell("foxfire", "Foxfire", Ring.FIRE, 5,
          "Conjure elusive spirit-flames with mystical properties."),

    # Water spells
    Spell("path_to_inner_peace", "Path to Inner Peace", Ring.WATER, 3,
          "Soothing waters that heal wounds and calm the spirit."),
    Spell("kamis_strength", "Kami's Strength", Ring.WATER, 4,
          "The water kami bolster your physical capabilities."),
    Spell("reflecting_pool", "Reflecting Pool", Ring.WATER, 5,
          "Peer through water to observe distant places or hidden truths."),
]

SPELLS: Dict[str, Spell] = {s.id: s for s in _SPELLS_LIST}

# Convenience: spells grouped by element
SPELLS_BY_ELEMENT: Dict[Ring, List[Spell]] = {}
for _spell in _SPELLS_LIST:
    SPELLS_BY_ELEMENT.setdefault(_spell.element, []).append(_spell)


# ---------------------------------------------------------------------------
# SCHOOL CATEGORIES (for UI grouping)
# ---------------------------------------------------------------------------

SCHOOL_CATEGORIES = {
    "bushi": "Bushi",
    "counterattack": "Counterattack",
    "duelist": "Duelist",
    "monk": "Monk",
    "investigator": "Investigator / Support",
    "court": "Court & Merchant",
    "artisan": "Artisan / Knowledge",
    "spellcaster": "Spellcaster",
}

SCHOOLS_BY_CATEGORY: Dict[str, List[School]] = {}
for _school in _SCHOOLS_LIST:
    SCHOOLS_BY_CATEGORY.setdefault(_school.category, []).append(_school)


# ---------------------------------------------------------------------------
# HELPER: Character defaults & XP calculations
# ---------------------------------------------------------------------------

def starting_rings(school_ring: str) -> Dict[str, int]:
    """Return the initial ring values for a character with the given school ring.

    The school ring starts at 3; all others start at 2.
    For schools with 'any non-Void' or 'Air or Water', the caller must
    resolve the choice before calling this function -- pass the chosen ring.
    """
    rings = {r.value: RING_DEFAULT for r in Ring}
    if school_ring in rings:
        rings[school_ring] = RING_SCHOOL_DEFAULT
    return rings


def ring_max(ring_name: str, school_ring: str, dan: int = 0) -> int:
    """Maximum value for a ring.

    Every ring caps at 5, except the character's school ring once they
    reach 4th Dan: from 4th Dan onwards the school ring can be raised
    to 6. The cap never exceeds 6 - there is no further bonus at
    higher Dan levels.
    """
    if ring_name == school_ring and dan >= 4:
        return RING_MAX_SCHOOL
    return RING_MAX_NORMAL


def void_points_max(rings: Dict[str, int]) -> int:
    """Standard void point maximum = lowest ring value."""
    return min(rings.values())


def void_points_max_shugenja(rings: Dict[str, int], school_rank: int) -> int:
    """Void point max for Shugenja / Isawa Ishi = highest ring + school rank."""
    return max(rings.values()) + school_rank


def void_regen_per_night(rings: Dict[str, int]) -> int:
    """Standard: regain 1 per 8 hours."""
    return 1


def void_regen_per_night_shugenja(rings: Dict[str, int]) -> int:
    """Shugenja / Isawa Ishi: regain lowest Ring per night."""
    return min(rings.values())


def void_spend_cap_shugenja(rings: Dict[str, int]) -> int:
    """Shugenja / Isawa Ishi: may not spend more than (lowest Ring - 1) per roll."""
    return min(rings.values()) - 1


def honor_raise_cost(current: float, target: float) -> int:
    """XP cost to raise Honor from *current* to *target* (in 0.5 increments)."""
    steps = int((target - current) / 0.5)
    return steps * HONOR_COST_PER_HALF


def rank_raise_cost(current: float, target: float) -> int:
    """XP cost to raise Rank from *current* to *target* (in 0.5 increments)."""
    steps = int((target - current) / 0.5)
    return steps * RANK_COST_PER_HALF


def recognition_raise_cost(current: float, target: float) -> int:
    """XP cost to raise Recognition from *current* to *target* (1.0 increments)."""
    steps = int(target - current)
    return steps * RECOGNITION_COST_PER_ONE


def starting_recognition(rank: float, halved: bool = False) -> float:
    """Starting Recognition equals Rank, or half Rank for 3 XP."""
    if halved:
        return rank / 2.0
    return rank


def max_recognition(rank: float) -> float:
    """Recognition can go up to 150% of Rank, rounded down to the nearest 0.5."""
    import math
    return math.floor(rank * RECOGNITION_MAX_FACTOR * 2) / 2


# ---------------------------------------------------------------------------
# DAN / SCHOOL RANK helpers
# ---------------------------------------------------------------------------

# School rank (dan) is typically 1-5, determined by total XP spent.
# The thresholds are campaign-dependent but commonly:
DAN_XP_THRESHOLDS: Dict[int, int] = {
    1: 0,
    2: 50,
    3: 100,
    4: 175,
    5: 250,
}


def dan_for_xp(total_xp_spent: int) -> int:
    """Return the school rank (dan) for the given total XP spent."""
    dan = 1
    for level, threshold in sorted(DAN_XP_THRESHOLDS.items()):
        if total_xp_spent >= threshold:
            dan = level
    return dan


# ---------------------------------------------------------------------------
# SCHOOL TECHNIQUE BONUSES (structured data for 1st/2nd/3rd Dan)
# ---------------------------------------------------------------------------
#
# Keys:
#   first_dan_extra_die  – list of roll-type IDs that gain +1 rolled die
#   second_dan_free_raise – single roll-type ID that gains a free raise
#   third_dan            – present ONLY when the 3rd Dan follows the standard
#                          "Gain 2X free raises per adventure" pattern
#       source_skill   – skill whose rank = X
#       applicable_to  – list of skill / roll-type IDs the raises apply to
#       formula        – always "2X"
#       max_per_roll   – always "X"
#
# Roll-type IDs for combat: attack, parry, wound_check, damage, initiative,
#   counterattack, double_attack, iaijutsu, lunge, athletics
# Skill IDs match the SKILLS dict (e.g. tact, manipulation, sincerity …).
# Schools whose 1st/2nd Dan say "chosen" or are otherwise non-standard
# use None for the relevant field.

SCHOOL_TECHNIQUE_BONUSES: Dict[str, dict] = {
    # ======================== BUSHI SCHOOLS ========================
    "akodo_bushi": {
        "first_dan_extra_die": ["attack", "double_attack", "wound_check"],
        "second_dan_free_raise": "wound_check",
        # 3rd Dan: non-standard (excess from wound checks → attack bonus)
    },
    "bayushi_bushi": {
        "first_dan_extra_die": ["iaijutsu", "double_attack", "wound_check"],
        "second_dan_free_raise": "double_attack",
        # 3rd Dan: non-standard (feints deal damage)
    },
    "hida_bushi": {
        "first_dan_extra_die": ["attack", "counterattack", "wound_check"],
        "second_dan_free_raise": "counterattack",
        # 3rd Dan: non-standard (reroll dice on counterattacks/attacks)
    },
    "mirumoto_bushi": {
        "first_dan_extra_die": ["parry", "double_attack", "wound_check"],
        "second_dan_free_raise": "parry",
        # 3rd Dan: non-standard (gain points to decrease action phases)
    },
    "matsu_bushi": {
        "first_dan_extra_die": ["double_attack", "iaijutsu", "wound_check"],
        "second_dan_free_raise": "iaijutsu",
        # 3rd Dan: non-standard (spend void to add to wound check)
    },
    "otaku_bushi": {
        "first_dan_extra_die": ["iaijutsu", "lunge", "wound_check"],
        "second_dan_free_raise": "wound_check",
        # 3rd Dan: non-standard (increase attacker's next action dice)
    },
    "shinjo_bushi": {
        "first_dan_extra_die": ["initiative", "parry", "wound_check"],
        "second_dan_free_raise": "parry",
        # 3rd Dan: non-standard (decrease action dice after parry)
    },
    "yogo_warden": {
        "first_dan_extra_die": ["attack", "damage", "wound_check"],
        "second_dan_free_raise": "wound_check",
        # 3rd Dan: non-standard (spend void to reduce light wounds)
    },
    "mantis_wave_treader": {
        "first_dan_extra_die": ["initiative", "athletics", "wound_check"],
        "second_dan_free_raise": None,  # flexible, player picks at Dan 2 (Phase 3)
        # 3rd Dan: non-standard (spend action die for per-round attack/damage or wc/TN bonus)
    },
    "kitsune_warden": {
        # 1st Dan: three player-chosen extra-dice picks
        # (technique_choices.first_dan_choices: List[str]).
        "first_dan_extra_die": None,
        # 2nd Dan: flexible free raise
        # (technique_choices.second_dan_choice).
        "second_dan_free_raise": None,
        # 3rd Dan: 2X precepts free raises per adventure, applicable to
        # attack + wound check + three player-chosen skills (stored at
        # technique_choices.third_dan_skill_choices). The picker excludes
        # iaijutsu; _annotate_third_dan also drops iaijutsu defensively if
        # it sneaks in via a crafted POST.
        "third_dan": {
            "source_skill": "precepts",
            "applicable_to": ["attack", "wound_check"],
            "applicable_to_choices_count": 3,
            "formula": "2X",
            "max_per_roll": "X",
        },
    },

    # =================== COUNTERATTACK SCHOOLS ====================
    "daidoji_yojimbo": {
        "first_dan_extra_die": ["attack", "counterattack", "wound_check"],
        "second_dan_free_raise": "counterattack",
        # 3rd Dan: non-standard (add free raises to wound checks from counterattack damage)
    },
    "shiba_bushi": {
        "first_dan_extra_die": ["double_attack", "parry", "wound_check"],
        "second_dan_free_raise": "parry",
        # 3rd Dan: non-standard (parries deal damage)
    },

    # ===================== DUELIST SCHOOLS ========================
    "isawa_duelist": {
        "first_dan_extra_die": ["double_attack", "lunge", "wound_check"],
        "second_dan_free_raise": "wound_check",
        # 3rd Dan: non-standard (trade TN for attack bonus)
    },
    "kakita_duelist": {
        "first_dan_extra_die": ["double_attack", "iaijutsu", "initiative"],
        "second_dan_free_raise": "iaijutsu",
        # 3rd Dan: non-standard (attacks gain bonus per phase)
    },

    # ====================== MONK SCHOOLS ==========================
    "brotherhood_of_shinsei_monk": {
        "first_dan_extra_die": ["attack", "damage", "wound_check"],
        "second_dan_free_raise": "attack",
        "third_dan": {
            "source_skill": "precepts",
            "applicable_to": [
                "history", "law", "precepts", "wound_check", "attack",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },
    "togashi_ise_zumi": {
        "first_dan_extra_die": ["athletics", "wound_check", "initiative"],
        "second_dan_free_raise": "athletics",
        # 3rd Dan: non-standard (4X free raises daily for athletics only)
    },

    # ============== INVESTIGATOR / SUPPORT SCHOOLS ================
    "hiruma_scout": {
        "first_dan_extra_die": ["initiative", "parry", "wound_check"],
        "second_dan_free_raise": "parry",
        # 3rd Dan: non-standard (add bonus to next attack after parry)
    },
    "kitsuki_magistrate": {
        "first_dan_extra_die": ["investigation", "interrogation", "wound_check"],
        "second_dan_free_raise": "interrogation",
        "third_dan": {
            "source_skill": "investigation",
            "applicable_to": [
                "interrogation", "intimidation", "law", "underworld",
                "attack", "wound_check",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },
    "kuni_witch_hunter": {
        "first_dan_extra_die": ["damage", "interrogation", "wound_check"],
        "second_dan_free_raise": "interrogation",
        "third_dan": {
            "source_skill": "investigation",
            "applicable_to": [
                "interrogation", "intimidation", "law", "underworld",
                "attack", "wound_check", "damage",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },

    # ================ COURT & MERCHANT SCHOOLS ====================
    "courtier": {
        "first_dan_extra_die": ["tact", "manipulation", "wound_check"],
        "second_dan_free_raise": "manipulation",
        "third_dan": {
            "source_skill": "tact",
            "applicable_to": [
                "heraldry", "manipulation", "sincerity", "tact",
                "attack", "wound_check",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },
    "doji_artisan": {
        "first_dan_extra_die": ["counterattack", "manipulation", "wound_check"],
        "second_dan_free_raise": "manipulation",
        "third_dan": {
            "source_skill": "culture",
            "applicable_to": [
                "bragging", "culture", "heraldry", "manipulation",
                "counterattack", "wound_check",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },
    "ide_diplomat": {
        "first_dan_extra_die": None,   # "precepts and two chosen roll types"
        "second_dan_free_raise": None,  # "any chosen roll type"
        # 3rd Dan: non-standard (spend void to subtract Xk1 after any roll)
    },
    "merchant": {
        "first_dan_extra_die": ["interrogation", "sincerity", "wound_check"],
        "second_dan_free_raise": "interrogation",
        "third_dan": {
            "source_skill": "sincerity",
            "applicable_to": [
                "commerce", "heraldry", "interrogation", "sincerity",
                "attack", "wound_check",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },
    "shosuro_actor": {
        "first_dan_extra_die": ["attack", "sincerity", "wound_check"],
        # Per the 2nd Dan rules text the free raise applies to acting, sincerity,
        # and sneaking. The field accepts a list when the bonus covers more than
        # one roll-type ID; consumers in dice.py normalize str-or-list.
        "second_dan_free_raise": ["acting", "sincerity", "sneaking"],
        "third_dan": {
            "source_skill": "sincerity",
            "applicable_to": [
                "acting", "heraldry", "sincerity", "sneaking",
                "attack", "wound_check",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },
    "suzume_overseer": {
        "first_dan_extra_die": ["precepts", "commerce", "wound_check"],
        "second_dan_free_raise": None,  # flexible: player picks at Dan 2
        "third_dan": {
            "source_skill": "precepts",
            "applicable_to": [
                "commerce", "heraldry", "sincerity", "tact",
                "attack", "wound_check",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },

    # =============== ARTISAN / KNOWLEDGE SCHOOLS ===================
    "ikoma_bard": {
        "first_dan_extra_die": ["attack", "bragging", "wound_check"],
        "second_dan_free_raise": "attack",
        "third_dan": {
            "source_skill": "bragging",
            "applicable_to": [
                "bragging", "culture", "heraldry", "intimidation",
                "attack", "wound_check",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },

    # ================== SPELLCASTER SCHOOLS =======================
    "isawa_ishi": {
        "first_dan_extra_die": None,   # "precepts (auto) and two chosen rolls of any type"
        "second_dan_free_raise": None,  # "all rolls for a chosen skill"
        # 3rd Dan: non-standard (spend void to add Xk1 to ally's roll)
    },
    "priest": {
        "first_dan_extra_die": None,   # "precepts, one chosen skill, one combat roll type"
        "second_dan_free_raise": None,  # "all Honor bonus rolls" (special)
        # 3rd Dan: non-standard (roll dice at combat start; swap for rolled dice)
    },
    "shugenja": {
        "first_dan_extra_die": None,   # "precepts or commune/spellcasting for a chosen element"
        "second_dan_free_raise": None,  # "precepts or commune/spellcasting for a chosen element"
        "third_dan": {
            "source_skill": "precepts",
            "applicable_to": [
                "bragging", "intimidation", "precepts", "tact",
                "wound_check", "spellcasting",
            ],
            "formula": "2X",
            "max_per_roll": "X",
        },
    },
}


# ---------------------------------------------------------------------------
# SCHOOL RING OPTIONS
# ---------------------------------------------------------------------------

SCHOOL_RING_OPTIONS: Dict[str, List[str]] = {}
for _sid, _school in SCHOOLS.items():
    if _school.school_ring in ("Air", "Fire", "Earth", "Water", "Void"):
        SCHOOL_RING_OPTIONS[_sid] = [_school.school_ring]
    elif _school.school_ring == "any non-Void":
        SCHOOL_RING_OPTIONS[_sid] = ["Air", "Fire", "Earth", "Water"]
    elif _school.school_ring == "Air or Water":
        SCHOOL_RING_OPTIONS[_sid] = ["Air", "Water"]
    elif _school.school_ring == "Any":
        SCHOOL_RING_OPTIONS[_sid] = ["Air", "Fire", "Earth", "Water", "Void"]
    else:  # pragma: no cover
        # Import-time guard: fires only if someone adds a school with a
        # school_ring format this loop doesn't recognize. Recognized values
        # are: a specific ring name, "any non-Void", "Air or Water", and
        # "Any". Can't test without monkey-patching SCHOOLS mid-import.
        raise ValueError(
            f"School {_sid!r} has unrecognized school_ring {_school.school_ring!r}; "
            "add it to SCHOOL_RING_OPTIONS handling in game_data.py."
        )


# ---------------------------------------------------------------------------
# CAMPAIGN ADVANTAGES & DISADVANTAGES (Wasp Bounty Hunters)
# ---------------------------------------------------------------------------

_FAMILY_RECKONING_INTRO = (
    "In the recent past, a large bounty was collected with many Wasp samurai working in "
    "conjunction, and things got... messy."
    "\n\n"
    "Powerful nobles from another clan are seething, both family and allies of those slain. "
    "No blood feud has been declared yet, and since the bounty was theoretically legitimate "
    "there may never be one. However, each PC had at least one extended family member "
    "present, and thus the PCs are likely to face the wrath of those seeking vengeance at "
    "some point in the campaign. This will all be true regardless of whether anyone takes "
    "Family Reckoning advantage or disadvantage."
    "\n\n"
    "Everyone in the party is considered to have 1.0 higher recognition for the purpose of "
    "being recognized for each party member who takes Family Reckoning."
)

_FAMILY_RECKONING_OUTRO = (
    "The specifics of the event will be determined after every PC in the group decides "
    "whether they are taking the advantage, the disadvantage, or neither, as the group's "
    "collective decisions will influence how good or bad this matter looks for the Wasp "
    "as a whole."
)

_MINOR_CLAN_INTRO = (
    "As a member of the Three Man Alliance, you have strong connections to the other minor "
    "clans of southeast Rokugan. You have a significant ally of note from the {clan} clan, "
    "who owes you a debt of gratitude and has written you an impressive letter of "
    "introduction. All members of that clan treat you as having 3.0 higher Rank and "
    "Recognition."
)

_CAMPAIGN_ADVANTAGES_LIST: List[Advantage] = [
    Advantage(
        "family_reckoning_righteous_sting",
        "Family Reckoning: Righteous Sting",
        5,
        _FAMILY_RECKONING_INTRO
        + "\n\n"
        "If a PC takes the Family Reckoning: Righteous Sting advantage:"
        "\n• Their own extended family member who was present is known to have acted "
        "honorably. You may speak of your kin's contributions proudly and with no trace of "
        "shame, and NPCs will not direct any disapproval towards you personally."
        "\n• This unfortunate event, in general, is a bit less embarrassing for the Wasp, "
        "and NPCs are more likely to be sympathetic to the Wasp about the whole affair."
        "\n• Your own Rank is considered 2.0 higher, and the Rank of every other member of "
        "your party is considered 1.0 higher."
        "\n\n"
        + _FAMILY_RECKONING_OUTRO,
    ),
    Advantage(
        "highest_regard",
        "Highest Regard",
        4,
        "Your service to the Wasp clan has been formally recognized, and you carry a "
        "written letter of introduction from your lineage's chancellor explaining to anyone "
        "who reads it that your clan holds you in its highest regard."
        "\n\n"
        "Your Rank and Recognition are treated as 2.0 higher when dealing with other Wasp "
        "samurai. You receive 4 free raises on bragging and intimidation rolls when dealing "
        "with other Wasp samurai, and 2 free raises to these rolls for all other samurai.",
    ),
    Advantage(
        "household_wealth",
        "Household Wealth",
        4,
        "Due to the Wasp clan's small size and large expenses, the PCs in this campaign "
        "automatically have the Poor disadvantage, for which they receive no bonus XP. As "
        "such, no one may take the Wealthy advantage, which this Household wealth advantage "
        "replaces. This means that without this advantage:"
        "\n• Despite all PCs starting the campaign at the seventh rank, your stipends are "
        "those of fourth rank samurai i.e. 16 koku per year."
        "\n• Everyone begins the campaign with the 4 koku of that stipend which was recently "
        "disbursed to you on the spring equinox."
        "\n• Your stipends are distributed 25% at a time on the solstices and equinoxes of "
        "each year, so you will receive another 4 koku on the summer solstice."
        "\n\n"
        "With this advantage, your own household has significant holdings (probably "
        "\"authority over many households\", i.e. owning land and taxing its tenant farmers, "
        "though you may choose a different income source such as a successful family "
        "business). Your total income from a combination of your stipend and family assets "
        "is that of a tenth rank samurai, i.e. 100 koku per year. You therefore begin the "
        "campaign with 25 koku and expect to gain another 25 koku per season (next disbursed "
        "around the summer solstice)."
        "\n\n"
        "If you are a Merchant at 4th Dan or above, your stipend rank is "
        "15 (225 koku/year) instead.",
    ),
    Advantage(
        "minor_clan_major_ally_sparrow",
        "Minor Clan Major Ally: Sparrow",
        2,
        _MINOR_CLAN_INTRO.format(clan="Sparrow")
        + "\n\n"
        "Sparrow: the Suzume family was founded by well-connected Crane courtiers who were "
        "highly influential in the Imperial courts. While some courtiers are formidable in "
        "their ability to push through the agenda of an ally, others specialize in impeding "
        "the progress of the objectives of their rivals. The progenitors of the Sparrow "
        "clan are cut from that cloth, and while their small clan lacks the power to affect "
        "large-scale change, they are quite capable of delaying almost any proceeding, "
        "tying up those who wish to move forward with their own goals."
        "\n\n"
        "If the PCs are ever in a position where they face unpleasant official sanction "
        "from some matter in which they have become entangled, they may call upon their "
        "Sparrow allies to postpone the fallout for some period of time.",
    ),
    Advantage(
        "minor_clan_major_ally_fox",
        "Minor Clan Major Ally: Fox",
        4,
        _MINOR_CLAN_INTRO.format(clan="Fox")
        + "\n\n"
        "Fox: the Kitsune are a small family, barely 3,000 samurai in size. (Compare to the "
        "median house in the Empire having ~5,000 samurai.) However, they have an even "
        "higher rate of shugenja than the Phoenix clan, with more than half a dozen wielders "
        "of magic in the current generation. As such, while most daimyo must call upon "
        "allies in a neighboring domain if they wish to consult with a shugenja, you may do "
        "so any time they require a specialist in dealing with the elemental kami.",
    ),
    Advantage(
        "minor_clan_major_ally_mantis",
        "Minor Clan Major Ally: Mantis",
        6,
        _MINOR_CLAN_INTRO.format(clan="Mantis")
        + "\n\n"
        "Mantis: the Shione family is not part of the Three Man Alliance, but they have "
        "significant business interests in the region due to their recent sugarcane riches. "
        "The Silken Syrup Consortium may be said to have been founded by smugglers and "
        "pirates, but they have outfits throughout this quadrant of the Empire, staffed by "
        "fierce warriors who protect their assets."
        "\n\n"
        "Due to past favors done to this powerful syndicate, you may call upon the local "
        "Mantis anytime you require a small but dedicated group of warriors who will "
        "participate in a violent encounter without requiring payment. Perhaps most "
        "importantly, these are men who can generally be relied upon to be discreet, "
        "neither asking questions about their mission nor being bothered by the particulars "
        "remaining secret.",
    ),
    Advantage(
        "streetwise",
        "Streetwise",
        5,
        "Before being assigned to your current post, you spent enough time learning the "
        "ways of bounty hunting from more seasoned bounty hunters."
        "\n\n"
        "When making rolls relating to anything involving your authority as Imperial bounty "
        "hunters, you get a free raise on etiquette, law, intimidation, and underworld "
        "rolls.",
    ),
]

CAMPAIGN_ADVANTAGES: Dict[str, Advantage] = {a.id: a for a in _CAMPAIGN_ADVANTAGES_LIST}

_CAMPAIGN_DISADVANTAGES_LIST: List[Disadvantage] = [
    Disadvantage(
        "crane_indebted",
        "Crane-indebted",
        4,
        "Your household owes a great deal to the Crane patrons who helped create the Wasp "
        "clan and who have continued to support it politically. This is not a debt measured "
        "in coin, but rather in obligation. As a prominent member of your household, it may "
        "fall to you to repay the favors which have been so beneficial to your household, "
        "which are likely what landed you this prestigious post in the first place!"
        "\n\n"
        "From time to time, you may receive a request from a member of the Crane clan. They "
        "may direct you to prioritize a certain bounty, or to make sure to stop and "
        "interrogate a particular traveler in relation to a different bounty, or to take "
        "some other action as part of the fulfillment of your duties. This will surely "
        "involve some version of advancing Crane interests in a way which likely require "
        "you to perform actions which are not technically illegal but which might give "
        "pause to an especially scrupulous samurai."
        "\n\n"
        "Failing to satisfy these requests will result in a loss of face for your "
        "household. The particulars will determine the specifics, but you should expect "
        "something like the following:"
        "\n• The first failure will likely result in a Bad Reputation for yourself."
        "\n• The second failure will likely result in something like a Bad Reputation for "
        "the entire party. (Sadly, one's actions do tend to reflect on their companions.)"
        "\n• Further cases may involve more severe consequences, as circumstances warrant.",
    ),
    Disadvantage(
        "family_reckoning_venomous_sting",
        "Family Reckoning: Venomous Sting",
        5,
        _FAMILY_RECKONING_INTRO
        + "\n\n"
        "If a PC takes the Family Reckoning: Venomous Sting disadvantage:"
        "\n• Their own extended family member who was present is known to have acted "
        "questionably and have personally contributed for things being so messy. NPCs may "
        "direct their disapproval towards you personally and demand to know whether you "
        "approve of the actions of your kin."
        "\n• This unfortunate event, in general, is a bit more shameful for the Wasp, and "
        "NPCs are more likely to be sympathetic towards your enemies if and when they come "
        "for their revenge."
        "\n• Your own Rank is considered 2.0 lower, and the Rank of every other member of "
        "your party is considered 1.0 lower."
        "\n\n"
        + _FAMILY_RECKONING_OUTRO,
    ),
    Disadvantage(
        "imperial_disdain",
        "Imperial Disdain",
        2,
        "You've acquired a reputation as a troublemaker due to some past bounty collections "
        "which caused headaches for various Imperial magistrates."
        "\n• You gain no Recognition bonuses to your bragging rolls in the eyes of anyone "
        "with an Imperial post."
        "\n• Anyone with an Imperial post treats everyone in your party as having 1.0 less "
        "Rank.",
    ),
    Disadvantage(
        "lion_enmity",
        "Lion Enmity",
        4,
        "Due to deeds performed while pursuing one or more bounties on Lion clan samurai, "
        "you are considered a hated enemy of the Zenji house which borders the Wasp clan. "
        "Your actions may or may not have been perfectly legitimate, but the Matsu consider "
        "you to have acted disgracefully. For those who know of your past (mis)-deeds:"
        "\n• The open and contested rolls of everyone in the party are considered 10 lower "
        "in the eyes of anyone from the Zenji house."
        "\n• The open and contested rolls of everyone in the party are considered 5 lower "
        "in the eyes of anyone from a different house of the Matsu family.",
    ),
    Disadvantage(
        "peasantborn",
        "Peasantborn",
        2,
        "In his years as a ronin serving as an Imperial bounty hunter, Tsuruchi accumulated "
        "many peasant allies and contacts. Wave men helping him collect bounties, "
        "informants directing him to sheltered fugitives, and eventually mercenaries who "
        "fought alongside him to retake Hachinaga Keep. At the founding of the Wasp clan, "
        "Tsuruchi invoked his authority as daimyo to elevate many of these peasants to the "
        "samurai caste."
        "\n\n"
        "You are the child of one of those distinguished peasants who proved themselves "
        "worthy, though you had already been born when this occurred. While you carry the "
        "full legal rights and privileges accorded to a samurai of your legal rank, anytime "
        "a government official must compare the merits of two people of accordant "
        "standing, you will never be considered to be of peer standing with any "
        "samurai-born person. See the Doctrine of Three Steps for a full explanation, but "
        "this basically means:"
        "\n• Even proper challenges to a duel may be dismissed."
        "\n• You cannot personally arrest or detain a suspect in an investigation (though "
        "you may assist others who are doing so)."
        "\n• You may not be the first one to act in violence when confronting a fugitive "
        "(though you may defend yourself and participate once a battle has begun).",
    ),
    Disadvantage(
        "scorpion_advocate",
        "Scorpion Advocate",
        2,
        "The Scorpion clan has strong opinions about the developing norms surrounding Wasp "
        "bounty hunters. Specifically, they strongly prefer that the Wasp remain honest and "
        "unflinchingly focused on pursuing justice, rather than stooping to dishonorable "
        "tactics such as using the law to harass the political enemies of the wealthy and "
        "powerful."
        "\n\n"
        "Some consider this a surprising point of contention for the famously underhanded "
        "Scorpion clan. However, some have noted that the Scorpion already have their own "
        "specialists who enact vengeance against their clan's enemies, while they often "
        "lack the means to openly pursue legitimate grievances against those who have "
        "wronged them. Thus, while the Scorpion clan's encouragement for the Wasp to "
        "remain righteous appears quite sincere, a cynic might consider it to be motivated "
        "more by self-interest than their sense of honor."
        "\n\n"
        "Regardless, your character has a strong connection with the ancestral Scorpion "
        "cousins of the Shin lineage, especially in the neighboring Kyo house. Those "
        "contacts will occasionally direct you to thwart the actions of one of your fellow "
        "Wasp bounty hunters whose past and planned actions are particularly egregious. "
        "Failing to do so will not result in any personal loss of face for you, but such "
        "requests are the \"last chance\" given before the Scorpion take matters into "
        "their own hands, which may result in embarrassment for the Wasp clan as a whole "
        "throughout the region.",
    ),
]

CAMPAIGN_DISADVANTAGES: Dict[str, Disadvantage] = {d.id: d for d in _CAMPAIGN_DISADVANTAGES_LIST}


# ---------------------------------------------------------------------------
# GROUP EFFECTS
# ---------------------------------------------------------------------------
#
# Advantages / disadvantages whose effects also apply to other party members
# in the same gaming group. Each entry is a dict with:
#   "name":          display name (used in callout headings + status modifier sources)
#   "label":         short rule summary shown in the Party Effects callout
#   "rank_modifier" (optional): tuple of (delta, context_template). When present,
#                               the effect contributes a Rank modifier to every
#                               party member's effective status. The context
#                               template gets ``{name}`` filled with the source
#                               character's name.

GROUP_EFFECTS: Dict[str, Dict[str, Any]] = {
    "thoughtless": {
        "name": "Thoughtless",
        "label": (
            "Opponents get +2 free raises on Manipulation rolls against allies "
            "(in addition to the +4 against the taker)."
        ),
    },
    "lion_enmity": {
        "name": "Lion Enmity",
        "label": (
            "-10 to all rolls dealing with the Zenji house and -5 with other "
            "Matsu families, for the entire party."
        ),
    },
    "family_reckoning_venomous_sting": {
        "name": "Family Reckoning: Venomous Sting",
        "label": (
            "Party Rank is considered 1.0 lower (2.0 for the taker) when "
            "dealing with those who know this history."
        ),
        "rank_modifier": (-1.0, "with those aware of {name}'s family history"),
        # The taker themselves gets -2.0 (not -1.0): "Your own Rank is
        # considered 2.0 lower, and the Rank of every other member of
        # your party is considered 1.0 lower" - per the advantage text.
        "self_rank_modifier": (-2.0, "with those aware of your family history"),
        "short_label": "Family Reckoning",
    },
    "family_reckoning_righteous_sting": {
        "name": "Family Reckoning: Righteous Sting",
        "label": (
            "Party Rank is considered 1.0 higher (2.0 for the taker) when "
            "dealing with those who know this history."
        ),
        "rank_modifier": (1.0, "with those aware of {name}'s family history"),
        "self_rank_modifier": (2.0, "with those aware of your family history"),
        "short_label": "Family Reckoning",
    },
    "imperial_disdain": {
        "name": "Imperial Disdain",
        "label": (
            "Party Rank is considered 1.0 lower when dealing with Imperial "
            "post holders."
        ),
        # Context is a bare phrase, like the other group effects - the
        # effect name + source character are already rendered by the
        # status row as "<Name>'s Imperial Disdain (<context>)". Baking
        # "({name}'s Imperial Disdain)" in here too produced a doubled
        # "...Imperial Disdain (with Imperial post holders (...Imperial
        # Disdain))" readout.
        "rank_modifier": (-1.0, "with Imperial post holders"),
        "short_label": "for Imperials",
    },
}


# ---------------------------------------------------------------------------
# Conversation-relevant advantages / disadvantages.
#
# Used by the Group Summary view to render a curated subset of each
# PC's adv/disadv list - things an NPC would notice on first meeting
# (reputation, appearance, personality, visible scars) plus a handful
# of GM-relevant entries (Dark Secret, Long Temper, Unlucky) that
# don't directly show up to NPCs but matter for running the scene.
# Mechanical-only entries (Lucky, Tactician, Higher Purpose, etc.)
# are intentionally excluded - they affect dice rolls, not how an NPC
# perceives the character.
# ---------------------------------------------------------------------------

SOCIAL_VISIBLE_ADVANTAGES: set = {
    # Standard advantages.
    "charming",         # perceived as pleasant
    "wealthy",          # visible by attire / bearing
    # Campaign advantages.
    "imperial_favor",
    "minor_clan_major_ally_sparrow",
    "minor_clan_major_ally_fox",
    "minor_clan_major_ally_mantis",
    # ``virtue``, ``good_reputation``, and ``highest_regard`` are
    # deliberately NOT chips on the Group Summary page even though
    # they're social-visible: virtue's perception flows into the Honor
    # color highlight on the identity line, and good_reputation /
    # highest_regard's rank+recognition bump already shows up in the
    # Rank and Recognition rows. ``household_wealth`` is excluded too
    # - it's the campaign's standard "not Poor" advantage and the full
    # canonical name eats more chip width than it earns.
}

# Short display names for the Group Summary chip strip. The full
# advantage / disadvantage name is the source of truth elsewhere
# (catalog, View Sheet, advantage tooltips) - this lookup only
# replaces the chip face when something shorter fits better on a
# compact card. Anything not in the dict falls back to ``adv.name``.
SOCIAL_CHIP_LABELS: "Dict[str, str]" = {
    "minor_clan_major_ally_sparrow": "Sparrow Ally",
    "minor_clan_major_ally_fox": "Fox Ally",
    "minor_clan_major_ally_mantis": "Mantis Ally",
}

SOCIAL_VISIBLE_DISADVANTAGES: set = {
    # Standard disadvantages: appearance, behavior, personality.
    "unkempt",
    "vain",
    "proud",
    "humble",
    "emotional",
    "short_temper",
    "long_temper",      # GM-relevant even if NPCs can't perceive it
    "contrary",
    "meddler",
    "jealousy",
    "transparent",      # surfaces during conversation
    "thoughtless",
    "dark_secret",      # GM-relevant; the secret itself stays private to the listed knowers
    "unlucky",          # GM-relevant; not directly perceptible
    # Campaign disadvantages. Both shape inter-clan political
    # entanglements that the GM needs at-a-glance when running scenes
    # with the wider clan world.
    "crane_indebted",
    "scorpion_advocate",
    # ``unconventional``, ``bad_reputation``, ``withdrawn``, and
    # ``permanent_wound`` are NOT chips: unconventional flows into
    # the Honor color highlight, bad_reputation's rank/recognition
    # penalty surfaces in the Rank and Recognition rows, withdrawn
    # surfaces as the 15 result ceiling on etiquette / open sincerity
    # rolls (``max_total`` in services/dice.py), and permanent_wound is a fixed
    # wound-track adjustment (already implied by the character's
    # combat numbers).
}


# ---------------------------------------------------------------------------
# CONVENIENCE: all data in one place for iteration
# ---------------------------------------------------------------------------

# Schools whose abilities, techniques, or knacks (e.g. feint) can grant
# temporary void points. The View Sheet shows a Temp VP counter for these.
SCHOOLS_WITH_TEMP_VOID: set = set()
for _s in _SCHOOLS_LIST:
    # Check if any technique or the special ability mentions "temporary void"
    _texts = [_s.special_ability or ""]
    _texts.extend(str(v) for v in _s.techniques.values())
    if any("temporary void" in t.lower() for t in _texts):
        SCHOOLS_WITH_TEMP_VOID.add(_s.id)
    # Schools with the feint knack also get temp VP (feint grants them)
    if "feint" in _s.school_knacks:
        SCHOOLS_WITH_TEMP_VOID.add(_s.id)


_BUSHI_CATEGORIES = {"bushi", "counterattack", "duelist", "investigator"}
SCHOOLS_BUSHI_NONBUSHI = [
    ("Bushi Schools", sorted(
        [s for s in _SCHOOLS_LIST if s.category in _BUSHI_CATEGORIES],
        key=lambda s: s.name,
    )),
    ("Non-Bushi Schools", sorted(
        [s for s in _SCHOOLS_LIST if s.category not in _BUSHI_CATEGORIES],
        key=lambda s: s.name,
    )),
]


# ---------------------------------------------------------------------------
# PROFESSIONS
# ---------------------------------------------------------------------------
#
# A profession is taken INSTEAD of a school (design doc D1), and there is one
# profession character TYPE - "Profession" - whose abilities pool across every
# available profession and may be mixed freely (part 2, P1/P2). Wave Man and
# Priest are available; Worker and Merchant are carried as data and shown
# greyed out so players can see what is coming; Ninja abilities are hidden
# until the separate unlock feature exists.
#
# Abilities cost nothing. A character unlocks their first at
# PROFESSION_ABILITY_UNLOCK_BASE total XP and one more every
# PROFESSION_ABILITY_UNLOCK_STEP XP beyond that (D2), counting total XP
# held rather than XP spent (D3). Each ability may be taken up to
# ``max_per_ability`` times, and a second copy applies the effect a second
# time (D4/D5).
#
# Ability text is verbatim from rules/09-professions.md. NOTE: the Wave
# Man's third ability was reworded upstream on 2026-08-29 to key on the
# number of damage dice rolled rather than on "4k2"; the text below is the
# revised wording.

PROFESSION_ABILITY_UNLOCK_BASE = 150
PROFESSION_ABILITY_UNLOCK_STEP = 15


_WAVE_MAN_ABILITIES: List[ProfessionAbility] = [
    ProfessionAbility(
        id="wave_man_miss_raise",
        ordinal=1,
        name="Raise a missing attack",
        text=(
            "When you make an attack roll that would miss, raise it by 5.  "
            "Any parry attempt against an attack that receives a free raise "
            "in this manner automatically succeeds."
        ),
        implemented=True,
    ),
    ProfessionAbility(
        id="wave_man_parry_tn",
        ordinal=2,
        name="Harder to parry",
        text="Raise the TN of someone trying to parry one of your attacks by 5.",
        reference_only=True,
    ),
    ProfessionAbility(
        id="wave_man_weapon_dice",
        ordinal=3,
        name="Extra weapon damage die",
        text=(
            "When using a weapon that rolls fewer than 4 damage dice, add an "
            "extra rolled damage die to the weapon's base damage, to a maximum "
            "of 4 rolled damage dice.  Also, subtract 2 from your armor damage "
            "reduction penalty."
        ),
        implemented=True,
    ),
    ProfessionAbility(
        id="wave_man_round_damage",
        ordinal=4,
        name="Round damage up",
        text=(
            "Round your damage rolls up to the nearest multiple of 5.  If the "
            "roll is already a multiple of 5, then raise it by 3."
        ),
        implemented=True,
    ),
    ProfessionAbility(
        id="wave_man_impaired_reroll",
        ordinal=5,
        name="Impaired reroll",
        text="You may reroll 10s on a single die when impaired.",
        implemented=True,
    ),
    ProfessionAbility(
        id="wave_man_initiative_die",
        ordinal=6,
        name="Extra initiative die",
        text="Roll one extra unkept die on initiative.",
        implemented=True,
    ),
    ProfessionAbility(
        id="wave_man_wound_check_dice",
        ordinal=7,
        name="Extra wound check dice",
        text="Roll two extra unkept dice on wound checks.",
        implemented=True,
    ),
    ProfessionAbility(
        id="wave_man_damage_reduction",
        ordinal=8,
        name="Shrug off extra damage",
        text=(
            "When someone is keeping at least one extra die of damage from "
            "exceeding their attack roll TN, subtract 5 from the damage."
        ),
        reference_only=True,
    ),
    ProfessionAbility(
        id="wave_man_failed_parry_dice",
        ordinal=9,
        name="Punish a failed parry",
        text=(
            "When someone unsuccessfully tries to parry an attack, you may "
            "roll 2 of the extra damage dice that you would have rolled had "
            "they not attempted to parry."
        ),
        implemented=True,
    ),
    ProfessionAbility(
        id="wave_man_wound_check_tn",
        ordinal=10,
        name="Harder wound checks",
        text=(
            "Raise the TN of someone making a wound check from damage you "
            "dealt to them by 5.  If they fail they take serious wounds as if "
            "the TN had not been raised."
        ),
        reference_only=True,
    ),
]


_WORKER_ABILITIES: List[ProfessionAbility] = [
    ProfessionAbility(
        id="worker_less_sleep", ordinal=1, name="Rest less",
        text="You regain a VP with 4 fewer hours of sleep at night.",
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="worker_sickness_halved", ordinal=2, name="Shrug off sickness",
        text=(
            "All penalties from sickness are cut in half.  Taking this twice "
            "cuts it to a fourth."
        ),
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="worker_ignore_fatigue", ordinal=3, name="Ignore fatigue",
        text="Ignore one day's worth of fatigue penalties.",
        money_bonus="20%",
    ),
    ProfessionAbility(
        id="worker_etiquette_higher_class", ordinal=4,
        name="Etiquette with your betters",
        text=(
            "You receive 3 free raises on etiquette when speaking to anyone "
            "from a higher social class."
        ),
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="worker_advanced_as_basic", ordinal=5, name="Advanced skills as basic",
        available=False,
        text=(
            "You may buy and raise any advanced skill which is normally basic "
            "as if it were basic.  (Depending on the background and campaign, "
            "some normally-basic skills might be advanced, such as making Law "
            "an advanced skill for peasant farmers.  If you take this ability "
            "after having already spent XP on an advanced skill, you get back "
            "the extra XPs which were previously spent.)"
        ),
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="worker_commerce_purchases", ordinal=6, name="Shrewd purchases",
        text="You get three free raises on commerce rolls when making purchases.",
        money_bonus="20%",
    ),
    ProfessionAbility(
        id="worker_ethics_bragging", ordinal=7, name="Speak of your ethics",
        text=(
            "You get 4 free raises on bragging and precepts rolls when "
            "speaking about your own sense of ethics."
        ),
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="worker_strength", ordinal=8, name="Feats of strength",
        text=(
            "You get 2 free raises when making Water athletics rolls for "
            "feats of strength."
        ),
        implemented=True,
        money_bonus="20%",
    ),
    ProfessionAbility(
        id="worker_endurance", ordinal=9, name="Feats of endurance",
        text=(
            "You get 2 free raises when making Earth athletics rolls for "
            "feats of endurance."
        ),
        implemented=True,
        money_bonus="20%",
    ),
    ProfessionAbility(
        id="worker_authority_trouble", ordinal=10, name="Stay out of trouble",
        text=(
            "You get 5 free raises on open sincerity and open tact rolls when "
            "trying to avoid being in trouble with an authority figure."
        ),
        money_bonus="none",
    ),
]


_MERCHANT_ABILITIES: List[ProfessionAbility] = [
    ProfessionAbility(
        id="merchant_sincerity", ordinal=1, name="Sincere in business",
        text="You get 2 free raises to sincerity rolls relating to your business.",
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="merchant_interrogation", ordinal=2, name="Question a customer",
        text=(
            "You get 2 free raises to interrogation rolls relating to your "
            "business."
        ),
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="merchant_investigation", ordinal=3, name="Investigate a deal",
        text=(
            "You get 4 free raises to investigation rolls relating to your "
            "business."
        ),
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="merchant_bragging_precepts", ordinal=4, name="Boast of experience",
        text=(
            "You get 3 free raises when making bragging and precepts rolls "
            "relating to your business experience, and an extra free raise if "
            "the roll is contested."
        ),
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="merchant_contested_commerce", ordinal=5, name="Out-haggle a rival",
        text=(
            "You get 2 free raises to contested commerce rolls when your "
            "commerce skill is at least as high as your opponent's."
        ),
        money_bonus="20%",
    ),
    ProfessionAbility(
        id="merchant_culture_gifts", ordinal=6, name="Choose a gift",
        text=(
            "You get 4 free raises to culture rolls for the purpose of "
            "purchasing gifts."
        ),
        money_bonus="20%",
    ),
    ProfessionAbility(
        id="merchant_heraldry", ordinal=7, name="Know your customers",
        text=(
            "You get 5 free raises on heraldry rolls for the purpose of "
            "knowing your customers and their family backgrounds and "
            "relationships."
        ),
        money_bonus="20%",
    ),
    ProfessionAbility(
        id="merchant_law", ordinal=8, name="Know the law",
        text="You get 3 free raises on law rolls relating to your business.",
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="merchant_void_reroll", ordinal=9, name="Spend void to reroll",
        text=(
            "You may choose to spend one void point to reroll any roll "
            "relating to your business."
        ),
        money_bonus="10%",
    ),
    ProfessionAbility(
        id="merchant_open_commerce", ordinal=10, name="Open commerce dice",
        text=(
            "Roll 4 extra dice on open commerce rolls relating to your "
            "business."
        ),
        money_bonus="20%",
    ),
]


_PRIEST_ABILITIES: List[ProfessionAbility] = [
    ProfessionAbility(
        id="priest_vp_zero", ordinal=1, name="Restore the exhausted",
        text=(
            "Regain an extra void point on a night where the target starts "
            "with 0 void points."
        ),
        ritual_time="5 minutes",
    ),
    ProfessionAbility(
        id="priest_extra_sw_healing", ordinal=2, name="Heal a serious wound",
        text="Heal an extra serious wound on an off-night.",
        ritual_time="20 minutes",
    ),
    ProfessionAbility(
        id="priest_combat_rounding", ordinal=3, name="Bless a combat phase",
        text=(
            "Once per phase of combat: at the beginning of the phase, pick one "
            "of {attack, parry, damage, wound checks}: you and all allies round "
            "up all rolls of that type to the nearest multiple of 5 that phase."
        ),
    ),
    ProfessionAbility(
        id="priest_conversation_rounding", ordinal=4, name="Bless a conversation",
        text=(
            "Once per conversation, pick a skill.  Everyone on your side rounds "
            "up all rolls on that skill to the nearest increment of 5.  You may "
            "decide which skill to round up after you have seen the results of "
            "your own or an ally's roll."
        ),
    ),
    ProfessionAbility(
        id="priest_commune", ordinal=5, name="Commune",
        text=(
            "Spend a void point to roll precepts to perform a commune roll "
            "which is only able to detect supernatural influences which are "
            "currently present or nearby.  You may learn the type of influence "
            "(elemental, shadowlands, etc) and its strength and proximity."
        ),
    ),
    ProfessionAbility(
        id="priest_disease_resistance", ordinal=6, name="Ward against disease",
        text=(
            "Give the target human, animal, or 1-family plot of land two free "
            "raises to resist disease."
        ),
        ritual_time="20 minutes",
        money_bonus="20%",
    ),
    ProfessionAbility(
        id="priest_conversation_blessing", ordinal=7, name="Bless a topic",
        text=(
            "Before a conversation, bless a target and pick a topic of "
            "conversation.  When the target makes their first contested roll on "
            "that topic, roll 2k1 and add it to their roll.  Each blessing "
            "replaces the previous one."
        ),
        ritual_time="5 minutes",
    ),
    ProfessionAbility(
        id="priest_research_blessing", ordinal=8, name="Bless research",
        text=(
            "When a target makes a roll to perform research, roll 2k1 and add "
            "it to their roll."
        ),
        ritual_time="5 minutes",
    ),
    ProfessionAbility(
        id="priest_ignore_penalties", ordinal=9, name="Lift sickness or impairment",
        text=(
            "If the target was already suffering penalties from being sick or "
            "impaired at the time this ritual was performed, they ignore those "
            "penalties in the next conversation or fight."
        ),
        ritual_time="5 minutes",
    ),
    ProfessionAbility(
        id="priest_consecrate", ordinal=10, name="Consecrate",
        text=(
            "Consecrate an object or structure against a specific supernatural "
            "influence for a free raise against that influence until the next "
            "sunrise.  (Certain specific combinations of talisman and influence "
            "are permanent, most famously jade amulets vs the Shadowlands "
            "taint.)"
        ),
        ritual_time="20 minutes",
    ),
]


_NINJA_ABILITIES: List[ProfessionAbility] = [
    ProfessionAbility(
        id="ninja_tn_to_hit", ordinal=1, name="Hard to hit",
        text=(
            "Raise the TN to hit you by 5; if you are hit, then your attacker "
            "rolls an extra die of damage if their attack yields extra damage "
            "for exceeding its TN."
        ),
    ),
    ProfessionAbility(
        id="ninja_fewer_damage_rerolls", ordinal=2, name="Blunt the blow",
        text=(
            "If your attacker has rolled more than one 10 on their damage roll, "
            "they reroll one fewer 10, to a minimum of one 10 being rerolled."
        ),
    ),
    ProfessionAbility(
        id="ninja_fewer_attack_dice", ordinal=3, name="Elusive",
        text=(
            "Your attacker rolls 1 fewer die on all types of attack rolls "
            "against you, to a minimum of their Fire."
        ),
    ),
    ProfessionAbility(
        id="ninja_lower_action_dice", ordinal=4, name="Strike early",
        text="After you roll initiative, lower all of your action dice by 2.",
    ),
    ProfessionAbility(
        id="ninja_keep_lowest_damage", ordinal=5, name="Keep the lowest dice",
        text=(
            "You may keep 2 extra dice on your damage rolls, however they must "
            "be your two lowest dice not already being kept."
        ),
    ),
    ProfessionAbility(
        id="ninja_fire_to_attack", ordinal=6, name="Add Fire to attacks",
        text="Add your Fire to your attack rolls.",
    ),
    ProfessionAbility(
        id="ninja_wound_check_low_dice", ordinal=7, name="Endure",
        text=(
            "All dice that roll less than 5 on your wound checks get a bonus of "
            "(5-X) where X is the value of the die."
        ),
    ),
    ProfessionAbility(
        id="ninja_sincerity_profession", ordinal=8, name="Lie about your work",
        text="You get 4 free raises to sincerity rolls involving your profession.",
    ),
    ProfessionAbility(
        id="ninja_sneaking_unseen", ordinal=9, name="Unseen",
        text="You get 4 free raises to sneaking rolls when trying to not be seen.",
    ),
    ProfessionAbility(
        id="ninja_sneaking_unmemorable", ordinal=10, name="Unmemorable",
        text=(
            "You get 4 free raises to sneaking rolls when trying to not be "
            "noticeable/memorable."
        ),
    ),
]


PROFESSIONS: Dict[str, Profession] = {
    "wave_man": Profession(
        id="wave_man",
        name="Wave Man",
        abilities=_WAVE_MAN_ABILITIES,
        rules_anchor="#wave-man-abilities",
        availability="available",
    ),
    "worker": Profession(
        id="worker",
        name="Worker",
        abilities=_WORKER_ABILITIES,
        rules_anchor="#worker-abilities",
        availability="available",
    ),
    "merchant": Profession(
        id="merchant",
        name="Merchant",
        abilities=_MERCHANT_ABILITIES,
        rules_anchor="#merchant-abilities",
        availability="available",
    ),
    "priest": Profession(
        id="priest",
        name="Priest",
        abilities=_PRIEST_ABILITIES,
        rules_anchor="#priest-rituals",
        availability="available",
        # Rituals are once-only, unlike every other profession's list (D4):
        # a ritual is a thing you have been taught, not a knack you deepen.
        max_per_ability=1,
    ),
    "ninja": Profession(
        id="ninja",
        name="Ninja",
        abilities=_NINJA_ABILITIES,
        rules_anchor="#ninja-abilities",
        # Ninja abilities are unlocked separately; not part of this feature.
        availability="hidden",
    ),
}


# Flat lookup from ability id to the ability, across every profession.
PROFESSION_ABILITIES: Dict[str, ProfessionAbility] = {
    a.id: a for p in PROFESSIONS.values() for a in p.abilities
}

# Which profession owns each ability id.
PROFESSION_BY_ABILITY: Dict[str, str] = {
    a.id: p.id for p in PROFESSIONS.values() for a in p.abilities
}


# A character who takes a profession instead of a school is simply a
# "Profession" character (design doc part 2, P1) - NOT a "Wave Man" or a
# "Priest". They then draw abilities from every available profession and mix
# them freely, which is how a wave man who settles in a city picks up work,
# or learns a ritual from the monks he prays with. This sentinel is what
# ``Character.profession`` stores.
PROFESSION_CHARACTER_TYPE = "profession"


# Every ability a profession character may actually take, in profession order
# then rules order. Professions in "preview" or "hidden" contribute nothing.
PROFESSION_ABILITY_POOL: List[ProfessionAbility] = [
    a
    for p in PROFESSIONS.values()
    if p.is_available
    for a in p.takeable_abilities
]


# The profession analogue of SCHOOL_TECHNIQUE_BONUSES: declarative,
# PER-COPY hooks for abilities the formula layer can apply on its own.
# Everything else (post-roll math, modal interactions) lives in
# services/dice.py and static/js/roll_math.js keyed on the ability id.
#
# ``extra_rolled_die`` maps a roll key to the number of extra ROLLED (not
# kept) dice granted by ONE copy of the ability; two copies double it.
PROFESSION_ABILITY_BONUSES: Dict[str, dict] = {
    # W6: one extra unkept die on initiative, per copy.
    "wave_man_initiative_die": {"extra_rolled_die": {"initiative": 1}},
    # W7: two extra unkept dice on wound checks, per copy.
    "wave_man_wound_check_dice": {"extra_rolled_die": {"wound_check": 2}},
}


# Conditional free raises, which the sheet renders as "Alternative totals"
# rows rather than baking into the unconditional flat bonus. Every one of
# these carries a condition only the player can judge ("relating to your
# business", "for feats of strength"), exactly as the Streetwise advantage's
# condition already works, so the label is the whole of the gate.
#
# ability id -> list of rows, each:
#   roll_keys  - the formula keys this row attaches to. "skill:<id>" for a
#                skill, "athletics:<Ring>" for an athletics roll.
#   raises     - free raises granted by ONE copy; a second copy doubles it.
#   label      - rendered straight after the alternative total, so it must
#                read naturally there.
#   open_roll  - the row applies only to open rolls.
#
# Two rows for one ability is the shape for "N raises, and one more if
# contested": a row states a single number, so the plain and contested cases
# cannot share one.
PROFESSION_ALTERNATIVE_BONUSES: Dict[str, List[dict]] = {
    # ---- Worker ----
    "worker_etiquette_higher_class": [{
        "roll_keys": ["skill:etiquette"],
        "raises": 3,
        "label": "when speaking to someone of higher social class",
    }],
    "worker_commerce_purchases": [{
        "roll_keys": ["skill:commerce"],
        "raises": 3,
        "label": "when making purchases",
    }],
    "worker_ethics_bragging": [{
        "roll_keys": ["skill:bragging", "skill:precepts"],
        "raises": 4,
        "label": "when speaking about your own ethics",
    }],
    # Reworded upstream on 2026-08-29 from "strength rolls" / "endurance
    # rolls", which named a roll type this app does not have, to the
    # athletics rolls it does.
    "worker_strength": [{
        "roll_keys": ["athletics:Water"],
        "raises": 2,
        "label": "for feats of strength",
    }],
    "worker_endurance": [{
        "roll_keys": ["athletics:Earth"],
        "raises": 2,
        "label": "for feats of endurance",
    }],
    "worker_authority_trouble": [{
        "roll_keys": ["skill:sincerity", "skill:tact"],
        "raises": 5,
        "label": "when avoiding trouble with an authority figure",
        "open_roll": True,
    }],

    # ---- Merchant ----
    "merchant_sincerity": [{
        "roll_keys": ["skill:sincerity"],
        "raises": 2,
        "label": "relating to your business",
    }],
    "merchant_interrogation": [{
        "roll_keys": ["skill:interrogation"],
        "raises": 2,
        "label": "relating to your business",
    }],
    "merchant_investigation": [{
        "roll_keys": ["skill:investigation"],
        "raises": 4,
        "label": "relating to your business",
    }],
    "merchant_bragging_precepts": [
        {
            "roll_keys": ["skill:bragging", "skill:precepts"],
            "raises": 3,
            "label": "relating to your business experience",
        },
        {
            "roll_keys": ["skill:bragging", "skill:precepts"],
            "raises": 4,
            "label": "relating to your business experience, contested",
        },
    ],
    "merchant_contested_commerce": [{
        "roll_keys": ["skill:commerce"],
        "raises": 2,
        "label": "contested, when your commerce skill is at least your opponent's",
    }],
    "merchant_culture_gifts": [{
        "roll_keys": ["skill:culture"],
        "raises": 4,
        "label": "for the purpose of purchasing gifts",
    }],
    "merchant_heraldry": [{
        "roll_keys": ["skill:heraldry"],
        "raises": 5,
        "label": "for knowing your customers and their families",
    }],
    "merchant_law": [{
        "roll_keys": ["skill:law"],
        "raises": 3,
        "label": "relating to your business",
    }],
}


# Import-time guard against a typo in the static data above. Fires only at
# dev time if someone mistypes an id; a live app either imports cleanly or
# does not start at all.
_seen_ability_ids: List[str] = [
    a.id for p in PROFESSIONS.values() for a in p.abilities
]
if len(_seen_ability_ids) != len(set(_seen_ability_ids)):  # pragma: no cover
    raise ValueError("duplicate profession ability id in PROFESSIONS")
for _aid in PROFESSION_ABILITY_BONUSES:  # pragma: no cover
    if _aid not in PROFESSION_ABILITIES:
        raise ValueError(f"PROFESSION_ABILITY_BONUSES references unknown ability {_aid}")
for _aid in PROFESSION_ALTERNATIVE_BONUSES:  # pragma: no cover
    if _aid not in PROFESSION_ABILITIES:
        raise ValueError(
            f"PROFESSION_ALTERNATIVE_BONUSES references unknown ability {_aid}"
        )
for _p in PROFESSIONS.values():  # pragma: no cover
    if [a.ordinal for a in _p.abilities] != list(range(1, len(_p.abilities) + 1)):
        raise ValueError(f"profession {_p.id} has non-sequential ability ordinals")
if PROFESSION_CHARACTER_TYPE in PROFESSIONS or PROFESSION_CHARACTER_TYPE in SCHOOLS:  # pragma: no cover
    raise ValueError(
        "PROFESSION_CHARACTER_TYPE collides with a school or profession id"
    )
for _p in PROFESSIONS.values():  # pragma: no cover
    if _p.availability not in ("available", "preview", "hidden"):
        raise ValueError(f"profession {_p.id} has an unknown availability")


PROFESSIONS_FOR_PICKER = [
    (p.name, p) for p in PROFESSIONS.values()
]


ALL_DATA = {
    "rings": RING_NAMES,
    "skills": SKILLS,
    "school_knacks": SCHOOL_KNACKS,
    "schools": SCHOOLS,
    "advantages": ADVANTAGES,
    "disadvantages": DISADVANTAGES,
    "spells": SPELLS,
    "spells_by_element": SPELLS_BY_ELEMENT,
    "schools_by_category": SCHOOLS_BY_CATEGORY,
    "combat_reference": COMBAT_REFERENCE,
    "professions": PROFESSIONS,
}


# Canonical clan colors used by the character-art generation prompt
# builder (Phase 7+). The dropdown order in the mad-libs UI matches
# the order of this dict; 'Wasp' is the default selection because
# this is the Wasp campaign (a Wasp-clan character often trained at a
# school belonging to another clan, so auto-detecting from the
# character's school would be wrong more often than right).
CLAN_COLORS = {
    'Crab': 'dark blue and light gray',
    'Crane': 'light blue and white / silver',
    'Dragon': 'gold and dark green',
    'Lion': 'yellow and brown',
    'Phoenix': 'red and orange',
    'Scorpion': 'black and dark red',
    'Unicorn': 'purple and white with gold trim',
    'Imperial': 'dark green with gold trim and fine chrysanthemum embroidery',
    'Sparrow': 'dun brown and black',
    'Fox': 'green and silver',
    'Wasp': 'black and gold',
    'Dragonfly': 'blue, brown, and gold',
    'Hare': 'red and white',
}
