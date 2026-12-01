"""Tests for effective Honor/Rank/Recognition computation with advantage modifiers."""

from app.services.status import compute_effective_status, EffectiveStatus
from tests.conftest import make_character_data


class TestBaseStatus:
    def test_no_advantages_no_modifiers(self):
        data = make_character_data(rank=2.0, recognition=2.0, honor=2.0)
        status = compute_effective_status(data)
        assert status.rank == 2.0
        assert status.recognition == 2.0
        assert status.rank_modifiers == []

    def test_stipend_base(self):
        data = make_character_data()
        status = compute_effective_status(data)
        assert status.stipend == 16  # campaign base rank 4 -> 4^2

    def test_stipend_ignores_actual_rank(self):
        data = make_character_data(rank=7.5)
        status = compute_effective_status(data)
        assert status.stipend == 16  # still 4^2, actual rank doesn't matter


class TestGMAwardedReputation:
    def test_gm_good_reputation_adds_rank_and_recognition(self):
        """A GM-awarded Good Reputation in rank_recognition_awards adds the
        same modifiers as the checkbox version, with the source text."""
        data = make_character_data()
        data["rank_recognition_awards"] = [
            {"id": "a1", "type": "good_reputation", "rank_delta": 0,
             "recognition_delta": 0, "source": "heroism at White Stag"},
        ]
        status = compute_effective_status(data)
        assert any(
            m["value"] == 2.0 and "heroism at White Stag" in m["source"]
            for m in status.rank_modifiers
        )
        assert any(
            m["value"] == 1.0 and "heroism at White Stag" in m["source"]
            for m in status.recognition_modifiers
        )

    def test_gm_bad_reputation_adds_rank_and_recognition(self):
        data = make_character_data()
        data["rank_recognition_awards"] = [
            {"id": "a1", "type": "bad_reputation", "rank_delta": 0,
             "recognition_delta": 0, "source": "cowardice at the bridge"},
        ]
        status = compute_effective_status(data)
        assert any(
            m["value"] == -1.5 and "cowardice" in m["source"]
            for m in status.rank_modifiers
        )

    def test_multiple_gm_reputations_stack(self):
        data = make_character_data()
        data["rank_recognition_awards"] = [
            {"id": "a1", "type": "good_reputation", "rank_delta": 0,
             "recognition_delta": 0, "source": "valor"},
            {"id": "a2", "type": "good_reputation", "rank_delta": 0,
             "recognition_delta": 0, "source": "diplomacy"},
        ]
        status = compute_effective_status(data)
        good_rank = [m for m in status.rank_modifiers if "Good Reputation" in m["source"]]
        assert len(good_rank) == 2

    def test_numeric_award_does_not_add_reputation_modifier(self):
        data = make_character_data()
        data["rank_recognition_awards"] = [
            {"id": "a1", "type": "rank_recognition", "rank_delta": 1.0,
             "recognition_delta": 0.5, "source": "promotion"},
        ]
        status = compute_effective_status(data)
        assert not any("promotion" in m.get("source", "") for m in status.rank_modifiers)


class TestGoodReputation:
    def test_recognition_plus_1(self):
        data = make_character_data(
            recognition=2.0, rank=2.0, advantages=["good_reputation"]
        )
        status = compute_effective_status(data)
        assert any(
            m["context"] == "for identification" and m["field"] == "recognition"
            for m in status.recognition_modifiers
        )

    def test_rank_plus_2_with_familiar(self):
        data = make_character_data(rank=2.0, advantages=["good_reputation"])
        status = compute_effective_status(data)
        assert any(
            m["context"] == "with those familiar with your reputation"
            and m["value"] == 2.0
            for m in status.rank_modifiers
        )


class TestImperialFavor:
    def test_rank_plus_3_imperial_family(self):
        data = make_character_data(rank=2.0, advantages=["imperial_favor"])
        status = compute_effective_status(data)
        assert any(
            "Imperial family" in m["context"] and m["value"] == 3.0
            for m in status.rank_modifiers
        )

    def test_recognition_plus_3_imperial_family(self):
        data = make_character_data(
            recognition=2.0, rank=2.0, advantages=["imperial_favor"]
        )
        status = compute_effective_status(data)
        assert any(
            "Imperial family" in m["context"] and m["value"] == 3.0
            for m in status.recognition_modifiers
        )

    def test_rank_plus_1_imperial_post(self):
        data = make_character_data(rank=2.0, advantages=["imperial_favor"])
        status = compute_effective_status(data)
        assert any(
            "Imperial post" in m["context"] and m["value"] == 1.0
            for m in status.rank_modifiers
        )


class TestBadReputation:
    def test_recognition_plus_1_identification(self):
        data = make_character_data(
            recognition=2.0, rank=2.0, disadvantages=["bad_reputation"]
        )
        status = compute_effective_status(data)
        assert any(
            m["context"] == "for identification" and m["field"] == "recognition"
            for m in status.recognition_modifiers
        )

    def test_rank_minus_1_5_with_aware(self):
        data = make_character_data(rank=2.0, disadvantages=["bad_reputation"])
        status = compute_effective_status(data)
        assert any(
            m["value"] == -1.5 for m in status.rank_modifiers
        )


class TestWealthy:
    def test_wealthy_no_stipend_effect(self):
        """Wealthy is disabled for Wasp campaign — no stipend impact."""
        data = make_character_data(advantages=["wealthy"])
        status = compute_effective_status(data)
        assert status.stipend == 16  # still campaign base


class TestPoor:
    def test_poor_no_stipend_effect(self):
        """Poor is disabled for Wasp campaign — no stipend impact."""
        data = make_character_data(disadvantages=["poor"])
        status = compute_effective_status(data)
        assert status.stipend == 16  # still campaign base


class TestHouseholdWealth:
    def test_household_wealth_stipend(self):
        data = make_character_data(campaign_advantages=["household_wealth"])
        status = compute_effective_status(data)
        assert status.stipend == 100  # 10^2

    def test_household_wealth_with_merchant_below_4th_dan(self):
        data = make_character_data(
            school="merchant", campaign_advantages=["household_wealth"]
        )
        status = compute_effective_status(data)
        assert status.stipend == 100  # 10^2 (no +5, below 4th Dan)

    def test_household_wealth_with_merchant_at_4th_dan(self):
        data = make_character_data(
            school="merchant",
            campaign_advantages=["household_wealth"],
            knacks={"discern_honor": 4, "oppose_knowledge": 4, "worldliness": 4},
        )
        status = compute_effective_status(data)
        assert status.stipend == 225  # (10+5)^2

    def test_household_wealth_with_shosuro_actor_below_4th_dan(self):
        data = make_character_data(
            school="shosuro_actor", campaign_advantages=["household_wealth"]
        )
        status = compute_effective_status(data)
        assert status.stipend == 100  # 10^2 (no +5, below 4th Dan)

    def test_household_wealth_with_shosuro_actor_at_4th_dan(self):
        data = make_character_data(
            school="shosuro_actor",
            campaign_advantages=["household_wealth"],
            knacks={"athletics": 4, "discern_honor": 4, "pontificate": 4},
        )
        status = compute_effective_status(data)
        assert status.stipend == 100  # 10^2: Shosuro 4th Dan no longer raises the stipend


class TestMerchantStipend:
    def test_merchant_school_stipend_below_4th_dan(self):
        data = make_character_data(school="merchant")
        # Default knacks are rank 1 (dan=1), stipend bonus should NOT apply
        status = compute_effective_status(data)
        assert status.stipend == 16  # 4^2 (no +5 bonus)

    def test_merchant_school_stipend_at_4th_dan(self):
        data = make_character_data(
            school="merchant",
            knacks={"discern_honor": 4, "oppose_knowledge": 4, "worldliness": 4},
        )
        status = compute_effective_status(data)
        assert status.stipend == 81  # (4+5)^2

    def test_shosuro_actor_stipend_below_4th_dan(self):
        data = make_character_data(school="shosuro_actor")
        status = compute_effective_status(data)
        assert status.stipend == 16  # 4^2 (no +5 bonus)

    def test_shosuro_actor_stipend_at_4th_dan(self):
        data = make_character_data(
            school="shosuro_actor",
            knacks={"athletics": 4, "discern_honor": 4, "pontificate": 4},
        )
        status = compute_effective_status(data)
        assert status.stipend == 16  # 4^2: Shosuro 4th Dan no longer raises the stipend


class TestStipendModifiers:
    def test_base_has_modifier(self):
        data = make_character_data()
        status = compute_effective_status(data)
        assert len(status.stipend_modifiers) >= 1
        assert status.stipend_modifiers[0]["source"] == "Wasp campaign base"

    def test_household_wealth_modifier(self):
        data = make_character_data(campaign_advantages=["household_wealth"])
        status = compute_effective_status(data)
        sources = [m["source"] for m in status.stipend_modifiers]
        assert "Household Wealth" in sources

    def test_school_modifier(self):
        data = make_character_data(
            school="merchant",
            knacks={"discern_honor": 4, "oppose_knowledge": 4, "worldliness": 4},
        )
        status = compute_effective_status(data)
        sources = [m["source"] for m in status.stipend_modifiers]
        assert "Merchant (4th Dan)" in sources

    def test_no_school_modifier_below_4th_dan(self):
        data = make_character_data(school="merchant")
        status = compute_effective_status(data)
        sources = [m["source"] for m in status.stipend_modifiers]
        assert not any("Merchant" in s for s in sources)


class TestCombined:
    def test_multiple_rank_modifiers(self):
        data = make_character_data(
            rank=2.0,
            advantages=["good_reputation", "imperial_favor"],
        )
        status = compute_effective_status(data)
        # Should have modifiers from both
        assert len(status.rank_modifiers) >= 3  # good_rep(+2) + imperial(+3, +1)


class TestStatusPills:
    """``rank_pills()`` and ``recognition_pills()`` collapse the per-source
    modifier list into one entry per short_label with summed values. Two
    Good Reputation awards yield a single ``+2 identification`` pill,
    not two separate ``+1`` pills."""

    def test_pills_collapse_same_label(self):
        data = make_character_data(
            rank_recognition_awards=[
                {"type": "good_reputation", "source": "Saved a village",
                 "recognition_delta": 1.0, "rank_delta": 2.0},
                {"type": "good_reputation", "source": "Outwitted a courtier",
                 "recognition_delta": 1.0, "rank_delta": 2.0},
            ],
        )
        status = compute_effective_status(data)
        rec_pills = status.recognition_pills()
        rank_pills = status.rank_pills()
        # Two Good Rep awards share short_label='identification' for
        # recognition and 'reputation' for rank.
        assert len(rec_pills) == 1
        assert rec_pills[0] == {"short_label": "identification", "value": 2.0}
        assert len(rank_pills) == 1
        assert rank_pills[0] == {"short_label": "reputation", "value": 4.0}

    def test_imperial_favor_pills_combine_into_for_imperials(self):
        """Imperial Favor's ``imperial family`` (+3) and ``imperial
        post`` (+1) modifiers collapse into a single ``for Imperials``
        (+4) pill on the View Sheet's collapsed status line. The
        expanded breakdown still surfaces each context separately
        (see ``rank_modifiers`` / ``recognition_modifiers`` below)."""
        data = make_character_data(advantages=["imperial_favor"])
        status = compute_effective_status(data)
        assert status.rank_pills() == [
            {"short_label": "for Imperials", "value": 4.0},
        ]
        assert status.recognition_pills() == [
            {"short_label": "for Imperials", "value": 4.0},
        ]
        # The raw modifier list (used by the expanded view) still has
        # two distinct entries per axis so the breakdown can show the
        # per-context detail.
        rank_short_labels = sorted(m["short_label"] for m in status.rank_modifiers)
        assert rank_short_labels == ["imperial family", "imperial post"]
        rank_contexts = sorted(m["context"] for m in status.rank_modifiers)
        assert rank_contexts == [
            "with Imperial family members",
            "with Imperial post holders",
        ]

    def test_imperial_favor_and_disdain_net_in_for_imperials_pill(self):
        """A party member's Imperial Disdain (-1.0) shares the same
        ``for Imperials`` pill key as the character's own Imperial
        Favor (+4.0), so the collapsed pill nets to +3.0."""
        data = make_character_data(advantages=["imperial_favor"])
        party = [{
            "name": "Tetsuro", "school": "akodo_bushi", "dan": 1,
            "advantages": [], "disadvantages": [],
            "campaign_advantages": [],
            "campaign_disadvantages": ["imperial_disdain"],
        }]
        status = compute_effective_status(data, party_members=party)
        assert status.rank_pills() == [
            {"short_label": "for Imperials", "value": 3.0},
        ]

    def test_pills_empty_when_no_modifiers(self):
        data = make_character_data()
        status = compute_effective_status(data)
        assert status.rank_pills() == []
        assert status.recognition_pills() == []

    def test_highest_regard_adds_for_wasp_pill(self):
        """Highest Regard (campaign) adds +2.0 to Rank and Recognition
        when dealing with Wasp samurai. The pill label is ``for Wasp``
        and the expanded breakdown spells out the context."""
        data = make_character_data(
            campaign_advantages=["highest_regard"],
        )
        status = compute_effective_status(data)
        assert status.rank_pills() == [
            {"short_label": "for Wasp", "value": 2.0},
        ]
        assert status.recognition_pills() == [
            {"short_label": "for Wasp", "value": 2.0},
        ]
        # Expanded view: the raw modifier carries the full context and
        # a per-source label.
        rank_mod = next(
            m for m in status.rank_modifiers if m["source"] == "Highest Regard"
        )
        assert rank_mod["context"] == "with other Wasp samurai"
        assert rank_mod["value"] == 2.0

    def test_minor_clan_major_ally_mantis_pill(self):
        data = make_character_data(
            campaign_advantages=["minor_clan_major_ally_mantis"],
        )
        status = compute_effective_status(data)
        assert status.rank_pills() == [
            {"short_label": "for Mantis", "value": 3.0},
        ]
        assert status.recognition_pills() == [
            {"short_label": "for Mantis", "value": 3.0},
        ]
        rank_mod = next(
            m for m in status.rank_modifiers
            if m["source"] == "Minor Clan Major Ally: Mantis"
        )
        assert rank_mod["context"] == "with members of the Mantis clan"

    def test_minor_clan_major_ally_fox_pill(self):
        data = make_character_data(
            campaign_advantages=["minor_clan_major_ally_fox"],
        )
        status = compute_effective_status(data)
        assert status.rank_pills() == [
            {"short_label": "for Fox", "value": 3.0},
        ]

    def test_minor_clan_major_ally_sparrow_pill(self):
        data = make_character_data(
            campaign_advantages=["minor_clan_major_ally_sparrow"],
        )
        status = compute_effective_status(data)
        assert status.rank_pills() == [
            {"short_label": "for Sparrow", "value": 3.0},
        ]

    def test_highest_regard_and_minor_clan_combine_into_two_pills(self):
        """A character with both Highest Regard and a Minor Clan Major
        Ally surfaces two distinct pills (no merging - different clans).
        The multi-pill format ('+N for X, +M for Y') is then used by
        the template."""
        data = make_character_data(
            campaign_advantages=[
                "highest_regard",
                "minor_clan_major_ally_mantis",
            ],
        )
        status = compute_effective_status(data)
        pills = status.rank_pills()
        assert {"short_label": "for Wasp", "value": 2.0} in pills
        assert {"short_label": "for Mantis", "value": 3.0} in pills
        assert len(pills) == 2

    def test_group_effect_pill_uses_effect_category_label(self):
        """Family Reckoning from a party member surfaces in the pills
        as the category label ``Family Reckoning`` (no name prefix).
        Multiple sources combine on this label."""
        data = make_character_data(name="Mine")
        party = [{
            "name": "Bob", "school": "akodo_bushi", "dan": 1,
            "advantages": [], "disadvantages": [],
            "campaign_advantages": ["family_reckoning_righteous_sting"],
            "campaign_disadvantages": [],
        }]
        status = compute_effective_status(data, party_members=party)
        pills = status.rank_pills()
        labels = [p["short_label"] for p in pills]
        assert labels == ["Family Reckoning"]

    def test_family_reckoning_self_gets_double_value(self):
        """The taker of Family Reckoning gets +/-2.0 to their own Rank
        (not +/-1.0); other party members get +/-1.0."""
        data = make_character_data(
            name="Self",
            campaign_advantages=["family_reckoning_righteous_sting"],
        )
        status = compute_effective_status(data)
        pills = status.rank_pills()
        assert pills == [{"short_label": "Family Reckoning", "value": 2.0}]

    def test_family_reckoning_sources_combine_and_cancel(self):
        """Multiple party members contributing to the same category get
        their values summed in the top-line pill view. If the sum is 0
        the pill is dropped (e.g. one Righteous +1 and one Venomous -1
        from different party members cancel out for an uninvolved third
        character). The cancellation is summary-only: the raw modifier
        list keeps both entries so the expanded breakdown still shows
        each contributor individually."""
        data = make_character_data(name="Third")
        party = [
            {"name": "Alice", "school": "akodo_bushi", "dan": 1,
             "advantages": [], "disadvantages": [],
             "campaign_advantages": ["family_reckoning_righteous_sting"],
             "campaign_disadvantages": []},
            {"name": "Bob", "school": "akodo_bushi", "dan": 1,
             "advantages": [], "disadvantages": [],
             "campaign_advantages": [],
             "campaign_disadvantages": ["family_reckoning_venomous_sting"]},
        ]
        status = compute_effective_status(data, party_members=party)
        # Top-line pills cancel out.
        assert status.rank_pills() == []
        # But the raw modifier list keeps both entries so the expanded
        # breakdown can attribute the +1 and -1 to their owners.
        fr_mods = [m for m in status.rank_modifiers
                   if "Family Reckoning" in m["source"]]
        assert len(fr_mods) == 2
        values = sorted(m["value"] for m in fr_mods)
        assert values == [-1.0, 1.0]
        sources = {m["source"] for m in fr_mods}
        assert any("Alice" in s for s in sources)
        assert any("Bob" in s for s in sources)

    def test_imperial_disdain_label_is_for_imperials(self):
        """Imperial Disdain's pill is labelled ``for Imperials`` (no
        per-source ``Tetsuro's imperial post`` prefixing)."""
        data = make_character_data(name="Self")
        party = [{
            "name": "Tetsuro", "school": "akodo_bushi", "dan": 1,
            "advantages": [], "disadvantages": [],
            "campaign_advantages": [],
            "campaign_disadvantages": ["imperial_disdain"],
        }]
        status = compute_effective_status(data, party_members=party)
        pills = status.rank_pills()
        assert pills == [{"short_label": "for Imperials", "value": -1.0}]


class TestPeasantborn:
    """Peasantborn (campaign disadvantage) floors the character's effective
    Rank to 0 against any samurai-born person in court / government
    contexts. The modifier carries ``value = -rank`` so the single-pill
    absolute display computes to 0."""

    def test_peasantborn_adds_rank_modifier(self):
        data = make_character_data(
            rank=2.0, campaign_disadvantages=["peasantborn"],
        )
        status = compute_effective_status(data)
        peas = [m for m in status.rank_modifiers if m["source"] == "Peasantborn"]
        assert len(peas) == 1
        # Delta brings absolute rank to 0 (base + value).
        assert peas[0]["value"] == -2.0
        assert peas[0]["short_label"] == "in court"

    def test_peasantborn_pill_value_clamps_to_zero(self):
        """For any base rank the Peasantborn pill's ``character.rank +
        p.value`` lands on 0, so the rank widget can render "(0 in
        court)"."""
        for base_rank in (1.0, 2.0, 5.5, 7.5):
            data = make_character_data(
                rank=base_rank, campaign_disadvantages=["peasantborn"],
            )
            status = compute_effective_status(data)
            pills = status.rank_pills()
            assert pills == [{"short_label": "in court", "value": -base_rank}]
            assert base_rank + pills[0]["value"] == 0

    def test_peasantborn_description_names_the_character(self):
        """The bullet text interpolates the character's name in the
        prescribed sentence, which the template renders verbatim in the
        expanded modifier list."""
        data = make_character_data(
            name="Tsuruchi Hito",
            campaign_disadvantages=["peasantborn"],
        )
        status = compute_effective_status(data)
        peas = next(m for m in status.rank_modifiers if m["source"] == "Peasantborn")
        assert peas["description"] == (
            "Tsuruchi Hito is never considered to be of peer "
            "standing with any samurai-born person."
        )

    def test_peasantborn_description_falls_back_when_name_missing(self):
        """If the character has no name yet (mid-creation drafts), the
        description still reads sensibly with a generic stand-in."""
        data = make_character_data(
            name="", campaign_disadvantages=["peasantborn"],
        )
        status = compute_effective_status(data)
        peas = next(m for m in status.rank_modifiers if m["source"] == "Peasantborn")
        assert peas["description"].startswith("this character is never considered")

    def test_peasantborn_only_affects_rank(self):
        """Peasantborn is a Rank-axis effect; it does not touch
        Recognition or Honor."""
        data = make_character_data(campaign_disadvantages=["peasantborn"])
        status = compute_effective_status(data)
        assert all(m["source"] != "Peasantborn" for m in status.recognition_modifiers)
        assert all(m["source"] != "Peasantborn" for m in status.honor_modifiers)

    def test_peasantborn_absent_when_not_set(self):
        data = make_character_data()
        status = compute_effective_status(data)
        assert all(m["source"] != "Peasantborn" for m in status.rank_modifiers)


class TestSchoolRingMinimum:
    def test_school_ring_min_3_in_validation(self):
        """School ring cannot be lowered below 3."""
        from app.services.xp import validate_character
        data = make_character_data(
            rings={"Air": 2, "Fire": 2, "Earth": 2, "Water": 2, "Void": 2},
            school_ring_choice="Water",
        )
        errors = validate_character(data)
        assert any("school ring" in e.lower() or ("Water" in e and "below" in e) for e in errors)


class TestXpBudgetDisplay:
    def test_disadvantage_xp_separate(self):
        """Total XP breakdown should separate disadvantage XP from budget."""
        from app.services.xp import calculate_total_xp
        data = make_character_data(
            disadvantages=["proud", "vain"],  # 2 + 2 = 4 XP
            skills={"bragging": 2},  # 4 XP
        )
        result = calculate_total_xp(data)
        assert result["disadvantages"] == -4
        # The "spent" (before disadvantages) should be computable
        spent_before_dis = result["total"] - result["disadvantages"]
        assert spent_before_dis == 4  # just the skill cost


class TestMoneyState:
    """``compute_money_state`` derives the player-visible money snapshot
    from the stipend + persisted ledger. The locked Spring equinox
    disbursal is computed dynamically from current stipend, not stored
    in the ledger."""

    def test_initial_disbursal_keeps_zeni_precision(self):
        from app.services.status import spring_disbursal_amount
        # Wasp campaign base is 4th rank -> 16 koku/year. 16/4 = 4.0.
        assert spring_disbursal_amount(16) == 4.0
        # 81-koku stipend disburses 81/4 = 20.25 koku - a quarter of a
        # whole koku is exact at zeni (hundredth) precision, so nothing
        # is rounded away.
        assert spring_disbursal_amount(81) == 20.25
        # Boundary: 80 / 4 = 20 exactly.
        assert spring_disbursal_amount(80) == 20.0
        # Stipend of 0 or negative: defensive zero.
        assert spring_disbursal_amount(0) == 0.0
        assert spring_disbursal_amount(-5) == 0.0

    def test_round_to_hundredth_half_up_examples(self):
        """The user-facing rule is "1.655 rounds to 1.66, 1.654 rounds
        to 1.65" - i.e. half-up, not banker's rounding. ``round(1.005,
        2)`` in stdlib Python returns 1.0 because of float
        representation; the project's helper must give 1.01."""
        from app.services.status import round_to_hundredth
        assert round_to_hundredth(1.655) == 1.66
        assert round_to_hundredth(1.654) == 1.65
        assert round_to_hundredth(0.005) == 0.01
        assert round_to_hundredth(0.004) == 0.0
        # Float-representation traps: naive x*100 lands just below the
        # .5 boundary for these, which would round them down.
        assert round_to_hundredth(1.005) == 1.01
        assert round_to_hundredth(8.285) == 8.29
        # Tenth-koku (bu) and hundredth-koku (zeni) values stay put.
        assert round_to_hundredth(1.6) == 1.6
        assert round_to_hundredth(20.25) == 20.25
        assert round_to_hundredth(0) == 0.0

    def test_locked_entry_always_present_at_front(self):
        from app.services.status import (
            SPRING_DISBURSAL_ID, SPRING_DISBURSAL_LABEL, compute_money_state,
        )
        state = compute_money_state(81, [])
        assert state["entries"][0]["id"] == SPRING_DISBURSAL_ID
        assert state["entries"][0]["label"] == SPRING_DISBURSAL_LABEL
        assert state["entries"][0]["kind"] == "income"
        assert state["entries"][0]["amount"] == 20.25
        assert state["entries"][0]["locked"] is True

    def test_locked_entry_present_even_when_ledger_has_other_entries(self):
        from app.services.status import compute_money_state
        ledger = [
            {"id": "a", "kind": "income", "label": "Sold a horse",
             "amount": 10},
        ]
        state = compute_money_state(81, ledger)
        # Locked entry comes first; user entry follows.
        assert state["entries"][0]["locked"] is True
        assert state["entries"][1]["id"] == "a"
        assert state["entries"][1]["locked"] is False

    def test_on_hand_includes_initial_plus_income_minus_expenses(self):
        from app.services.status import compute_money_state
        ledger = [
            {"id": "a", "kind": "income", "label": "Bounty payout", "amount": 30},
            {"id": "b", "kind": "expense", "label": "Inn", "amount": 5},
            {"id": "c", "kind": "expense", "label": "Provisions", "amount": 8},
            {"id": "d", "kind": "income", "label": "Sold a sword", "amount": 12},
        ]
        # Stipend 81 -> disbursal 20.25. 20.25 + 30 - 5 - 8 + 12 = 49.25.
        state = compute_money_state(81, ledger)
        assert state["on_hand"] == 49.25

    def test_on_hand_handles_fractional_amounts_without_float_drift(self):
        """A long ledger of zeni must sum cleanly. Accumulating in
        hundredth-koku integer units (rather than via float addition)
        prevents the classic 0.1 + 0.2 != 0.3 drift."""
        from app.services.status import compute_money_state
        ledger = [
            {"id": "a", "kind": "expense", "label": "rice", "amount": 0.07}
            for _ in range(10)
        ]
        # Stipend 16 -> disbursal 4.0. Ten 0.07-koku expenses = 0.7.
        # On-hand = 3.3 exactly.
        state = compute_money_state(16, ledger)
        assert state["on_hand"] == 3.3

    def test_fractional_amount_persists_at_zeni_precision(self):
        """A 1.64-koku entry survives intact (zeni are tracked), while
        a 1.644 rounds to 1.64 on ingest so the ledger never
        accumulates sub-zeni (sen) precision."""
        from app.services.status import compute_money_state
        ledger = [
            {"id": "a", "kind": "expense", "label": "rice", "amount": 1.64},
            {"id": "b", "kind": "expense", "label": "sake", "amount": 1.644},
        ]
        state = compute_money_state(16, ledger)
        assert state["entries"][1]["amount"] == 1.64
        assert state["entries"][2]["amount"] == 1.64

    def test_empty_ledger_on_hand_equals_disbursal(self):
        from app.services.status import compute_money_state
        state = compute_money_state(81, [])
        assert state["on_hand"] == 20.25

    def test_none_ledger_treated_as_empty(self):
        """SQLAlchemy can hand us ``None`` for a JSON column that was
        never written; the helper must not raise."""
        from app.services.status import compute_money_state
        state = compute_money_state(81, None)
        assert state["on_hand"] == 20.25
        assert len(state["entries"]) == 1

    def test_malformed_entries_are_skipped(self):
        """Defensive: bad shapes inside the JSON column shouldn't
        crash the renderer. Non-dicts, unknown ``kind`` values,
        non-numeric amounts, and negative amounts are dropped."""
        from app.services.status import compute_money_state
        ledger = [
            "not a dict",
            {"id": "x", "kind": "transfer", "label": "bad kind", "amount": 5},
            {"id": "y", "kind": "income", "label": "bad amt", "amount": "abc"},
            {"id": "z", "kind": "expense", "label": "negative", "amount": -10},
            {"id": "zz", "kind": "income", "label": "zero", "amount": 0},
            {"id": "ok", "kind": "income", "label": "real", "amount": 7},
        ]
        state = compute_money_state(81, ledger)
        # Only the locked entry + the well-formed user entry are present.
        assert len(state["entries"]) == 2
        assert state["entries"][1]["id"] == "ok"
        # On-hand: 20.25 + 7 = 27.25.
        assert state["on_hand"] == 27.25

    def test_missing_id_gets_synthesized(self):
        """Entries persisted before id-stamping (if any) survive by
        getting a fresh id rather than disappearing."""
        from app.services.status import compute_money_state
        ledger = [
            {"kind": "income", "label": "Old entry", "amount": 5},
        ]
        state = compute_money_state(81, ledger)
        assert len(state["entries"]) == 2
        assert state["entries"][1]["id"]
        assert state["entries"][1]["label"] == "Old entry"

    def test_non_string_label_collapses_to_empty(self):
        """Defensive: a corrupt persistent value (e.g. ``label=None``)
        renders as an empty label rather than crashing the template."""
        from app.services.status import compute_money_state
        ledger = [{"id": "x", "kind": "income", "label": None, "amount": 5}]
        state = compute_money_state(81, ledger)
        assert state["entries"][1]["label"] == ""

    def test_kind_must_be_income_or_expense(self):
        """Unknown ``kind`` strings are dropped, not treated as income
        or expense."""
        from app.services.status import compute_money_state
        ledger = [
            {"id": "x", "kind": "loot", "label": "weird", "amount": 100},
        ]
        state = compute_money_state(81, ledger)
        # Only the locked entry survives.
        assert len(state["entries"]) == 1
        assert state["on_hand"] == 20.25

    def test_public_money_state_strips_private_fields(self):
        """``public_money_state`` is the view shown to non-editors:
        stipend only, no on-hand and no ledger entries (which would
        leak cash flow on top of the public stipend)."""
        from app.services.status import compute_money_state, public_money_state
        ledger = [
            {"id": "a", "kind": "income", "label": "Bounty", "amount": 30},
            {"id": "b", "kind": "expense", "label": "Inn", "amount": 5},
        ]
        full = compute_money_state(81, ledger)
        public = public_money_state(full)
        assert public == {"stipend": 81}
        assert "on_hand" not in public
        assert "entries" not in public

    def test_public_money_state_defaults_missing_stipend_to_zero(self):
        """Defensive: a bad call with a state dict that lacks
        ``stipend`` produces ``{stipend: 0}`` rather than raising."""
        from app.services.status import public_money_state
        assert public_money_state({}) == {"stipend": 0}

    def test_new_ledger_entry_carries_unique_id(self):
        from app.services.status import new_ledger_entry
        a = new_ledger_entry("income", "Sold a horse", 10)
        b = new_ledger_entry("income", "Sold a horse", 10)
        assert a["id"] and b["id"] and a["id"] != b["id"]
        assert a["kind"] == "income"
        assert a["label"] == "Sold a horse"
        assert a["amount"] == 10.0

    def test_new_ledger_entry_rounds_amount_to_zeni(self):
        """The helper rounds half-up so a 1.655 input persists as 1.66,
        matching the rule the modal echoes to the user. Amounts that
        are already whole zeni pass through untouched."""
        from app.services.status import new_ledger_entry
        assert new_ledger_entry("expense", "rice", 1.655)["amount"] == 1.66
        assert new_ledger_entry("expense", "rice", 1.654)["amount"] == 1.65
        assert new_ledger_entry("expense", "rice", 1.65)["amount"] == 1.65
