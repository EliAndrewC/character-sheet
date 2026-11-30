# E2E Clicktest Feature Coverage

Every interactive UI feature should have at least one clicktest. This file tracks coverage.
When adding a feature, add lines here first (marked `[ ]`). After writing the clicktest, mark `[x]` with the test reference.

---

## Suite stability notes

The full suite (`pytest tests/e2e/ --browser chromium`) takes ~37 min on the
sandbox dev container and runs cleanly (750 passed). Several tests in
`test_school_abilities.py` were historically flaky under full-suite load
because they read snapshot DOM/Alpine state (e.g. `is_visible()`,
`text_content()`) immediately after triggering an async Alpine reactivity
update. Where a flake was reproduced, the fix was to replace the snapshot
read with a `wait_for(state='visible'|'hidden')` or `wait_for_function`
poll that gives Alpine a chance to drain. Most short timeouts in
`test_school_abilities.py`, `test_iaijutsu_duel.py`, `test_tracking.py`,
and `test_tracking_advanced.py` were bumped from 1-3s to 10s for the same
reason. When adding a new clicktest, prefer `wait_for_function` over a
fixed `wait_for_timeout`, and avoid `page.locator(...).is_visible()` /
`text_content()` immediately after an Alpine state change unless you
also wait for the post-update DOM to settle.

### Full-suite run at end of Read-only Roll Mode rollout (Phase 8)

Final result: **942 passed, 3 skipped, 2 xpassed, 3 failed in 48:51.**
The three failures were:

- `test_permissions.py::test_tracking_buttons_hidden_for_nonadmin` -
  asserted the pre-Phase-2 invariant (no +/- buttons for non-editors).
  Phases 2-4 of the Read-only Roll Mode rollout un-gated those
  controls on purpose: non-editors now drive rolls locally, with the
  Phase 1 save shim short-circuiting /track and the backend 403 as the
  defence-in-depth layer. Test renamed to
  `test_tracking_buttons_local_only_for_nonadmin` and rewritten to
  assert the new contract (buttons render, banner partial in DOM,
  `canEdit=false`). Fixed.

- `test_readonly_rolls.py::test_non_editor_ally_conviction_no_persist` -
  the session-scoped live-server DB carried stale Dan-5 priests in
  Tuesday Group from earlier tests, and this test previously selected
  `priest-conviction-allies[0]`. Under full-suite load the first entry
  could be one of those stale priests rather than the one the test
  had just created. Hardened to find our priest by name
  ("Phase7 Priest"). Passes in isolation and should now be stable
  under load.

- `test_responsive.py::test_sheet_no_horizontal_overflow_across_widths`
  at tablet width (768px). The Stipend tooltip renders with
  `absolute left-0 w-64` and overflows by ~25px when its parent lands
  near the right edge of the viewport. Bisected to commit `fbf000c`
  ("tweaks based on Craig's feedback"), which predates the Phase 1
  work - this is a pre-existing regression, not caused by the
  Read-only Roll Mode implementation. Left untouched; fix candidates:
  add `max-w-[calc(100vw-2rem)]` to the tooltip, or flip to
  `right-0` on the rightmost column.

---

## Navigation (base.html)

- [x] Homepage loads → `test_smoke.py::test_homepage_loads`
- [x] "New Character" button creates character and redirects to edit → `test_create_character.py::test_create_and_edit_character`
- [x] Create minimal character → `test_create_character.py::test_create_minimal_character`
- [x] Profile link navigates to /profile → `test_profile_e2e.py::test_profile_loads`
- [x] Logout link visible and points to /auth/logout → `test_navigation.py::test_logout_link_exists`
- [x] Login link visible when anonymous → `test_navigation.py::test_login_link_visible_when_anonymous`
- [x] Test-login URL returns 403 without valid token → `test_navigation.py::test_test_login_creates_session`

## Wound Check

- [x] Button visible when light wounds > 0 → `test_wound_check.py::test_wound_check_button_visible_with_light_wounds`
- [x] Button hidden when light wounds = 0 → `test_wound_check.py::test_wound_check_button_hidden_with_zero_wounds`
- [x] Pre-roll modal opens with probability table → `test_wound_check.py::test_wound_check_modal_opens`
- [x] Modal shows TN matching light wound total → `test_wound_check.py::test_wound_check_modal_shows_tn`
- [x] Dice animation visible during wound check roll → `test_wound_check.py::test_wound_check_shows_dice_animation`
- [x] Result shows PASSED or FAILED → `test_wound_check.py::test_wound_check_result_shows_pass_or_fail`
- [x] Pass shows Keep/Take buttons → `test_wound_check.py::test_wound_check_pass_shows_keep_and_take_buttons`
- [x] Take 1 Serious resets light wounds to 0 → `test_wound_check.py::test_wound_check_take_serious_resets_light`
- [x] Iaijutsu strike wound check button present → `test_wound_check.py::test_iaijutsu_strike_wound_check_available`
- [x] Regular roll also shows dice animation → `test_wound_check.py::test_regular_roll_shows_dice_animation`
- [x] Pre-roll "Extra bonus" (amount + label, as on the attack modal): unchecked on open, lifts the pass chance, reaches the server's roll as a labeled breakdown row (with the other server-side situational bonuses), reset on the next open → `test_wound_check.py::test_wound_check_extra_bonus`
- [x] Copy-as-image payload's formula subtitle reflects the wound check's own ``{rolled}k{kept}[+flat]``, not whatever the prior skill roll left in ``this.formulaText`` (regression: WC card used to show the previous roll's rolled/kept count) → `test_wound_check.py::test_wc_image_payload_uses_wc_formula_not_prior_roll`
- [x] Accept Result button applies wound check failure -> `test_ui_interactions.py::test_wc_accept_result_applies_failure`
- [x] Keep Light Wounds closes modal without changes -> `test_ui_interactions.py::test_wc_keep_light_wounds_closes`
- [x] Take 1 Serious Wound adds SW and resets LW -> `test_ui_interactions.py::test_wc_take_serious_resets_and_adds_sw`
- [x] Post-roll VP spend (+5) on wound check -> `test_ui_interactions.py::test_wc_post_roll_vp_spend`
- [x] Post-roll VP spend with worldliness VP and undo -> `test_ui_interactions.py::test_wc_post_roll_vp_with_worldliness`

## Attack Modal

- [x] Attack opens attack modal (not dice roller) -> `test_attack_modal.py::test_attack_opens_attack_modal`
- [x] Feint does NOT open attack modal -> `test_attack_modal.py::test_feint_does_not_open_attack_modal`
- [x] Parry does NOT open attack modal -> `test_attack_modal.py::test_parry_does_not_open_attack_modal`
- [x] Probability table with Hit % column -> `test_attack_modal.py::test_attack_modal_shows_probability_table`
- [x] TN dropdown shows common values -> `test_attack_modal.py::test_attack_modal_tn_dropdown`
- [x] Attack roll shows HIT or MISSED -> `test_attack_modal.py::test_attack_roll_shows_hit_or_miss`
- [x] Double attack miss banner shows the elevated TN (base + 20), not the base TN -> `test_attack_modal.py::test_double_attack_miss_shows_elevated_tn`
- [x] Damage roll breakdown surfaces the 10k10 overflow bonus as a "+N bonus for rolling K die(s) past 10k10" bullet (plural + singular paths) -> `test_attack_modal.py::test_damage_parts_include_10k10_overflow_bullet`, `test_attack_modal.py::test_damage_parts_overflow_singular_for_one_die`
- [x] Hit shows Make Damage Roll button -> `test_attack_modal.py::test_attack_hit_shows_damage_roll_button`
- [x] Dice animation visible during attack roll -> `test_attack_modal.py::test_attack_dice_animation_visible`
- [x] Attack probability table shows "Attack Roll" column with (r)k(k) values per void level -> `test_attack_modal.py::test_attack_modal_shows_attack_roll_rk_column`
- [x] Attack modal pre-roll shows "without having rolled initiative" warning when no action dice exist -> `test_attack_modal.py::test_attack_modal_warns_when_no_initiative`
- [x] Attack modal pre-roll shows "out of action dice" warning when every action die is spent -> `test_attack_modal.py::test_attack_modal_warns_when_out_of_action_dice`
- [x] Attack modal hides both warnings when an unspent action die is available -> `test_attack_modal.py::test_attack_modal_hides_warning_when_dice_available`
- [x] Warning's "rolled initiative" button closes the attack modal and triggers the initiative roll -> `test_attack_modal.py::test_attack_modal_warning_button_triggers_initiative`
- [x] Warning's action name reflects the modal's action label (e.g. "Athletics Attack") -> `test_attack_modal.py::test_attack_modal_warning_reflects_athletics_attack_name`
- [x] Damage roll produces result after hit -> `test_attack_modal.py::test_attack_damage_roll_produces_result`
- [x] Lucky button on regular roll (present/absent) -> `test_ui_interactions.py::test_lucky_on_regular_roll`, `test_no_lucky_on_regular_roll_without_advantage`
- [x] Lucky button on attack result (present/absent) -> `test_ui_interactions.py::test_lucky_reroll_on_attack`, `test_no_lucky_on_attack_without_advantage`
- [x] Lucky button on damage result (present) -> `test_ui_interactions.py::test_lucky_reroll_on_damage`
- [x] Lucky button on wound check result (present/absent) -> `test_ui_interactions.py::test_lucky_reroll_on_wound_check`, `test_no_lucky_on_wound_check_without_advantage`
- [x] Lucky reroll carries over free raise (attack) -> `test_ui_interactions.py::test_lucky_carries_over_free_raise_attack`
- [x] Lucky reroll carries over free raise (wound check) -> `test_ui_interactions.py::test_lucky_carries_over_free_raise_wc`
- [x] Lucky reroll carries over post-roll VP (wound check) -> `test_ui_interactions.py::test_lucky_carries_over_wc_post_roll_vp`
- [x] Lucky reroll carries over Akodo banked bonus -> `test_ui_interactions.py::test_lucky_carries_over_akodo_bonus`
- [x] Lucky pair totals are frozen snapshots; effective total tracks post-reroll bonuses -> `test_ui_interactions.py::test_lucky_pair_totals_frozen_effective_total_updates`
- [x] Lucky auto-uses higher: lower reroll on attack restores the original total AND the extra-damage-dice followup is computed off the higher original; pair banner shows both totals with "kept" chip on Original half -> `test_ui_interactions.py::test_lucky_auto_uses_higher_on_attack`
- [x] Lucky auto-uses higher: lower reroll on wound check restores the original total AND the serious-wound count above is the higher's count, not the lower's -> `test_ui_interactions.py::test_lucky_auto_uses_higher_on_wound_check`
- [x] Lucky keeps reroll when higher: pair records `kept: 'reroll'`; pair banner shows both totals with "kept" chip on Reroll half -> `test_ui_interactions.py::test_lucky_keeps_reroll_when_higher_attack`
- [x] Lucky pair PATCH lands even when user navigates away immediately (no debounce, keepalive fetch) -> `test_ui_interactions.py::test_lucky_pair_persisted_on_immediate_navigation`
- [x] Failed parry checkbox changes damage formula -> `test_ui_interactions.py::test_failed_parry_checkbox`
- [x] Checking "Opponent made a failed parry" defaults Parry skill from the attack's TN (TN 30 -> 5, 25 -> 4), still editable -> `test_attack_modal.py::test_failed_parry_skill_defaults_from_the_tn`
- [x] Predeclared parry rolls with +5 bonus -> `test_ui_interactions.py::test_predeclared_parry_with_bonus`
- [x] Pre-roll "Extra bonus" toggle starts unchecked with defaults (+15 / "surrounding"); inputs hidden until checked -> `test_attack_modal.py::test_extra_bonus_starts_unchecked_with_defaults`
- [x] Pre-roll "Extra bonus" doesn't persist between modal opens (per spec) -> `test_attack_modal.py::test_extra_bonus_does_not_persist_between_modal_opens`
- [x] Pre-roll "Extra bonus" lifts hit-chance in the probability table; live-updates as the amount changes -> `test_attack_modal.py::test_extra_bonus_lifts_hit_chance_in_probability_table`
- [x] Pre-roll "Extra bonus" surfaces on the post-roll breakdown with its label verbatim -> `test_attack_modal.py::test_extra_bonus_surfaces_on_breakdown_after_roll`
- [x] Pre-roll "Extra bonus" with a blank label falls back to "extra bonus" in the breakdown -> `test_attack_modal.py::test_extra_bonus_blank_label_falls_back_gracefully`
- [x] Post-roll "Extra bonus" starts unchecked; checking reveals the field pre-populated at +5 (the spec'd default for this field; pre-roll defaults to +15) -> `test_attack_modal.py::test_post_roll_bonus_starts_unchecked_with_default_5`
- [x] Post-roll "Extra bonus" auto-focuses the number field on toggle -> `test_attack_modal.py::test_post_roll_bonus_focuses_input_when_toggled`
- [x] Post-roll "Extra bonus" updates atkRollTotal / baseTotal live as the field changes (no double-counting on subsequent edits) -> `test_attack_modal.py::test_post_roll_bonus_updates_attack_total_live`
- [x] Post-roll "Extra bonus" toggle-off subtracts the applied delta back to the pre-toggle total -> `test_attack_modal.py::test_post_roll_bonus_toggle_off_subtracts_back`
- [x] Post-roll "Extra bonus" can flip a miss to a hit reactively -> `test_attack_modal.py::test_post_roll_bonus_can_flip_miss_into_hit`
- [x] Post-roll "Extra bonus" updates atkExtraDice (each +5 above TN grants another rolled damage die) -> `test_attack_modal.py::test_post_roll_bonus_updates_extra_damage_dice`
- [x] Post-roll "Extra bonus" breakdown row renders only when the box is on and applied != 0 -> `test_attack_modal.py::test_post_roll_bonus_breakdown_row_shows_when_active`

## Archery (archery-design/design.md)

- [x] No separate Archery row: the Attack row's menu offers "Archery Attack" with the stacked formula (Akodo: attack + double attack dice), which opens the attack modal in archery mode -> `test_archery.py::test_attack_row_offers_archery`
- [x] Target's TN, "Can't see the arrow" (base 5, TN input disabled), Distance, Evasion and Cover build the TN live; the table hides the melee damage columns -> `test_archery.py::test_attack_row_offers_archery`
- [x] Hit panel: exceeded-by line with the automatic serious wounds (2 with double attack), the shifted damage table, failed parry takes one serious wound back -> `test_archery.py::test_arrow_hit_damage_table_and_serious_wounds`
- [x] Hit panel table: base odds beside this hit's odds -> `test_archery.py::test_arrow_hit_damage_table_and_serious_wounds`; less than 5 over: one column and the "no change" line -> `test_archery.py::test_no_shift_and_lucky_reroll_of_the_table`
- [x] "Roll on the Damage Table": the d10, the lit row, "Make 10kN Damage Roll"; no Lucky button without Lucky; the damage uses the lit row (10k8 on a 10), "+ N serious wound(s)" on the result -> `test_archery.py::test_arrow_hit_damage_table_and_serious_wounds`
- [x] Lucky rerolls the table roll (higher stands, Lucky spent, button gone, the damage follows and says so) -> `test_archery.py::test_no_shift_and_lucky_reroll_of_the_table`
- [x] PCP menu on the table step: reroll only (no free raise); the reroll lights the new row and spends a PCP -> `test_archery.py::test_pcp_reroll_of_the_table`
- [x] Action-die menu "Archery Attack"; phase picker shows the hold bonus; extra-action checkboxes (only dice that have come up); dice 1 + 2 in phase 5 = +12; extra die spent; last-arrow phase stored -> `test_archery.py::test_hold_bonus_extra_actions_and_reset`
- [x] Second arrow: phases before the last arrow are not offered, hold counts from the last arrow, "Moving while firing" drops it -> `test_archery.py::test_hold_bonus_extra_actions_and_reset`
- [x] Unseen target: no failed-parry box, the no-parry / no-discretionary-wound-check note -> `test_archery.py::test_unseen_target_cannot_parry`
- [x] NPC archer from the combat page overlay (table roll, then damage): the Target picker seeds the base TN; the fight log records hit, damage and serious wounds -> `test_archery.py::test_npc_archer_from_the_combat_page`
- [x] Non-editor test-drive: the arrow simulates; the owner's dice and last-arrow phase are untouched -> `test_archery.py::test_a_non_editor_arrow_changes_nothing`
- [x] Archery inputs fit inside the modal at phone width -> `test_responsive.py::test_archery_modal_fits_at_phone_width`

## Iaijutsu Duel

- [x] Iaijutsu Duel option in roll menu -> `test_iaijutsu_duel.py::test_duel_option_in_iaijutsu_menu`
- [x] Duel modal opens with setup phase -> `test_iaijutsu_duel.py::test_duel_modal_opens_with_setup`
- [x] Player TN computed from XP -> `test_iaijutsu_duel.py::test_duel_player_tn_computed`
- [x] Contested roll proceeds after entering opponent XP -> `test_iaijutsu_duel.py::test_contested_roll_proceeds`
- [x] Contested roll shows result -> `test_iaijutsu_duel.py::test_contested_roll_shows_result`
- [x] Focus/Strike buttons appear after contested -> `test_iaijutsu_duel.py::test_focus_strike_phase_shows_buttons`
- [x] Focus alternation enforced -> `test_iaijutsu_duel.py::test_focus_alternation`
- [x] Strike shows dice animation -> `test_iaijutsu_duel.py::test_strike_shows_dice_animation`
- [x] Strike hit shows Roll Damage button -> `test_iaijutsu_duel.py::test_duel_strike_hit_shows_damage_button`
- [x] Strike shows opponent roll input -> `test_iaijutsu_duel.py::test_duel_strike_shows_opponent_input`
- [x] Opponent hit shows damage input -> `test_iaijutsu_duel.py::test_duel_opponent_hit_shows_damage_input`
- [x] Opponent hit shows player TN reference -> `test_iaijutsu_duel.py::test_duel_opponent_hit_shows_player_tn`
- [x] Opponent wound check opens from duel -> `test_iaijutsu_duel.py::test_duel_opponent_wound_check_opens`
- [x] Duel setup shows Katana (4k2) default -> `test_iaijutsu_duel.py::test_duel_katana_weapon_default`
- [x] Duel restart when both miss resets TNs -> `test_ui_interactions.py::test_duel_restart_resets_tns`
- [x] Focus/strike phase shows strike odds chart (your rows, 3 sample opponent pools, no VP levels) -> `test_iaijutsu_duel.py::test_focus_strike_shows_odds_chart`
- [x] Odds chart TNs and percentages react live to Focus / Opponent Focuses clicks -> `test_iaijutsu_duel.py::test_focus_strike_chart_reacts_to_focus_clicks`
- [x] Odds chart ~SW caveat names current light wounds when wounded, omits clause at 0 LW -> `test_iaijutsu_duel.py::test_focus_strike_chart_sw_caveat_shows_light_wounds_when_wounded`
- [x] Conviction spend on contested roll (+1, undo, daily-pool carry into strike, no priest ally) -> `test_iaijutsu_duel.py::test_duel_contested_conviction_spend_and_pool_carry`
- [x] Conviction spend on strike result raises total, flips miss-by-1 to hit, undo reverses -> `test_iaijutsu_duel.py::test_duel_strike_conviction_spend_flips_miss_to_hit`
- [x] No conviction block on strike result without the knack -> `test_iaijutsu_duel.py::test_duel_strike_no_conviction_no_spend_block`
- [x] Conviction spend on duel damage result (+1, undo) -> `test_iaijutsu_duel.py::test_duel_damage_conviction_spend_increments_total`
- [x] Strike wound check offers ONLY own conviction (no raises/priest ally), no auto-apply until accepted -> `test_iaijutsu_duel.py::test_duel_strike_wound_check_conviction_only_discretionary`
- [x] Strike wound check without conviction waits for Accept Result while a PCP is spendable; the PCP free raise lands (+5), Accept takes the SW, and the menu then hides the refused spends -> `test_iaijutsu_duel.py::test_duel_strike_wound_check_waits_for_pcp_without_conviction`
- [x] A PCP raise spent on the strike does not hide the strike wound check's own PCP raise / reroll (per-roll flags reset) -> `test_iaijutsu_duel.py::test_duel_strike_pcp_raise_does_not_hide_the_wound_checks`
- [x] Strike damage past 10k10 adds +5 per die (not +2), in the modal's damage preview and on the server's damage card -> `test_iaijutsu_duel.py::test_duel_strike_damage_past_10k10_is_five_per_die`
- [x] Manual Iaijutsu Strike Wound Check button also offers own conviction only -> `test_iaijutsu_duel.py::test_manual_strike_wound_check_offers_conviction`
- [x] Party priest 5th Dan conviction hidden on strike wound checks -> `test_groups.py::test_party_priest_ally_conviction_hidden_on_strike_wound_check`
- [x] Evaluate Stance (rolled with Air) option present in iaijutsu menu -> `test_iaijutsu_duel.py::test_evaluate_stance_option_in_iaijutsu_menu`
- [x] Evaluate Stance roll result shows Fire-Ring / TN info panel anchored to roll total -> `test_iaijutsu_duel.py::test_evaluate_stance_roll_shows_info_panel`

## UI Interactions (cross-cutting)

- [x] Account-level sharing allows edit access -> `test_permissions.py::test_granted_user_can_access_edit_page`
- [x] Akodo banked bonus Apply button works on MISS -> `test_ui_interactions.py::test_akodo_banked_bonus_on_miss`
- [x] Akodo Undo button stays visible after all bonuses spent -> `test_ui_interactions.py::test_akodo_undo_visible_after_all_bonuses_spent`
- [x] Akodo banked bonuses display reactively in tracking -> `test_ui_interactions.py::test_akodo_banked_bonuses_display_in_tracking`
- [x] Akodo banked bonuses persist across page refresh -> `test_ui_interactions.py::test_akodo_banked_bonuses_persist_on_refresh`
- [x] Reset per-adventure clears all combat bonuses -> `test_ui_interactions.py::test_reset_adventure_clears_combat_bonuses`

## School-Specific Abilities

### Akodo Bushi

- [x] Feint outcome decided from the TN: Akodo success +4 temp VP, a miss +1, no button to click -> `test_school_abilities.py::test_akodo_feint_temp_vp`
- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_akodo_1st_dan_behavioral`
- [x] 2nd Dan behavioral wound check bonus -> `test_school_abilities.py::test_akodo_2nd_dan_behavioral`
- [x] 3rd Dan wound check banks bonus for next attack -> `test_school_abilities.py::test_akodo_3rd_dan_bank_and_apply_behavioral`
- [x] 4th Dan Spend VP (+5) on passed wound check -> `test_school_abilities.py::test_akodo_4th_dan_vp_on_passed_wound_check`
- [x] 4th Dan Spend VP (+5) on failed wound check -> `test_school_abilities.py::test_akodo_4th_dan_vp_on_failed_wound_check`
- [x] 4th Dan post-roll VP free raise (+5) on attack, with undo + VP deduction -> `test_school_abilities.py::test_akodo_4th_dan_attack_post_roll_vp_free_raise`
- [x] 4th Dan post-roll VP free raise ignores the normal per-roll VP cap -> `test_school_abilities.py::test_akodo_4th_dan_attack_vp_ignores_per_roll_cap`
- [x] 4th Dan post-roll VP free raise (+5) on parry (dice-roller modal) -> `test_school_abilities.py::test_akodo_4th_dan_parry_post_roll_vp_free_raise`
- [x] 4th Dan post-roll VP block absent for non-Akodo -> `test_school_abilities.py::test_non_akodo_4th_dan_has_no_combat_vp_block`
- [x] 4th Dan post-roll VP block absent below 4th Dan -> `test_school_abilities.py::test_akodo_3rd_dan_has_no_combat_vp_block`
- [x] 4th Dan post-roll VP free raise on attack does not mutate a non-editor's VP (read-only) -> `test_readonly_rolls.py::test_non_editor_akodo_4th_dan_post_roll_vp_does_not_change_vp`
- [x] 4th Dan post-roll VP free raise (+5) on the duel contested roll -> `test_iaijutsu_duel.py::test_akodo_4th_dan_duel_contested_vp_free_raise`
- [x] 4th Dan post-roll VP free raise (+5) on Evaluate Stance (iaijutsu combat roll) -> `test_iaijutsu_duel.py::test_akodo_4th_dan_evaluate_stance_vp_free_raise`
- [x] 5th Dan reflect damage UI elements appear -> `test_school_abilities.py::test_akodo_5th_dan_reflect_damage_ui`
- [x] 5th Dan reflect damage behavioral flow -> `test_school_abilities.py::test_akodo_5th_dan_reflect_ui_behavioral`

### Bayushi Bushi

- [x] 3rd Dan feint damage button visible -> `test_school_abilities.py::test_bayushi_feint_damage_button`
- [x] A successful feint gives a Bayushi 1 temp VP -> `test_school_abilities.py::test_feint_temp_vp_button_for_bayushi`
- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_bayushi_1st_dan_behavioral`
- [x] 2nd Dan behavioral double attack bonus -> `test_school_abilities.py::test_bayushi_2nd_dan_behavioral`
- [x] 3rd Dan feint shows damage output -> `test_school_abilities.py::test_bayushi_3rd_dan_feint_shows_damage`
- [x] 4th Dan post-feint free raise -> `test_school_abilities.py::test_bayushi_4th_dan_post_feint_raise`
- [x] 4th Dan banked raises tracking, persist, and mark spent -> `test_school_abilities.py::test_bayushi_banked_raises_tracking_and_persist`
- [x] 3rd Dan feint damage formula shows VP-adjusted values -> `test_school_abilities.py::test_bayushi_feint_damage_formula_shows_vp`
- [x] 5th Dan half light wounds on wound check failure -> `test_school_abilities.py::test_bayushi_5th_dan_half_lw_behavioral`
- [x] Below 5th Dan does NOT use half-LW calculation -> `test_school_abilities.py::test_bayushi_below_5th_dan_no_half_lw`
- [x] 5th Dan probability table reflects halved LW for SW columns -> `test_school_abilities.py::test_bayushi_5th_dan_prob_table_shows_half_lw`
- [x] Below 5th Dan probability table has no halved note -> `test_school_abilities.py::test_bayushi_below_5th_dan_prob_table_no_half_note`
- [x] VP spending for bonus damage dice on attack -> `test_school_abilities.py::test_bayushi_vp_damage_behavioral`

### Brotherhood

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_brotherhood_1st_dan_behavioral`
- [x] 2nd Dan behavioral attack bonus -> `test_school_abilities.py::test_brotherhood_2nd_dan_behavioral`
- [x] 3rd Dan spend raise on precepts -> `test_school_abilities.py::test_brotherhood_3rd_dan_precepts_raises`
- [x] Unarmed damage = 1k3 default + 1 rolled 1st Dan die, not +1k1 twice -> `test_school_abilities.py::test_brotherhood_unarmed_damage_behavioral`

### Courtier

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_courtier_1st_dan_behavioral`
- [x] 2nd Dan behavioral manipulation bonus -> `test_school_abilities.py::test_courtier_2nd_dan_behavioral`
- [x] 3rd Dan spend raise on tact -> `test_school_abilities.py::test_courtier_3rd_dan_tact_raises`
- [x] 4th Dan temp VP after successful roll -> `test_school_abilities.py::test_courtier_4th_dan_temp_vp`
- [x] Air ring bonus on attack rolls -> `test_school_abilities.py::test_courtier_air_attack_behavioral`
- [x] 5th Dan Air skill behavioral bonus -> `test_school_abilities.py::test_courtier_5th_dan_air_skill_behavioral`
- [x] 5th Dan wound check includes +Air -> `test_school_abilities.py::test_courtier_5th_dan_wc_bonus`
- [x] Below 5th Dan no wound check bonus -> `test_school_abilities.py::test_courtier_below_5th_dan_no_wc_bonus`
- [x] 5th Dan always-TN skill (sneaking) auto-bonus -> `test_school_abilities.py::test_courtier_5th_dan_always_skill_has_bonus`
- [x] 5th Dan never-TN skill (etiquette) no bonus -> `test_school_abilities.py::test_courtier_5th_dan_never_skill_no_bonus`
- [x] 5th Dan sheet display says "5th Dan" without "(Air)" -> `test_school_abilities.py::test_courtier_5th_dan_sheet_display`
- [x] 5th Dan sometimes-TN skill (bragging) checkbox -> `test_school_abilities.py::test_courtier_5th_dan_sometimes_skill_checkbox`
- [x] Oppose Social roll shows penalty to target's Air rolls -> `test_school_abilities.py::test_oppose_social_roll_shows_penalty`

### Daidoji

- [x] Counterattack school flag set on sheet -> `test_school_abilities.py::test_daidoji_counterattack_school_flag`
- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_daidoji_1st_dan_behavioral`
- [x] 2nd Dan behavioral counterattack bonus -> `test_school_abilities.py::test_daidoji_2nd_dan_behavioral`
- [x] 3rd Dan counterattack raises note displayed -> `test_school_abilities.py::test_daidoji_3rd_dan_raises_note_behavioral`
- [x] 3rd Dan counterattack checkbox on wound check applies bonus -> `test_school_abilities.py::test_daidoji_3rd_dan_counterattack_checkbox`
- [x] Below 3rd Dan no counterattack checkbox -> `test_school_abilities.py::test_daidoji_below_3rd_dan_no_counterattack_checkbox`
- [x] Non-Daidoji party member sees counterattack checkbox with name -> `test_school_abilities.py::test_non_daidoji_with_party_counterattack_checkbox`
- [x] 5th Dan wound check attacker TN reduction note -> `test_school_abilities.py::test_daidoji_5th_dan_tn_note_behavioral`

### Doji

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_doji_1st_dan_behavioral`
- [x] 2nd Dan behavioral manipulation bonus -> `test_school_abilities.py::test_doji_2nd_dan_behavioral`
- [x] 3rd Dan spend raise on culture -> `test_school_abilities.py::test_doji_3rd_dan_culture_raises`
- [x] 5th Dan always-TN skill shows input directly -> `test_school_abilities.py::test_doji_5th_dan_always_tn_skill_input`
- [x] 5th Dan sometimes-TN skill shows checkbox then input -> `test_school_abilities.py::test_doji_5th_dan_sometimes_tn_skill_checkbox`
- [x] 5th Dan never-TN skill shows no input/checkbox -> `test_school_abilities.py::test_doji_5th_dan_never_tn_skill_no_input`
- [x] 5th Dan attack auto-applies bonus from TN -> `test_school_abilities.py::test_doji_5th_dan_attack_auto_bonus`
- [x] 5th Dan wound check auto-applies bonus from LW -> `test_school_abilities.py::test_doji_5th_dan_wound_check_auto_bonus`
- [x] 4th Dan "target has not attacked me this round" checkbox hidden below 4th Dan -> `test_school_abilities.py::test_doji_4th_dan_untouched_checkbox_hidden_below_4th_dan`
- [x] 4th Dan checkbox visible on the attack modal with hidden-until-checked phase dropdown -> `test_school_abilities.py::test_doji_4th_dan_untouched_checkbox_visible_on_attack`
- [x] 4th Dan bonus shifts the attack probability table (hit chance increases) -> `test_school_abilities.py::test_doji_4th_dan_bonus_shifts_probability_table`
- [x] 4th Dan bonus applied to the roll and labeled in the post-roll breakdown -> `test_school_abilities.py::test_doji_4th_dan_bonus_applied_to_roll_and_breakdown`
- [x] 4th Dan: unchecked checkbox yields no bonus -> `test_school_abilities.py::test_doji_4th_dan_bonus_not_applied_when_unchecked`
- [x] 4th Dan: checkbox also surfaces on the attack modal for counterattack -> `test_school_abilities.py::test_doji_4th_dan_counterattack_shows_checkbox`

### Hida

- [x] 3rd Dan reroll selection UI appears -> `test_school_abilities.py::test_hida_reroll_selection_appears`
- [x] 4th Dan trade SW button works -> `test_school_abilities.py::test_hida_trade_sw_button_works`
- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_hida_1st_dan_behavioral`
- [x] 2nd Dan behavioral counterattack bonus -> `test_school_abilities.py::test_hida_2nd_dan_behavioral`
- [x] 3rd Dan reroll option on counterattack/attack -> `test_school_abilities.py::test_hida_3rd_dan_reroll_appears`
- [x] 4th Dan trade SW for light wound reset behavioral -> `test_school_abilities.py::test_hida_4th_dan_trade_sw_behavioral`
- [x] 5th Dan counterattack excess banked for wound check bonus -> `test_school_abilities.py::test_hida_5th_dan_counterattack_wc_bonus`
- [x] Below 5th Dan does NOT bank counterattack excess -> `test_school_abilities.py::test_hida_below_5th_dan_no_counterattack_wc_bonus`

### Hiruma

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_hiruma_1st_dan_behavioral`
- [x] 2nd Dan behavioral parry bonus -> `test_school_abilities.py::test_hiruma_2nd_dan_behavioral`
- [x] 3rd Dan post-parry bonus triggers attack behavioral -> `test_school_abilities.py::test_hiruma_3rd_dan_parry_then_attack_behavioral`
- [x] 3rd Dan post-parry interrupt-lunge note displayed after parry (says "lunge ... without ... penalty", not "counterattack") -> `test_school_abilities.py::test_hiruma_3rd_dan_interrupt_lunge_note`
- [x] 4th Dan initiative shows action dice note -> `test_school_abilities.py::test_hiruma_4th_dan_initiative_note_behavioral`
- [x] 5th Dan parry note displayed -> `test_school_abilities.py::test_hiruma_5th_dan_parry_note`

### Ide

- [x] 1st Dan skill selection dropdown -> `test_school_abilities.py::test_ide_1st_dan_skill_selection`
- [x] 1st Dan picker (shared two-slot `flex-1st-dan-*` picker with Isawa Ishi): precepts auto +1 die, two picks +1 die, picks persist in editor -> `test_school_abilities.py::test_ide_1st_dan_picker_applies_extra_die`
- [x] 1st Dan picks unset: publishes fine, View Sheet lists "2 of 2 roll types still need to be chosen" -> `test_school_abilities.py::test_ide_1st_dan_unset_is_soft_validation_issue`
- [x] 2nd Dan skill selection dropdown -> `test_school_abilities.py::test_ide_2nd_dan_skill_selection`
- [x] 3rd Dan subtract-from-roll button opens modal with dice animation and roll results -> `test_school_abilities.py::test_ide_3rd_dan_subtract_behavioral`
- [x] Subtract button visible on applicable rolls -> `test_school_abilities.py::test_ide_subtract_button_visible`
- [x] 4th Dan VP regen +2/night displayed -> `test_school_abilities.py::test_ide_4th_dan_vp_regen_note_behavioral`
- [x] 4th Dan VP regen tooltip explains extra +1 -> `test_school_abilities.py::test_ide_4th_dan_regen_tooltip`
- [x] 5th Dan temp VP granted on VP spend -> `test_school_abilities.py::test_ide_5th_dan_temp_vp_on_spend`
- [x] 5th Dan temp VP granted on subtract button VP spend -> `test_school_abilities.py::test_ide_5th_dan_subtract_grants_temp_vp`
- [x] 3rd Dan subtract spends temp VP before regular VP -> `test_school_abilities.py::test_ide_3rd_dan_subtract_spends_temp_vp`
- [x] 3rd Dan subtract enabled with only temp VP -> `test_school_abilities.py::test_ide_3rd_dan_subtract_enabled_with_only_temp_vp`
- [x] 3rd Dan subtract spends worldliness VP when regular and temp are 0 -> `test_school_abilities.py::test_ide_3rd_dan_subtract_spends_worldliness_vp`
- [x] 3rd Dan subtract disabled when all VP types exhausted -> `test_school_abilities.py::test_ide_3rd_dan_subtract_disabled_all_vp_exhausted`
- [x] Feint banks TN reduction for next attack -> `test_school_abilities.py::test_ide_feint_banks_tn_reduce`

### Ikoma

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_ikoma_1st_dan_behavioral`
- [x] 2nd Dan behavioral attack bonus -> `test_school_abilities.py::test_ikoma_2nd_dan_behavioral`
- [x] 3rd Dan spend raise on bragging -> `test_school_abilities.py::test_ikoma_3rd_dan_bragging_raises`
- [x] 4th Dan 10-dice floor note on unparried damage -> `test_school_abilities.py::test_ikoma_4th_dan_10dice_note_behavioral`
- [x] 4th Dan attack modal shows 10-dice floor reminder -> `test_school_abilities.py::test_ikoma_4th_dan_attack_modal_note`
- [x] Oppose Knowledge roll shows penalty to target's Water rolls -> `test_school_abilities.py::test_oppose_knowledge_roll_shows_penalty`

### Isawa Duelist

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_isawa_duelist_1st_dan_behavioral`
- [x] 2nd Dan behavioral wound check bonus -> `test_school_abilities.py::test_isawa_duelist_2nd_dan_behavioral`
- [x] 3rd Dan TN trade toggle UI -> `test_school_abilities.py::test_isawa_duelist_3rd_dan_tn_trade_toggle`
- [x] Water ring used for damage rolls -> `test_school_abilities.py::test_isawa_duelist_water_damage_behavioral`
- [x] 5th Dan banks wound check excess for next attack -> `test_school_abilities.py::test_isawa_duelist_5th_dan_bank_excess_behavioral`

### Isawa Ishi

- [x] 1st Dan picker (two slots, precepts auto) applies +1 die to chosen rolls -> `test_school_abilities.py::test_isawa_ishi_1st_dan_picker_applies_extra_die`
- [x] 1st Dan picks persist across reload -> `test_school_abilities.py::test_isawa_ishi_1st_dan_picks_persist_across_reload`
- [x] 2nd Dan skill selection dropdown -> `test_school_abilities.py::test_isawa_ishi_2nd_dan_skill_selection`
- [x] 2nd Dan picker offers skills only for Ishi (no combat rolls / knacks, label says "pick one skill"), skill pick saves and shows on sheet -> `test_school_abilities.py::test_isawa_ishi_2nd_dan_picker_offers_skills_only`
- [x] VP max display and spend cap behavioral -> `test_school_abilities.py::test_isawa_ishi_vp_max_behavioral`
- [x] 3rd Dan add-to-roll button visible -> `test_school_abilities.py::test_ishi_3rd_dan_add_button_visible`
- [x] 3rd Dan add-to-roll button deducts VP, opens modal, and records to Roll History -> `test_school_abilities.py::test_ishi_3rd_dan_add_roll`
- [x] Spend-VP Xk1 roll (Ide/Ishi 3rd Dan) is recorded to Roll History -> `test_school_abilities.py::test_spend_vp_xk1_roll_recorded_in_history`
- [x] Absorb Void is per-day for Isawa Ishi (Reset button rendered with the per-day tooltip) -> `test_school_abilities.py::test_isawa_ishi_absorb_void_has_per_day_reset_button`

### Kakita

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_kakita_1st_dan_behavioral`
- [x] 2nd Dan behavioral iaijutsu bonus -> `test_school_abilities.py::test_kakita_2nd_dan_behavioral`
- [x] Phase-zero initiative flag behavioral -> `test_school_abilities.py::test_kakita_phase_0_behavioral`
- [x] Special Ability: a rolled 10 on Kakita initiative is KEPT and becomes a Phase-0 (value=0) action die, even when non-10 dice are lower -> `test_school_abilities.py::test_kakita_initiative_keeps_10_over_higher_lower_dice`
- [x] Special Ability: multiple rolled 10s all become Phase-0 action dice -> `test_school_abilities.py::test_kakita_initiative_two_10s_both_become_phase_0`
- [x] Regression: non-Kakita initiative still discards rolled 10s (no Phase 0) -> `test_school_abilities.py::test_non_kakita_10_on_initiative_is_unkept`
- [x] Phase-0 action die carries the .phase-zero SVG class on the Actions panel (DOM marker only; no distinctive styling) -> `test_school_abilities.py::test_kakita_phase_0_die_has_phase_zero_svg_class`
- [x] Phase-0 action die renders with the same fill as regular action dice (no gold/red highlight) -> `test_school_abilities.py::test_kakita_phase_0_die_not_styled_distinctly`
- [x] Initiative roll with a rolled 10 does NOT add the .is-ten red highlight (rolls without reroll-tens don't mark 10s) -> `test_school_abilities.py::test_initiative_roll_does_not_mark_10s_red`
- [x] Phase-0 action die survives a page reload (value + class) -> `test_school_abilities.py::test_kakita_phase_0_die_survives_reload`
- [x] Phase-0 action die tooltip mentions the Kakita iaijutsu-only restriction -> `test_school_abilities.py::test_kakita_phase_0_die_tooltip_mentions_iaijutsu`
- [x] Phase-0 die's per-die menu offers ONLY Iaijutsu Attack + Mark-as-spent -> `test_school_abilities.py::test_kakita_phase_zero_die_menu_shows_only_iaijutsu_attack`
- [x] Non-Phase-0 (value > 0) Kakita dice keep the full normal menu -> `test_school_abilities.py::test_kakita_non_zero_die_menu_unchanged`
- [x] Iaijutsu Attack menu item opens the attack modal with attack_variant='iaijutsu' -> `test_school_abilities.py::test_kakita_phase_zero_menu_opens_attack_modal_for_iaijutsu`
- [x] Attack modal pre-roll shows "Kakita Phase 0 iaijutsu attack" note -> `test_school_abilities.py::test_kakita_phase_zero_attack_modal_notes_interrupt`
- [x] Rolling from the Phase-0 iaijutsu attack modal spends the clicked Phase-0 die (not another) -> `test_school_abilities.py::test_kakita_phase_zero_attack_spends_the_clicked_die`
- [x] Non-Kakita schools with iaijutsu don't expose knack:iaijutsu:attack (Kakita-only) -> `test_school_abilities.py::test_non_kakita_with_iaijutsu_does_not_expose_iaijutsu_attack_key`
- [x] Iaijutsu attack modal pre-roll panel lists the 1st Dan extra die and 2nd Dan free raise -> `test_school_abilities.py::test_kakita_iaijutsu_attack_modal_lists_1st_dan_and_2nd_dan_bonuses`
- [x] Iaijutsu attack formula's rolled count includes the 1st Dan +1k0 (probability chart reflects it) -> `test_school_abilities.py::test_kakita_iaijutsu_attack_modal_probability_uses_1st_dan_rolled_die`
- [x] Iaijutsu attack roll results show a dedicated 1st Dan +1 rolled die breakdown line -> `test_school_abilities.py::test_kakita_iaijutsu_attack_results_show_1st_dan_extra_die_line`
- [x] Kakita iaijutsu:attack formula carries the iaijutsu_first_dan_extra_die flag -> `test_school_abilities.py::test_non_kakita_iaijutsu_attack_has_no_1st_dan_flag`
- [x] 3rd Dan defender-phase control hidden without initiative (warning fires instead) -> `test_school_abilities.py::test_kakita_3rd_dan_defender_phase_control_hidden_without_initiative`
- [x] 3rd Dan defender-phase control hidden when all dice are spent -> `test_school_abilities.py::test_kakita_3rd_dan_defender_phase_control_hidden_out_of_dice`
- [x] 3rd Dan defender-phase control visible with unspent action die, defaults to the "Select phase" sentinel (no bonus until a real phase is picked, hint text replaces the bonus display) -> `test_school_abilities.py::test_kakita_3rd_dan_defender_phase_control_visible_with_action_dice`
- [x] 3rd Dan bonus applied to roll, labeled in post-roll breakdown -> `test_school_abilities.py::test_kakita_3rd_dan_bonus_applied_to_attack_roll`
- [x] 3rd Dan bonus clamps to 0 when defender acts first (attacker phase > defender phase) -> `test_school_abilities.py::test_kakita_3rd_dan_bonus_clamps_when_defender_acts_first`
- [x] 3rd Dan bonus raises the attack probability chart live -> `test_school_abilities.py::test_kakita_3rd_dan_bonus_shifts_probability_chart`
- [x] 3rd Dan bonus uses the clicked action die's value when opened via that die's menu -> `test_school_abilities.py::test_kakita_3rd_dan_bonus_uses_clicked_die_value`
- [x] 3rd Dan dropdown "no remaining actions" (11) yields X*(11 - attacker_phase) bonus when picked explicitly -> `test_school_abilities.py::test_kakita_3rd_dan_phase_11_yields_max_bonus_for_no_remaining_actions`
- [x] 3rd Dan: Roll button disabled with "Select phase" default; tooltip explains; picking a phase enables the button -> `test_school_abilities.py::test_kakita_3rd_dan_roll_button_disabled_until_phase_picked`
- [x] 3rd Dan: picking "no remaining actions" (11) counts as an explicit selection and enables the Roll button -> `test_school_abilities.py::test_kakita_3rd_dan_roll_button_enabled_with_no_remaining_actions`
- [x] Kakita below 3rd Dan: Roll button is never gated by the (absent) phase dropdown -> `test_school_abilities.py::test_kakita_below_3rd_dan_roll_button_always_enabled`
- [x] Kakita below 3rd Dan doesn't render the bonus control -> `test_school_abilities.py::test_kakita_below_3rd_dan_no_bonus_control`
- [x] 3rd Dan bonus applies to Phase-0 iaijutsu attacks (attacker phase = 0) -> `test_school_abilities.py::test_kakita_3rd_dan_bonus_on_phase_zero_die`
- [x] Phase-0 Interrupt button not rendered for non-Kakita schools -> `test_school_abilities.py::test_kakita_interrupt_button_hidden_for_non_kakita`
- [x] Phase-0 Interrupt button visible on Kakita sheet inside the Actions panel -> `test_school_abilities.py::test_kakita_interrupt_button_visible_on_kakita_sheet`
- [x] Phase-0 Interrupt button disabled when fewer than 2 unspent eligible dice remain -> `test_school_abilities.py::test_kakita_interrupt_button_disabled_with_fewer_than_two_dice`
- [x] Phase-0 Interrupt click marks the 2 HIGHEST unspent non-athletics-only dice spent with the Kakita label -> `test_school_abilities.py::test_kakita_interrupt_button_spends_two_highest_dice`
- [x] Phase-0 Interrupt opens the attack modal with attack_variant='iaijutsu' and an "interrupt" banner (not the generic Phase-0-die banner) -> `test_school_abilities.py::test_kakita_interrupt_opens_iaijutsu_attack_modal_with_banner`
- [x] Phase-0 Interrupt 3rd Dan bonus uses attacker phase = 0 even though no Phase-0 die was spent -> `test_school_abilities.py::test_kakita_interrupt_uses_phase_zero_as_attacker_phase`
- [x] Phase-0 Interrupt suppresses the "out of action dice" / "no initiative" warning (cost was deliberate) -> `test_school_abilities.py::test_kakita_interrupt_suppresses_initiative_warning`
- [x] Phase-0 Interrupt roll does NOT consume an additional action die -> `test_school_abilities.py::test_kakita_interrupt_rolling_does_not_spend_a_third_die`
- [x] Phase-0 Interrupt attack modal uses the Kakita knack:iaijutsu:attack formula so a Dan 4 character's damage inherits the +5 from 4th Dan (iaijutsu) -> `test_school_abilities.py::test_kakita_interrupt_attack_inherits_4th_dan_damage_bonus`
- [x] Phase-0 Interrupt: closing the modal without rolling leaves the 2 dice spent (no refund) -> `test_school_abilities.py::test_kakita_interrupt_persists_after_modal_close`
- [x] 5th Dan Phase-0 Contest button visible on Dan 5 Kakita sheet -> `test_school_abilities.py::test_kakita_5th_dan_button_visible_on_dan_5_sheet`
- [x] 5th Dan button hidden below Dan 5 Kakita -> `test_school_abilities.py::test_kakita_below_5th_dan_hides_button`
- [x] 5th Dan button opens the dedicated contest modal in pre-phase -> `test_school_abilities.py::test_kakita_5th_dan_button_opens_contest_modal`
- [x] 5th Dan modal defaults "Opponent has iaijutsu" checkbox to true -> `test_school_abilities.py::test_kakita_5th_dan_modal_defaults_opponent_has_iaijutsu`
- [x] 5th Dan: unchecking "Opponent has iaijutsu" adds +5 to pre-roll bonus -> `test_school_abilities.py::test_kakita_5th_dan_opponent_without_iaijutsu_grants_plus_5`
- [x] 5th Dan 3rd Dan bonus applies with attacker_phase=0 (defender=10, X=2 -> +20) -> `test_school_abilities.py::test_kakita_5th_dan_3rd_dan_bonus_applies_with_attacker_phase_0`
- [x] 5th Dan roll applies both pre-roll bonuses (no-iaijutsu + 3rd Dan) to the contested total -> `test_school_abilities.py::test_kakita_5th_dan_roll_applies_bonuses`
- [x] 5th Dan damage scales up when the player wins the contest by 5+ -> `test_school_abilities.py::test_kakita_5th_dan_damage_scales_up_when_won_by_5`
- [x] 5th Dan damage scales down when the player loses the contest by 5+ -> `test_school_abilities.py::test_kakita_5th_dan_damage_scales_down_when_lost_by_5`
- [x] 5th Dan damage unchanged when the contest gap is less than 5 -> `test_school_abilities.py::test_kakita_5th_dan_damage_unchanged_when_diff_under_5`
- [x] 5th Dan button disabled after use; re-enabled on next initiative roll -> `test_school_abilities.py::test_kakita_5th_dan_button_disabled_after_use_until_next_initiative`
- [x] 5th Dan: cancel via × on the pre-phase does not consume the once-per-round flag -> `test_school_abilities.py::test_kakita_5th_dan_modal_cancel_before_roll_does_not_consume`
- [x] 5th Dan damage inherits the Kakita 4th Dan iaijutsu +5 flat -> `test_school_abilities.py::test_kakita_5th_dan_modal_inherits_4th_dan_damage_bonus`
- [x] 5th Dan opponent-skill dropdown defaults to rank 4 when "opponent has iaijutsu" is checked -> `test_school_abilities.py::test_kakita_5th_dan_opponent_skill_dropdown_defaults_to_4`
- [x] 5th Dan opponent-skill dropdown drops to rank 3 when the iaijutsu checkbox is unchecked -> `test_school_abilities.py::test_kakita_5th_dan_opponent_skill_drops_to_3_when_unchecked`
- [x] 5th Dan opponent-skill dropdown returns to rank 4 when the iaijutsu checkbox is re-checked -> `test_school_abilities.py::test_kakita_5th_dan_opponent_skill_back_to_4_when_rechecked`
- [x] 5th Dan contested-roll skill bonus: +5 per rank Kakita iaijutsu exceeds the opponent's picked skill -> `test_school_abilities.py::test_kakita_5th_dan_contest_skill_bonus_when_higher`
- [x] 5th Dan contested-roll skill bonus is 0 when ranks are equal -> `test_school_abilities.py::test_kakita_5th_dan_contest_skill_bonus_when_equal`
- [x] 5th Dan contested-roll skill bonus clamps to 0 when opponent rank is higher -> `test_school_abilities.py::test_kakita_5th_dan_contest_skill_bonus_when_lower`
- [x] 5th Dan pre-roll bonus includes the skill gap; post-roll breakdown labels it -> `test_school_abilities.py::test_kakita_5th_dan_contest_skill_bonus_shown_in_prebonus_and_breakdown`
- [x] 5th Dan contest + damage rolls (made by the server) are animated through animateDice (so animation / sound prefs apply) -> `test_school_abilities.py::test_kakita_5th_dan_uses_rollandanimate_for_contest`
- [x] 5th Dan section hidden before initiative is rolled (no action dice) -> `test_school_abilities.py::test_kakita_5th_dan_section_hidden_before_initiative`
- [x] 5th Dan section appears once action dice exist on the tracking bridge -> `test_school_abilities.py::test_kakita_5th_dan_section_appears_after_initiative`
- [x] 5th Dan section disappears when the Actions-panel Clear wipes all action dice -> `test_school_abilities.py::test_kakita_5th_dan_section_disappears_when_action_dice_cleared`
- [x] 5th Dan used flag persists through a page reload via adventureState -> `test_school_abilities.py::test_kakita_5th_dan_used_flag_persists_through_reload`

### Kitsune Warden

- [x] Selecting Kitsune Warden renders canonical rules text and "any non-Void" ring picker -> `test_school_selection.py::test_kitsune_warden_selection_renders_rules_text`
- [x] "Any non-Void" ring dropdown offers Air/Fire/Earth/Water (no Void) and persists choice -> `test_school_rings.py::test_kitsune_warden_any_non_void_dropdown_options`
- [x] 1st Dan three-pick picker dropdowns visible at Dan 1 -> `test_school_abilities.py::test_kitsune_1st_dan_three_picker_dropdowns_visible_at_dan_1`
- [x] 1st Dan picker includes iaijutsu option -> `test_school_abilities.py::test_kitsune_1st_dan_picker_includes_iaijutsu_option`
- [x] 1st Dan picks distinct (no duplicates) -> `test_school_abilities.py::test_kitsune_1st_dan_picks_distinct_no_duplicates`
- [x] 1st Dan pick extra die applied to roll -> `test_school_abilities.py::test_kitsune_1st_dan_pick_extra_die_applied_to_roll`
- [x] 1st Dan picks persist across reload -> `test_school_abilities.py::test_kitsune_1st_dan_picks_persist_across_reload`
- [x] 2nd Dan flexible-free-raise picker visible and saves -> `test_school_abilities.py::test_kitsune_2nd_dan_picker_visible_and_saves`
- [x] 3rd Dan skill picker excludes iaijutsu -> `test_school_abilities.py::test_kitsune_3rd_dan_skill_picker_excludes_iaijutsu`
- [x] 3rd Dan chosen skill offers raise button -> `test_school_abilities.py::test_kitsune_3rd_dan_chosen_skill_offers_raise_button`
- [x] 3rd Dan skill picker offers commune (in every slot, distinct across slots) but not absorb void -> `test_school_abilities.py::test_kitsune_3rd_dan_skill_picker_offers_commune_not_absorb_void`
- [x] 3rd Dan commune pick offers raise button on the commune knack roll -> `test_school_abilities.py::test_kitsune_3rd_dan_commune_pick_offers_raise_button`
- [x] 1st Dan picker offers commune but not absorb void -> `test_school_abilities.py::test_kitsune_1st_dan_picker_excludes_absorb_void`
- [x] 2nd Dan picker offers commune + iaijutsu but not absorb void -> `test_school_abilities.py::test_kitsune_2nd_dan_picker_offers_commune_and_iaijutsu_not_absorb_void`
- [x] 3rd Dan unpicked skill no raise button -> `test_school_abilities.py::test_kitsune_3rd_dan_unpicked_skill_no_raise_button`
- [x] 3rd Dan attack always offers raise -> `test_school_abilities.py::test_kitsune_3rd_dan_attack_always_offers_raise`
- [x] 3rd Dan wound check formula annotated even with no picks -> `test_school_abilities.py::test_kitsune_3rd_dan_wound_check_always_offers_raise`
- [x] 3rd Dan per-adventure counter visible -> `test_school_abilities.py::test_kitsune_3rd_dan_per_adventure_counter_visible`
- [x] 4th Dan athletics roll shows 10-dice floor -> `test_school_abilities.py::test_kitsune_4th_dan_athletics_roll_shows_10_dice_floor`
- [x] Below 4th Dan athletics uses normal formula -> `test_school_abilities.py::test_kitsune_below_4th_dan_athletics_uses_normal_formula`
- [x] 4th Dan athletics-attack hidden without athletics knack -> `test_school_abilities.py::test_kitsune_4th_dan_athletics_attack_hidden_without_athletics_knack`
- [x] 4th Dan school ring auto-raised on hitting Dan 4 (any non-Void) -> `test_school_abilities.py::test_kitsune_4th_dan_school_ring_auto_raise_for_water_choice`
- [x] Special Ability skill submenu visible when school ring higher than skill ring -> `test_school_abilities.py::test_kitsune_skill_submenu_visible_when_school_ring_higher_than_skill_ring`
- [x] Special Ability skill submenu hidden when skill already uses school ring -> `test_school_abilities.py::test_kitsune_skill_submenu_hidden_when_skill_already_uses_school_ring`
- [x] Special Ability skill submenu hidden when ring values equal -> `test_school_abilities.py::test_kitsune_skill_submenu_hidden_when_ring_values_equal`
- [x] Special Ability skill submenu hidden for iaijutsu -> `test_school_abilities.py::test_kitsune_skill_submenu_hidden_for_iaijutsu`
- [x] Absorb Void stays per-adventure for Kitsune Warden (no per-day Reset button) -> `test_school_abilities.py::test_kitsune_warden_absorb_void_has_no_per_day_reset_button`
- [x] Special Ability skill swap uses school ring in roll formula -> `test_school_abilities.py::test_kitsune_skill_swap_uses_school_ring_in_roll_formula`
- [x] Special Ability skill swap result panel shows annotation -> `test_school_abilities.py::test_kitsune_skill_swap_results_panel_shows_special_ability_annotation`
- [x] Special Ability annotation hidden when no swap used (regression) -> `test_school_abilities.py::test_kitsune_skill_swap_no_annotation_without_swap`
- [x] Special Ability skill swap with void spend carries through -> `test_school_abilities.py::test_kitsune_skill_swap_with_void_spend_carries_through`
- [x] Special Ability attack-modal checkbox visible and swaps probability table -> `test_school_abilities.py::test_kitsune_attack_modal_checkbox_visible_and_swaps_probability_table`
- [x] Special Ability attack-modal checkbox hidden when ring values equal (school ring = Fire = default) -> `test_school_abilities.py::test_kitsune_attack_modal_checkbox_hidden_when_ring_values_equal`
- [x] Special Ability iaijutsu knack roll has no kitsune_swap -> `test_school_abilities.py::test_kitsune_attack_modal_checkbox_hidden_for_iaijutsu_attack`
- [x] Special Ability wound-check modal checkbox visible and swaps probability table -> `test_school_abilities.py::test_kitsune_wc_modal_checkbox_visible_and_swaps_probability_table`
- [x] Special Ability wound-check checkbox hidden when school ring is Water (default) -> `test_school_abilities.py::test_kitsune_wc_modal_checkbox_hidden_when_school_ring_is_water`
- [x] Special Ability attack-modal swap persists into roll-results annotation -> `test_school_abilities.py::test_kitsune_attack_modal_swap_persists_into_roll_results_annotation`
- [x] Special Ability wound-check modal swap persists into roll-results annotation -> `test_school_abilities.py::test_kitsune_wc_modal_swap_persists_into_roll_results_annotation`
- [x] Special Ability parry swap checkbox visible in the parry modal when school ring higher than Air -> `test_school_abilities.py::test_kitsune_parry_menu_shows_swap_block_when_school_ring_higher_than_air`
- [x] Special Ability parry swap checkbox hidden when school ring is Air -> `test_school_abilities.py::test_kitsune_parry_menu_no_swap_block_when_school_ring_is_air`
- [x] Special Ability parry swap checkbox hidden when school ring value equals Air value -> `test_school_abilities.py::test_kitsune_parry_menu_no_swap_block_when_school_ring_value_equals_air_value`
- [x] Special Ability parry school-ring entry uses school ring in formula -> `test_school_abilities.py::test_kitsune_parry_school_ring_entry_uses_school_ring_in_formula`
- [x] Special Ability parry predeclared school-ring entry includes +5 -> `test_school_abilities.py::test_kitsune_parry_predeclared_school_ring_entry_includes_plus_5`
- [x] Special Ability parry swap with void spend carries through -> `test_school_abilities.py::test_kitsune_parry_swap_with_void_spend_carries_through`
- [x] Iaijutsu duel offers no Special Ability swap -> `test_iaijutsu_duel.py::test_kitsune_warden_iaijutsu_duel_offers_no_special_ability_swap`
- [x] Iaijutsu strike roll menu has no swap submenu -> `test_iaijutsu_duel.py::test_kitsune_warden_iaijutsu_strike_has_no_swap_in_roll_menu`
- [x] Special Ability skill submenu hidden when Air equals Water in value -> `test_school_abilities.py::test_kitsune_skill_submenu_hidden_when_air_equals_water_in_value`

### Kitsuki

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_kitsuki_1st_dan_behavioral`
- [x] 2nd Dan behavioral interrogation bonus -> `test_school_abilities.py::test_kitsuki_2nd_dan_behavioral`
- [x] 3rd Dan spend raise on investigation -> `test_school_abilities.py::test_kitsuki_3rd_dan_investigation_raises`
- [x] Water ring bonus on interrogation rolls -> `test_school_abilities.py::test_kitsuki_water_interrogation_behavioral`
- [x] 5th Dan ring reduction note displayed -> `test_school_abilities.py::test_kitsuki_5th_dan_ring_note_behavioral`

### Kuni

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_kuni_1st_dan_behavioral`
- [x] 2nd Dan behavioral interrogation bonus -> `test_school_abilities.py::test_kuni_2nd_dan_behavioral`
- [x] 3rd Dan spend raise on interrogation -> `test_school_abilities.py::test_kuni_3rd_dan_interrogation_raises`
- [x] 5th Dan reflect damage behavioral flow -> `test_school_abilities.py::test_kuni_5th_dan_reflect_behavioral`
- [x] 5th Dan reflect damage UI elements appear -> `test_school_abilities.py::test_kuni_5th_dan_reflect_damage_ui`

### Matsu

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_matsu_1st_dan_behavioral`
- [x] 2nd Dan behavioral iaijutsu bonus -> `test_school_abilities.py::test_matsu_2nd_dan_behavioral`
- [x] 3rd Dan VP wound check bonus apply and undo -> `test_school_abilities.py::test_matsu_3rd_dan_vp_wc_bonus_behavioral`
- [x] 4th Dan double attack near-miss behavioral -> `test_school_abilities.py::test_matsu_4th_dan_near_miss_behavioral`
- [x] 5th Dan LW reset note after dealing serious wounds -> `test_school_abilities.py::test_matsu_5th_dan_lw_reset_note_behavioral`
- [x] Initiative always rolls 10 dice -> `test_school_abilities.py::test_matsu_10_dice_initiative_behavioral`

### Mantis Wave-Treader

- [x] 1st Dan grants +1 rolled die on initiative, athletics (all four rings), and wound check -> `test_school_abilities.py::test_mantis_1st_dan_formula_extra_die`
- [x] 2nd Dan editor picker appears at Dan>=2, lists eligible options (no initiative/worldliness), saves via autosave -> `test_school_abilities.py::test_mantis_2nd_dan_editor_picker_visible_and_saves`
- [x] 2nd Dan attack choice: labeled in attack modal pre-roll Bonuses and post-roll breakdown -> `test_school_abilities.py::test_mantis_2nd_dan_attack_choice_labeled`
- [x] 2nd Dan parry choice: labeled in post-roll breakdown -> `test_school_abilities.py::test_mantis_2nd_dan_parry_choice_labeled`
- [x] 2nd Dan skill choice: +5 applied and labeled -> `test_school_abilities.py::test_mantis_2nd_dan_skill_choice_labeled`
- [x] 2nd Dan knack choice (iaijutsu): +5 applied and labeled -> `test_school_abilities.py::test_mantis_2nd_dan_knack_choice_labeled`
- [x] 2nd Dan wound-check choice: WC modal Bonuses row shows +5 -> `test_school_abilities.py::test_mantis_2nd_dan_wound_check_choice_labeled`
- [x] 2nd Dan damage choice: attack modal pre-roll Damage bonuses AND post-roll damage breakdown show +5 -> `test_school_abilities.py::test_mantis_2nd_dan_damage_choice_labeled`
- [x] 2nd Dan switch moves the bonus from attack to wound-check -> `test_school_abilities.py::test_mantis_2nd_dan_switch_choice_moves_bonus`
- [x] Posture tracker block renders on Mantis sheets with both posture buttons -> `test_school_abilities.py::test_mantis_posture_tracker_visibility`
- [x] Posture tracker absent on non-Mantis sheets -> `test_school_abilities.py::test_mantis_posture_tracker_absent_on_non_mantis`
- [x] Clicking a posture advances the phase counter, records it in postureHistory, shows the "Current: Phase X - posture" line, and persists across reload -> `test_school_abilities.py::test_mantis_posture_tracker_advance`
- [x] Both posture buttons disable after 10 picks (phase 11) -> `test_school_abilities.py::test_mantis_posture_tracker_disable_at_11`
- [x] Rolling initiative resets posturePhase to 1 and empties postureHistory -> `test_school_abilities.py::test_mantis_posture_tracker_reset_on_initiative`
- [x] Clicking the action-dice Clear button also resets the posture tracker -> `test_school_abilities.py::test_mantis_posture_tracker_reset_on_action_dice_clear`
- [x] Posture tracker shows "+5 attack rolls, +5 damage rolls" summary in offensive -> `test_school_abilities.py::test_mantis_posture_tracker_bonus_summary_offensive`
- [x] Posture tracker shows "+5 wound checks, +5 TN to be hit" summary in defensive -> `test_school_abilities.py::test_mantis_posture_tracker_bonus_summary_defensive`
- [x] Toggling posture mid-round updates the summary -> `test_school_abilities.py::test_mantis_posture_tracker_bonus_summary_toggles`
- [x] Offensive posture overlays "+5 from offensive posture" in attack modal pre-roll Bonuses and Damage bonuses rows -> `test_school_abilities.py::test_mantis_offensive_posture_attack_pre_roll_bonuses`
- [x] Offensive posture adds +5 to atkRollTotal and shows labeled entry in post-roll breakdown -> `test_school_abilities.py::test_mantis_offensive_posture_attack_post_roll_breakdown`
- [x] Offensive posture adds "+5 flat from offensive posture" to atkComputeDamage parts (pre-roll preview AND post-roll damage-result breakdown) -> `test_school_abilities.py::test_mantis_offensive_posture_damage_preview_and_result`
- [x] Defensive posture bumps the sheet's TN-to-be-hit display by +5 with a tooltip; swapping posture toggles the bump -> `test_school_abilities.py::test_mantis_defensive_posture_tn_display_bumps`
- [x] Defensive posture overlays "+5 from defensive posture" in the WC modal pre-roll Bonuses and post-roll breakdown -> `test_school_abilities.py::test_mantis_defensive_posture_wc_modal_overlay`
- [x] No posture selected -> no posture labels leak into the attack modal -> `test_school_abilities.py::test_mantis_no_posture_no_overlay`
- [x] 5th Dan accumulator sub-block hidden when postureHistory is empty -> `test_school_abilities.py::test_mantis_5th_dan_accumulator_block_hidden_with_no_history`
- [x] 5th Dan accumulator sub-block absent on Dan 4 Mantis -> `test_school_abilities.py::test_mantis_5th_dan_accumulator_block_absent_at_dan_4`
- [x] 5th Dan accumulator counts offensive phases correctly -> `test_school_abilities.py::test_mantis_5th_dan_accumulator_counts_offensive`
- [x] 5th Dan accumulator shows both offensive and defensive lines with mixed history -> `test_school_abilities.py::test_mantis_5th_dan_accumulator_counts_mixed`
- [x] 5th Dan accumulator derived from postureHistory so it auto-resets on initiative roll -> `test_school_abilities.py::test_mantis_5th_dan_accumulator_resets_on_initiative`
- [x] 5th Dan offensive accumulator labeled in attack modal pre-roll Bonuses + Damage bonuses rows (independent of current posture) -> `test_school_abilities.py::test_mantis_5th_dan_attack_modal_pre_roll_includes_accumulator`
- [x] rollAttack snapshots 5th Dan offensive accumulator into formula.bonuses (post-roll breakdown + atkRollTotal include it, stacked with current-posture +5) -> `test_school_abilities.py::test_mantis_5th_dan_attack_post_roll_snapshot`
- [x] atkComputeDamage pushes labeled 5th Dan offensive accumulator line into parts, stacking with current-posture +5 -> `test_school_abilities.py::test_mantis_5th_dan_damage_accumulator_in_parts`
- [x] WC modal pre-roll Bonuses row and post-roll breakdown show labeled 5th Dan defensive accumulator (independent of current posture) -> `test_school_abilities.py::test_mantis_5th_dan_wc_modal_defensive_accumulator`
- [x] TN display reflects base + defensive-posture +5 + 5th Dan accumulator; enumerated tooltip lists both; switching to offensive keeps only the accumulator -> `test_school_abilities.py::test_mantis_5th_dan_tn_display_bumps_with_accumulator`
- [x] Dan 4 Mantis: current-posture +5 lands but no 5th Dan accumulator label -> `test_school_abilities.py::test_mantis_dan_4_no_accumulator_on_attack`
- [x] 3rd Dan offensive button hidden when no posture selected -> `test_school_abilities.py::test_mantis_3rd_dan_button_hidden_without_posture`
- [x] 3rd Dan offensive button hidden in defensive posture -> `test_school_abilities.py::test_mantis_3rd_dan_button_hidden_in_defensive_posture`
- [x] 3rd Dan offensive button hidden when no unspent action dice remain -> `test_school_abilities.py::test_mantis_3rd_dan_button_hidden_with_no_unspent_action_dice`
- [x] 3rd Dan offensive button absent on Dan 2 Mantis -> `test_school_abilities.py::test_mantis_3rd_dan_button_hidden_on_dan_2`
- [x] Clicking 3rd Dan offensive button spends the lowest unspent action die (labeled) and bumps offensive3rdDanAccum by X -> `test_school_abilities.py::test_mantis_3rd_dan_click_spends_die_and_accumulates`
- [x] Two clicks stack the accumulator at 2X and spend two dice -> `test_school_abilities.py::test_mantis_3rd_dan_two_spends_stack_accumulator`
- [x] Next attack modal pre-roll Bonuses + post-roll breakdown include +X from Mantis 3rd Dan (offensive) -> `test_school_abilities.py::test_mantis_3rd_dan_next_attack_includes_accumulator`
- [x] atkComputeDamage parts include labeled +X flat from Mantis 3rd Dan (offensive) -> `test_school_abilities.py::test_mantis_3rd_dan_damage_includes_accumulator`
- [x] Rolling initiative zeros offensive3rdDanAccum (via resetMantisRound) -> `test_school_abilities.py::test_mantis_3rd_dan_resets_on_initiative`
- [x] 3rd Dan defensive button hidden without posture selected -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_button_hidden_without_posture`
- [x] 3rd Dan defensive button hidden in offensive posture -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_button_hidden_in_offensive_posture`
- [x] 3rd Dan defensive button hidden when no unspent action dice -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_button_hidden_no_action_dice`
- [x] 3rd Dan defensive button absent on Dan 2 Mantis -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_button_absent_on_dan_2`
- [x] Clicking 3rd Dan defensive button spends the highest-value unspent regular action die (labeled) and bumps defensive3rdDanAccum by X -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_click_spends_die_and_accumulates`
- [x] Defensive 3rd Dan button prefers the Mantis 4th Dan bonus die over regular action dice -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_prefers_4th_dan_die`
- [x] Offensive 3rd Dan button prefers the Mantis 4th Dan bonus die over regular action dice -> `test_school_abilities.py::test_mantis_3rd_dan_offensive_prefers_4th_dan_die`
- [x] Defensive 3rd Dan button spends the HIGHEST-value unspent regular die when no 4th Dan die is present -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_spends_highest_regular_die`
- [x] Two defensive spends stack at 2X -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_two_spends_stack`
- [x] WC modal pre-roll Bonuses + post-roll breakdown include +X from Mantis 3rd Dan (defensive) -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_wc_overlay`
- [x] TN display includes +5 current posture + +X 3rd Dan accumulator; enumerated tooltip lists each contribution; inline "+X 3rd Dan" label visible -> `test_school_abilities.py::test_mantis_3rd_dan_defensive_tn_display`
- [x] Action-die menu: neither 3rd Dan item shown without a posture -> `test_school_abilities.py::test_mantis_3rd_dan_action_die_menu_hidden_without_posture`
- [x] Action-die menu: offensive 3rd Dan item shown (defensive hidden) in offensive posture -> `test_school_abilities.py::test_mantis_3rd_dan_action_die_menu_offensive_only_in_offensive`
- [x] Action-die menu: defensive 3rd Dan item shown (offensive hidden) in defensive posture -> `test_school_abilities.py::test_mantis_3rd_dan_action_die_menu_defensive_only_in_defensive`
- [x] Action-die menu: neither 3rd Dan item present on Dan 2 Mantis -> `test_school_abilities.py::test_mantis_3rd_dan_action_die_menu_absent_on_dan_2`
- [x] Action-die menu: offensive 3rd Dan click spends the clicked die (labeled) and bumps offensive accumulator by X -> `test_school_abilities.py::test_mantis_3rd_dan_action_die_offensive_spends_specific_die`
- [x] Action-die menu: defensive 3rd Dan click spends the clicked die (labeled) and bumps defensive accumulator by X -> `test_school_abilities.py::test_mantis_3rd_dan_action_die_defensive_spends_specific_die`
- [x] Clear bonuses button zeros postureHistory, both 3rd Dan accumulators, and action dice -> `test_school_abilities.py::test_mantis_clear_bonuses_zeros_everything`
- [x] Clear bonuses button hidden on a fresh sheet with no round state -> `test_school_abilities.py::test_mantis_clear_bonuses_button_hidden_when_empty`
- [x] Action-dice "Clear" button is equivalent to Clear bonuses (wipes everything) -> `test_school_abilities.py::test_mantis_action_dice_clear_equivalent_to_clear_bonuses`
- [x] Defensive posture raises WC probability-table passChance / lowers expectedSW -> `test_school_abilities.py::test_mantis_wc_probability_shifts_with_defensive_posture`
- [x] Spending 3rd Dan defensive button raises WC probability-table passChance further -> `test_school_abilities.py::test_mantis_wc_probability_shifts_with_3rd_dan_defensive`
- [x] 5th Dan defensive-posture-count accumulator shifts WC probability table -> `test_school_abilities.py::test_mantis_wc_probability_shifts_with_5th_dan_defensive_count`
- [x] Posture +5, 5th Dan accum, 3rd Dan accum all stack in the probability table; Bonuses row lists all three labeled entries -> `test_school_abilities.py::test_mantis_wc_probability_all_three_stack`
- [x] 4th Dan: rolling initiative appends a deterministic value-1 die flagged mantis_4th_dan + athletics_only -> `test_school_abilities.py::test_mantis_4th_dan_athletics_die_appended_after_initiative`
- [x] 4th Dan die renders with data-die-mantis-4th-dan + movement/athletics/3rd-Dan restriction tooltip -> `test_school_abilities.py::test_mantis_4th_dan_die_renders_with_testable_markup`
- [x] 4th Dan die is spendable via spendActionDie -> `test_school_abilities.py::test_mantis_4th_dan_die_spendable`
- [x] 4th Dan die regenerated on next initiative roll -> `test_school_abilities.py::test_mantis_4th_dan_die_regenerated_on_next_initiative`
- [x] 4th Dan die cleared by Clear bonuses button -> `test_school_abilities.py::test_mantis_4th_dan_die_cleared_by_clear_bonuses`
- [x] Dan 3 Mantis does not get the 4th Dan bonus die -> `test_school_abilities.py::test_mantis_dan_3_no_4th_dan_die`
- [x] Non-Mantis Dan 4 does not get the 4th Dan bonus die -> `test_school_abilities.py::test_non_mantis_dan_4_no_4th_dan_die`
- [x] 4th Dan die's athletics_only + mantis_4th_dan flags survive a page reload -> `test_school_abilities.py::test_mantis_4th_dan_die_flags_survive_reload`
- [x] Regular Mantis action-die menu hides Athletics Attack/Parry/Predeclared Parry -> `test_school_abilities.py::test_mantis_regular_die_menu_hides_athletics_options`
- [x] Mantis 4th Dan die menu shows only Athletics variants + Mantis 3rd Dan (no regular combat) -> `test_school_abilities.py::test_mantis_4th_dan_die_menu_shows_only_athletics_and_3rd_dan`
- [x] Mantis Attack skill menu offers melee and archery but no athletics attack -> `test_school_abilities.py::test_mantis_attack_skill_menu_no_athletics_choice`
- [x] Mantis Parry skill menu has no Athletics Parry row -> `test_school_abilities.py::test_mantis_parry_skill_menu_no_athletics_row`
- [x] Togashi Attack skill menu still shows the athletics choice -> `test_school_abilities.py::test_togashi_attack_skill_menu_shows_athletics_choice`
- [x] Togashi Parry skill menu still shows the Athletics Parry row -> `test_school_abilities.py::test_togashi_parry_skill_menu_shows_athletics_row`
- [x] Togashi regular action-die menu still shows Athletics options -> `test_school_abilities.py::test_togashi_regular_die_menu_shows_athletics_options`
- [x] Togashi all-athletics initiative variant flags every action die athletics_only and renders them blue -> `test_school_abilities.py::test_togashi_all_athletics_variant_dice_render_blue`

### Merchant

- [x] Post-roll VP buttons visible -> `test_school_abilities.py::test_merchant_post_roll_vp_buttons`
- [x] Post-roll VP spending works -> `test_school_abilities.py::test_merchant_post_roll_vp_spending`
- [x] Pre-roll menu has no VP options -> `test_school_abilities.py::test_merchant_pre_roll_menu_has_no_vp_options`
- [x] Spend 1 VP button clickable multiple times -> `test_school_abilities.py::test_merchant_spend_one_vp_button_clickable_multiple_times`
- [x] Spend 1 VP preserves existing dice and adds one new die -> `test_school_abilities.py::test_merchant_spend_one_vp_preserves_existing_dice`
- [x] 5th Dan reroll button visible at Dan 5 -> `test_school_abilities.py::test_merchant_5th_dan_reroll_button_visible_at_dan_5`
- [x] 5th Dan reroll button hidden below Dan 5 -> `test_school_abilities.py::test_merchant_5th_dan_reroll_hidden_below_dan_5`
- [x] 5th Dan reroll requires sum >= 5*(count-1) -> `test_school_abilities.py::test_merchant_5th_dan_reroll_constraint_enforced`
- [x] 5th Dan reroll shows +/- delta in breakdown -> `test_school_abilities.py::test_merchant_5th_dan_reroll_applies_delta_bullet`
- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_merchant_1st_dan_behavioral`
- [x] 2nd Dan behavioral interrogation bonus -> `test_school_abilities.py::test_merchant_2nd_dan_behavioral`
- [x] 3rd Dan spend raise on sincerity -> `test_school_abilities.py::test_merchant_3rd_dan_sincerity_raises`

### Mirumoto

- [x] 3rd Dan round points counter UI -> `test_school_abilities.py::test_mirumoto_round_points_counter`
- [x] Round points display and spending buttons -> `test_school_abilities.py::test_mirumoto_round_points_display_and_buttons`
- [x] 3rd Dan round points auto-refill on initiative roll -> `test_school_abilities.py::test_mirumoto_3rd_dan_initiative_refills_round_points`
- [x] 3rd Dan no refresh message when pool already full -> `test_school_abilities.py::test_mirumoto_3rd_dan_initiative_no_message_when_pool_full`
- [x] 3rd Dan pool is NOT refilled by non-initiative rolls -> `test_school_abilities.py::test_non_initiative_roll_does_not_trigger_reset`
- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_mirumoto_1st_dan_behavioral`
- [x] 2nd Dan behavioral parry bonus -> `test_school_abilities.py::test_mirumoto_2nd_dan_behavioral`
- [x] Parry roll adds temp VP -> `test_school_abilities.py::test_mirumoto_parry_temp_vp_behavioral`
- [x] 5th Dan VP spending +10 on combat rolls -> `test_school_abilities.py::test_mirumoto_5th_dan_vp_plus_10`
- [x] 5th Dan VP spending gives NO +10 on a non-combat roll: a skill roll with 1 void spent keeps its flat bonus, the 5th Dan bullet stays hidden, and the formulas carry `is_combat_roll` (false for the skill, true for parry) -> `test_school_abilities.py::test_mirumoto_5th_dan_vp_no_bonus_on_a_skill_roll`
- [x] 5th Dan +10/VP reflected in attack and wound check probability charts -> `test_school_abilities.py::test_mirumoto_5th_dan_prob_charts_include_bonus`
- [x] 4th Dan probability charts do NOT include +10/VP bonus -> `test_school_abilities.py::test_mirumoto_4th_dan_prob_charts_no_bonus`
- [x] 4th Dan failed parry reduced bonus damage dice -> `test_school_abilities.py::test_mirumoto_4th_dan_parry_reduction_behavioral`

### Otaku

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_otaku_1st_dan_behavioral`
- [x] 2nd Dan behavioral wound check bonus -> `test_school_abilities.py::test_otaku_2nd_dan_behavioral`
- [x] 4th Dan lunge extra die after failed parry -> `test_school_abilities.py::test_otaku_4th_dan_lunge_parry_behavioral`
- [x] 5th Dan trade dice for SW pre-roll checkbox -> `test_school_abilities.py::test_otaku_5th_dan_trade_dice_behavioral`

### Priest

- [x] 1st Dan skill selection dropdown -> `test_school_abilities.py::test_priest_1st_dan_skill_selection`
- [x] 1st Dan picker: skills-only slot (no precepts, no combat rolls) + combat-roll-only slot; precepts auto +1 die, picked skill and combat roll +1 die, picks persist in editor -> `test_school_abilities.py::test_priest_1st_dan_picker_skill_and_combat_slots`
- [x] 1st Dan partial pick: publishes fine, View Sheet lists "1 of 2 roll types still need to be chosen" -> `test_school_abilities.py::test_priest_1st_dan_partial_pick_is_soft_validation_issue`
- [x] Pontificate is rolled with whichever of Water/Air is higher (badge advertises both, modal label uses the higher ring) -> `test_school_abilities.py::test_pontificate_picks_higher_of_water_and_air_in_roll_modal`
- [x] Pontificate menu: each main option (Roll / Spend N void) expands on hover into a submenu of eligible basic skills; excludes sneaking/heraldry/investigation -> `test_pontificate.py::test_pontificate_menu_has_skill_submenu`, `::test_pontificate_void_option_has_skill_submenu`
- [x] Pontificate "(as <skill>)" roll inherits that skill's bonuses, titles "Pontificate (as Bragging)", and records the skill in the roll key/history -> `test_pontificate.py::test_pontificate_as_skill_rolls_with_bonuses`
- [x] Plain Pontificate from a main menu option carries no skill bonuses -> `test_pontificate.py::test_plain_pontificate_has_no_skill_bonuses`
- [ ] Special ability "all 10 rituals" link on character sheet -> `test_school_abilities.py::test_priest_sheet_links_to_rituals`
- [ ] Special ability "all 10 rituals" link in school selection editor -> `test_school_selection.py::test_priest_special_ability_links_to_rituals`
- [ ] Non-Priest school's special ability has no rituals link in editor -> `test_school_selection.py::test_non_priest_special_ability_has_no_external_link`
- [x] 2nd Dan Honor bonus roll free raise -> `test_school_abilities.py::test_priest_2nd_dan_behavioral`
- [x] 5th Dan Conviction pool refreshes on initiative roll -> `test_school_abilities.py::test_priest_5th_dan_initiative_refreshes_conviction`
- [x] 5th Dan no refresh message when Conviction pool full -> `test_school_abilities.py::test_priest_5th_dan_initiative_no_message_when_conviction_unspent`
- [x] 4th Dan Conviction is NOT refreshed by initiative (per-day, not per-round) -> `test_school_abilities.py::test_priest_4th_dan_initiative_does_not_reset_conviction`
- [ ] Bless conversation topic button rolls 2k1 with correct title -> `test_school_abilities.py::test_priest_bless_conversation_topic_rolls_2k1`
- [ ] Bless research button rolls 2k1 with correct title -> `test_school_abilities.py::test_priest_bless_research_rolls_2k1`
- [ ] Bless buttons expose full rules text in a hover tooltip -> `test_school_abilities.py::test_priest_bless_buttons_have_rules_tooltips`
- [ ] Bless roll allows Conviction to be spent (+1 per point) -> `test_school_abilities.py::test_priest_bless_roll_allows_conviction_spending`
- [ ] Bless roll skips the pre-roll VP menu (no void spending) -> `test_school_abilities.py::test_priest_bless_roll_offers_no_void_spending`
- [ ] Bless buttons do not render for non-Priest characters -> `test_school_abilities.py::test_priest_bless_buttons_absent_on_non_priest`
- [ ] Impaired 10 with a party priest shows "<priest> priest blessed for 10 rerolls" button -> `test_school_abilities.py::test_priest_bless_reroll_button_shows_on_impaired_10`
- [ ] Priest-bless-reroll button tooltip quotes the sick-or-impaired ritual -> `test_school_abilities.py::test_priest_bless_reroll_button_tooltip_has_rules_text`
- [ ] Clicking the button rerolls the 10s and updates keptSum + baseTotal -> `test_school_abilities.py::test_priest_bless_reroll_replaces_10s_and_updates_total`
- [ ] After the reroll clears the 10s, the button auto-hides -> `test_school_abilities.py::test_priest_bless_reroll_button_hides_after_click`
- [ ] Button never shows when there is no priest in the party -> `test_school_abilities.py::test_priest_bless_reroll_button_hidden_without_party_priest`
- [ ] Button never shows when the character is not Impaired -> `test_school_abilities.py::test_priest_bless_reroll_button_hidden_when_not_impaired`

#### Priest 3rd Dan - Precepts Dice Pool

- [x] Roll Pool section visible only for priests at 3rd Dan or higher -> `test_school_abilities.py::test_priest_3rd_dan_pool_button_visible_only_for_priest_3rd_dan`
- [x] Rolling Pool creates a pool of size equal to precepts skill rank -> `test_school_abilities.py::test_priest_3rd_dan_roll_creates_pool_of_size_equal_to_precepts`
- [x] Clear button empties the pool and restores the Roll button -> `test_school_abilities.py::test_priest_3rd_dan_clear_button_empties_pool`
- [x] Pool persists across page reload -> `test_school_abilities.py::test_priest_3rd_dan_pool_persists_across_reload`
- [x] Action-dice Clear does NOT wipe the precepts pool -> `test_school_abilities.py::test_priest_3rd_dan_pool_not_cleared_by_action_dice_clear`
- [x] Initiative roll does NOT wipe the precepts pool -> `test_school_abilities.py::test_priest_3rd_dan_pool_not_cleared_by_initiative_roll`
- [x] Per-adventure reset clears the precepts pool -> `test_school_abilities.py::test_priest_3rd_dan_adventure_reset_clears_pool`
- [x] Reset confirm modal lists "Clear precepts pool (N dice)" when non-empty -> `test_school_abilities.py::test_priest_3rd_dan_reset_modal_lists_pool_clear`
- [x] Global Reset button stays enabled when the only clearable state is the pool -> `test_school_abilities.py::test_priest_3rd_dan_reset_button_enabled_with_only_pool`
- [x] Precepts pool renders on priest's own parry roll -> `test_school_abilities.py::test_priest_3rd_dan_pool_appears_on_own_parry_roll`
- [x] Precepts pool renders on FAILED attack rolls (swap can turn a miss into a hit) -> `test_school_abilities.py::test_priest_3rd_dan_pool_shows_on_missed_attack`
- [x] Precepts pool renders on priest's own wound check -> `test_school_abilities.py::test_priest_3rd_dan_pool_appears_on_own_wound_check`
- [x] Precepts pool does NOT render on a non-qualifying roll (knack, skill) -> `test_school_abilities.py::test_priest_3rd_dan_pool_does_not_appear_on_skill_roll`
- [x] Predicate excludes iaijutsu-duel knack but includes combat-iaijutsu attack -> `test_school_abilities.py::test_priest_3rd_dan_pool_predicate_excludes_iaijutsu_duel`
- [x] Empty pool produces no pool block even on a qualifying roll -> `test_school_abilities.py::test_priest_3rd_dan_empty_pool_does_not_render_block`
- [x] Party ally sees priest's pool in their attack modal -> `test_school_abilities.py::test_ally_sees_priest_3rd_dan_pool_on_attack_roll`
- [x] Priest can swap a pool die with a strictly-lower rolled die -> `test_school_abilities.py::test_priest_3rd_dan_swap_pool_die_with_lower_rolled_die`
- [x] Swap promotes a previously-unkept die into the kept set -> `test_school_abilities.py::test_priest_3rd_dan_swap_promotes_unkept_die_into_kept`
- [x] Swap menu dedupes same-value rolled dice -> `test_school_abilities.py::test_priest_3rd_dan_swap_menu_dedupes_rolled_values`
- [x] Self-swap menu is disabled only when every rolled die exactly equals the pool die (otherwise the priest can swap in either direction, including impair-and-refresh) -> `test_school_abilities.py::test_priest_3rd_dan_self_swap_menu_disabled_only_when_all_rolled_equal`
- [x] Ally-swap menu shows "No lower rolled dice" when no strictly-lower rolled die exists -> `test_school_abilities.py::test_priest_3rd_dan_ally_swap_menu_disabled_when_no_lower`
- [x] Priest can impair their own roll by swapping a LOW pool die for a HIGH kept die (refreshes the pool) -> `test_school_abilities.py::test_priest_3rd_dan_self_swap_can_impair_roll_to_refresh_pool`
- [x] Equal-value rolled die is excluded from the swap menu -> `test_school_abilities.py::test_priest_3rd_dan_equal_value_rolled_die_excluded_from_menu`
- [x] Clicking a pool die opens its swap dropdown; clicking again closes it -> `test_school_abilities.py::test_priest_3rd_dan_swap_dropdown_opens_and_closes`
- [x] Swap dropdown stays inside the viewport (fixed positioning + horizontal clamp) -> `test_school_abilities.py::test_priest_3rd_dan_swap_menu_stays_within_viewport`
- [x] Swap dropdown closes on any outside click (document-level listener) -> `test_school_abilities.py::test_priest_3rd_dan_swap_menu_closes_on_outside_click`
- [x] Ally swap updates ally's roll and broadcasts new pool to the priest -> `test_school_abilities.py::test_ally_swaps_priest_pool_die_and_broadcasts`
- [x] Ally swap rejects equal-or-higher rolled dice even if invoked directly -> `test_school_abilities.py::test_ally_swap_strictly_rejects_equal_or_higher_rolled_die`

### Shiba

- [x] Parry damage button visible -> `test_school_abilities.py::test_shiba_parry_damage_button`
- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_shiba_1st_dan_behavioral`
- [x] 2nd Dan behavioral parry bonus -> `test_school_abilities.py::test_shiba_2nd_dan_behavioral`
- [x] 4th Dan wound check 3k1 bonus -> `test_school_abilities.py::test_shiba_4th_dan_3k1_wound_check_behavioral`
- [x] 5th Dan parry TN note displayed -> `test_school_abilities.py::test_shiba_5th_dan_parry_tn_note`

### Shinjo

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_shinjo_1st_dan_behavioral`
- [x] 2nd Dan behavioral parry bonus -> `test_school_abilities.py::test_shinjo_2nd_dan_behavioral`
- [x] 4th Dan initiative highest die set to 1 -> `test_school_abilities.py::test_shinjo_4th_dan_initiative_highest_1_behavioral`
- [x] 5th Dan parry excess applied to wound check -> `test_school_abilities.py::test_shinjo_5th_dan_parry_excess_behavioral`
- [x] 5th Dan banked excess surfaces in the Tracking section and WC "Apply +N" buttons carry a "5th Dan bonus" label -> `test_school_abilities.py::test_shinjo_5th_dan_banked_excess_in_tracking_section`
- [x] 5th Dan Bank Excess button re-enables on subsequent parry rolls and accumulates entries -> `test_school_abilities.py::test_shinjo_5th_dan_bank_excess_resets_between_parry_rolls`
- [x] Special Ability: phase-bonus control suppressed when no action dice (warning fires instead) -> `test_school_abilities.py::test_shinjo_phase_bonus_hidden_without_initiative`
- [x] Special Ability: phase-bonus control suppressed when all dice are spent -> `test_school_abilities.py::test_shinjo_phase_bonus_hidden_out_of_dice`
- [x] Special Ability: phase-bonus dropdown visible on attack modal when action dice exist -> `test_school_abilities.py::test_shinjo_phase_bonus_visible_with_action_dice`
- [x] Special Ability: +2*(phase - die value) applied to roll, labeled in post-roll breakdown -> `test_school_abilities.py::test_shinjo_phase_bonus_applied_to_attack_roll`
- [x] Special Ability: picking a higher phase raises the attack probability chart -> `test_school_abilities.py::test_shinjo_phase_bonus_shifts_probability_chart`
- [x] Special Ability: opening attack through a specific action die's menu uses that die's value -> `test_school_abilities.py::test_shinjo_phase_bonus_uses_clicked_die`
- [x] Per-action-die menu surfaces school-knack options on fresh page load (no prior interaction required) -> `test_school_abilities.py::test_knack_menu_items_appear_on_fresh_page_load`
- [x] Special Ability: attack-modal phase dropdown omits sub-die-value options and defaults to die value -> `test_school_abilities.py::test_shinjo_phase_bonus_dropdown_starts_at_die_value`
- [x] Special Ability: parry result modal phase dropdown omits sub-die-value options -> `test_school_abilities.py::test_shinjo_parry_phase_dropdown_starts_at_die_value`
- [x] Special Ability: parry result modal exposes the same phase-bonus picker; picking a phase lifts baseTotal and stamps formula metadata -> `test_school_abilities.py::test_shinjo_phase_bonus_on_parry_result_modal`
- [x] Special Ability: parry phase picker is hidden for non-Shinjo characters -> `test_school_abilities.py::test_shinjo_phase_bonus_parry_picker_hidden_for_non_shinjo`
- [x] 3rd Dan: parry roll decrements every unspent action die by X (attack skill) -> `test_school_abilities.py::test_shinjo_3rd_dan_parry_decrements_unspent_dice`
- [x] 3rd Dan: below 3rd Dan, parry does NOT decrement action dice -> `test_school_abilities.py::test_shinjo_below_3rd_dan_no_parry_decrement`

### Shosuro

- [x] Actor stipend display on sheet -> `test_school_abilities.py::test_shosuro_stipend_display`
- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_shosuro_1st_dan_behavioral`
- [x] 2nd Dan behavioral sincerity bonus -> `test_school_abilities.py::test_shosuro_2nd_dan_behavioral`
- [x] 3rd Dan spend raise on sincerity -> `test_school_abilities.py::test_shosuro_3rd_dan_sincerity_raises`
- [x] Acting skill bonus in roll formulas -> `test_school_abilities.py::test_shosuro_acting_dice_behavioral`
- [x] 5th Dan lowest 3 dice on skill rolls -> `test_school_abilities.py::test_shosuro_5th_dan_lowest_3_dice`
- [x] 5th Dan lowest 3 dice on attack rolls (pre-roll note + result breakdown) -> `test_school_abilities.py::test_shosuro_5th_dan_attack_lowest_3_dice`
- [x] 5th Dan lowest 3 dice on wound check rolls (pre-roll note + result breakdown) -> `test_school_abilities.py::test_shosuro_5th_dan_wound_check_lowest_3_dice`
- [x] Special Ability folds +acting rolled dice (and 10k10 cap) into sheet Attack / Parry / Wound Check XkY summaries -> `test_school_abilities.py::test_shosuro_special_ability_in_sheet_rolls`

### Shugenja (skipped - school disabled)

- [ ] 1st Dan element selection (school disabled) -> `test_school_abilities.py::test_shugenja_1st_dan_element_selection` (skipped)
- [ ] 2nd Dan element selection (school disabled) -> `test_school_abilities.py::test_shugenja_2nd_dan_element_selection` (skipped)
- [ ] 3rd Dan applicable skills (school disabled) -> `test_school_abilities.py::test_shugenja_3rd_dan_applicable_skills` (skipped)
- [ ] Ring bonus display (school disabled) -> `test_school_abilities.py::test_shugenja_ring_bonus_display` (skipped)

### Suzume Overseer

The Suzume family of the Sparrow clan is drawn from Crane Doji Artisans and merchants - their school techniques are literally those other schools' techniques applied without claim. The 4th Dan is intentionally omitted (contested-roll bonuses for higher skill aren't in our system).

- [x] Special: post-roll VP spending banner visible (shared with Merchant) -> `test_school_abilities.py::test_suzume_post_roll_vp_buttons_visible`
- [x] Special: pre-roll menu has no VP options -> `test_school_abilities.py::test_suzume_pre_roll_menu_has_no_vp_options`
- [x] 1st Dan: extra die on precepts -> `test_school_abilities.py::test_suzume_1st_dan_extra_die_on_precepts`
- [x] 1st Dan: extra die on wound check -> `test_school_abilities.py::test_suzume_1st_dan_extra_die_on_wound_check`
- [x] 2nd Dan: flexible picker visible at Dan 2, persists choice, applies +5 -> `test_school_abilities.py::test_suzume_2nd_dan_picker_visible_and_saves`
- [x] 2nd Dan: reopening / reloading the editor shows the saved pick in the flexible dropdown (options render after Alpine init) -> `test_school_abilities.py::test_flex_2nd_dan_picker_reflects_saved_pick_on_reload`; Mantis-specific picker -> `::test_mantis_2nd_dan_picker_reflects_saved_pick_on_reload`
- [x] View Sheet Techniques list shows "Chosen: ..." / "N of M not chosen yet" next to each flexible technique (Kitsune 1st/2nd Dan), nothing for unattained Dans or fixed-technique schools -> `test_school_abilities.py::test_sheet_techniques_list_shows_chosen_and_unchosen_picks`
- [x] 2nd Dan: unset flexible pick publishes fine but is listed under View Sheet Validation Issues until chosen (same check covers Ide/Ishi/Kitsune/Shugenja, Mantis 2nd Dan, Kitsune 1st/3rd Dan, Ishi 1st Dan) -> `test_school_abilities.py::test_flexible_2nd_dan_unset_is_soft_validation_issue`
- [x] 3rd Dan: spend raise on sincerity (precepts-driven adventure pool) -> `test_school_abilities.py::test_suzume_3rd_dan_precepts_raises`
- [x] 5th Dan: always-TN skill input (shared with Doji 5th Dan) -> `test_school_abilities.py::test_suzume_5th_dan_always_tn_skill_input`
- [x] 5th Dan: sometimes-TN skill checkbox -> `test_school_abilities.py::test_suzume_5th_dan_sometimes_tn_skill_checkbox`
- [x] 5th Dan: never-TN skill no input -> `test_school_abilities.py::test_suzume_5th_dan_never_tn_skill_no_input`
- [x] 5th Dan: attack auto-bonus from TN -> `test_school_abilities.py::test_suzume_5th_dan_attack_auto_bonus`
- [x] 5th Dan: wound check auto-bonus from light wounds -> `test_school_abilities.py::test_suzume_5th_dan_wound_check_auto_bonus`
- [x] School ring is fixed Water (no dropdown) -> `test_school_rings.py::test_suzume_overseer_fixed_water`

### Togashi

- [x] 4th Dan heal SW button works -> `test_school_abilities.py::test_togashi_heal_sw_button_works`
- [x] 1st Dan grants +1 rolled die on wound check (also athletics/init) -> `test_school_abilities.py::test_togashi_1st_dan_behavioral`
- [x] 2nd Dan behavioral athletics bonus -> `test_school_abilities.py::test_togashi_2nd_dan_behavioral`
- [x] 3rd Dan spend raise on athletics -> `test_school_abilities.py::test_togashi_3rd_dan_athletics_raises`
- [x] 3rd Dan athletics raise decrements daily pool -> `test_school_abilities.py::test_togashi_athletics_raise_decrements_daily_pool`
- [x] 3rd Dan athletics raise undo restores pool -> `test_school_abilities.py::test_togashi_athletics_raise_undo_restores_pool`
- [x] 3rd Dan athletics raise per-roll capped by pool remaining -> `test_school_abilities.py::test_togashi_athletics_raise_capped_by_pool_remaining`
- [x] 3rd Dan athletics raise button hidden when pool empty -> `test_school_abilities.py::test_togashi_athletics_raise_button_hidden_when_pool_empty`
- [ ] 3rd Dan athletics raise spendable on athletics:parry (existing regular modal path) -> `test_school_abilities.py::test_togashi_athletics_raise_on_athletics_parry`
- [ ] 3rd Dan athletics raise spendable on athletics:attack (attack modal HIT block adds +5 to atkRollTotal and decrements pool) -> `test_school_abilities.py::test_togashi_athletics_raise_on_athletics_attack_hit`
- [ ] 3rd Dan athletics raise undo from attack modal restores atkRollTotal and pool -> `test_school_abilities.py::test_togashi_athletics_raise_atk_undo_restores_total_and_pool`
- [ ] 3rd Dan athletics raise button absent on regular (non-athletics) attack even for togashi 3D -> `test_school_abilities.py::test_togashi_athletics_raise_button_absent_on_regular_attack`
- [ ] Athletics picker has 5th row "Athletics (Predeclared parry)" that rolls athletics:parry with +5 flat -> `test_rolls.py::test_athletics_picker_has_predeclared_parry_row`
- [x] 4th Dan reroll button on contested rolls -> `test_school_abilities.py::test_togashi_4th_dan_reroll_behavioral`
- [x] 4th Dan reroll limited to once per roll (button hidden after use, reappears on next roll; post-reroll banner notes original is discarded) -> `test_school_abilities.py::test_togashi_4th_dan_reroll_only_once_per_roll`
- [x] 4th Dan reroll hidden on initiative (never contested) -> `test_school_abilities.py::test_togashi_4th_dan_reroll_hidden_on_initiative`
- [x] 4th Dan reroll hidden on Etiquette (never contested) -> `test_school_abilities.py::test_togashi_4th_dan_reroll_hidden_on_etiquette`
- [x] 4th Dan reroll hidden on Heraldry (never contested) -> `test_school_abilities.py::test_togashi_4th_dan_reroll_hidden_on_heraldry`
- [ ] 4th Dan reroll hidden on Dragon Tattoo (damage rolls are never contested) -> `test_school_abilities.py::test_togashi_4th_dan_reroll_hidden_on_dragon_tattoo`
- [ ] 4th Dan reroll hidden on parry (parry is never contested) -> `test_school_abilities.py::test_togashi_4th_dan_reroll_hidden_on_parry`
- [ ] 4th Dan reroll hidden on athletics:parry -> `test_school_abilities.py::test_togashi_4th_dan_reroll_hidden_on_athletics_parry`
- [x] Togashi initiative: athletics-only bonus die persists to the Actions side panel with blue variant + tooltip -> `test_school_abilities.py::test_togashi_init_athletics_die_appears_in_side_panel`
- [x] Non-athletics parry auto-spend skips the athletics-only die even when it has the lowest value -> `test_school_abilities.py::test_togashi_non_athletics_parry_skips_athletics_die`
- [x] Athletics-only die's per-die menu offers Athletics Parry; selecting it opens the parry modal and rolling spends that die -> `test_school_abilities.py::test_togashi_athletics_parry_can_spend_athletics_die`
- [x] Per-die action menu lists core options (attack/parry); predeclared is now a checkbox in the parry modal -> `test_rolls.py::test_action_die_menu_shows_action_options`
- [x] Per-die Parry opens the parry modal; rolling spends that specific die (not the lowest) -> `test_rolls.py::test_action_die_menu_parry_spends_that_die`
- [x] Per-die Feint opens the feint modal; a successful feint moves the highest unspent die to that die's phase, the result names the move, the spent die is annotated, and "parried" puts the die back -> `test_feint.py::test_a_successful_feint_moves_the_highest_action_die`
- [x] Per-die Attack opens the attack modal and commits the die on Roll -> `test_rolls.py::test_action_die_menu_attack_opens_modal_spends_on_roll`
- [x] Cancelling the attack modal opened from a per-die menu leaves the die unspent -> `test_rolls.py::test_action_die_menu_attack_cancel_does_not_spend`
- [x] Athletics-only die's menu omits regular attack/parry rows -> `test_rolls.py::test_athletics_only_die_menu_restricts_to_athletics`
- [x] Dragon Tattoo does not offer void spending (damage roll, not skill roll) -> `test_school_abilities.py::test_togashi_dragon_tattoo_no_void_spend`
- [x] Conviction spend button appears on skill roll results -> `test_school_abilities.py::test_conviction_button_appears_on_skill_roll`
- [x] Conviction spend button does NOT appear on initiative rolls -> `test_school_abilities.py::test_conviction_not_on_initiative`
- [x] Conviction spend adds +1 and decrements the daily pool -> `test_school_abilities.py::test_conviction_spend_adds_plus_one_and_decrements_pool`
- [x] Conviction points persist through Togashi 4th Dan reroll -> `test_school_abilities.py::test_conviction_survives_togashi_reroll`
- [x] Spend Conviction button shows on a MISSED attack (can turn a narrow miss into a hit) -> `test_school_abilities.py::test_conviction_button_on_missed_attack`
- [x] Akodo 1st Dan: attack modal pre-roll shows +1 rolled die note -> `test_school_abilities.py::test_akodo_1st_dan_attack_modal_pre_roll_extra_die`
- [x] Ikoma 2nd Dan: attack modal pre-roll shows +5 free raise -> `test_school_abilities.py::test_ikoma_2nd_dan_attack_modal_pre_roll_free_raise`
- [x] Brotherhood 2nd Dan: attack modal pre-roll shows +5 free raise -> `test_school_abilities.py::test_brotherhood_2nd_dan_attack_modal_pre_roll_free_raise`
- [x] Bayushi 2nd Dan: double_attack modal pre-roll shows +5 free raise -> `test_school_abilities.py::test_bayushi_2nd_dan_double_attack_modal_pre_roll`
- [x] Hida 2nd Dan: counterattack modal pre-roll shows +5 free raise -> `test_school_abilities.py::test_hida_2nd_dan_counterattack_modal_pre_roll`
- [x] Daidoji 2nd Dan: counterattack modal pre-roll shows +5 free raise -> `test_school_abilities.py::test_daidoji_2nd_dan_counterattack_modal_pre_roll`
- [x] Kitsuki Special: attack modal pre-roll shows +2*Water -> `test_school_abilities.py::test_kitsuki_attack_modal_pre_roll_shows_water_bonus`
- [x] Courtier Special: attack modal pre-roll shows +Air -> `test_school_abilities.py::test_courtier_special_attack_modal_pre_roll_shows_air_bonus`
- [x] Courtier 5th Dan: attack modal pre-roll shows +Air (both special and 5th Dan) -> `test_school_abilities.py::test_courtier_5th_dan_attack_modal_pre_roll_shows_air_bonus`
- [x] Shosuro Special: attack modal pre-roll shows +acting rolled dice -> `test_school_abilities.py::test_shosuro_acting_dice_attack_modal_pre_roll`
- [x] Dragon Tattoo knack rolls (2X)k1 damage (not ring-based) -> `test_school_abilities.py::test_togashi_dragon_tattoo_rolls_2x_k1_damage`
- [x] Hida 3rd Dan keeps rerolling 10s on attack + counterattack while impaired; parry does not, and a reload agrees -> `test_school_abilities.py::test_hida_3rd_dan_keeps_rerolling_tens_while_impaired`
- [x] Hida 3rd Dan extra-dice allowance is still halved (round up) while impaired, with the note shown -> `test_school_abilities.py::test_hida_3rd_dan_allowance_is_still_halved_while_impaired`
- [x] A healthy Hida counterattack gets 2X dice and NO "impaired" note -> `test_school_abilities.py::test_hida_3rd_dan_healthy_shows_no_impaired_note`
- [x] Dragon Tattoo STILL rerolls 10s when impaired (it is a damage roll, which the combat rules exempt) -> `test_school_abilities.py::test_togashi_dragon_tattoo_still_rerolls_10s_when_impaired`
- [x] Initiative box shows both variants ("3k2 plus 1 athletics" and "6k5 athletics") and dropdown opens on click -> `test_school_abilities.py::test_togashi_initiative_dropdown_shows_both_variants`
- [x] Normal initiative variant rolls correct total dice count (base+1 athletics) -> `test_school_abilities.py::test_togashi_initiative_normal_variant_rolls_correct_dice`
- [x] Athletics initiative variant rolls correct total dice count (base+3) -> `test_school_abilities.py::test_togashi_initiative_athletics_variant_rolls_correct_dice`
- [x] 1st Dan +1 die remains in effect past dan 1 (init display) -> `test_school_abilities.py::test_togashi_initiative_dan_advancement_bonus`

### Yogo

- [x] 1st Dan behavioral roll formulas and bonuses -> `test_school_abilities.py::test_yogo_1st_dan_behavioral`
- [x] 2nd Dan behavioral wound check bonus -> `test_school_abilities.py::test_yogo_2nd_dan_behavioral`
- [x] 3rd Dan VP spending reduces light wounds -> `test_school_abilities.py::test_yogo_3rd_dan_vp_heals_lw_behavioral`
- [x] 4th Dan post-roll VP gives enhanced bonus -> `test_school_abilities.py::test_yogo_4th_dan_post_roll_vp_behavioral`
- [x] 4th Dan +5/VP reflected in wound check probability chart -> `test_school_abilities.py::test_yogo_4th_dan_wc_prob_chart_includes_raise`
- [x] 3rd Dan: a pre-roll VP on a wound check lowers the light wounds (TN) before the check, shown pre-roll (TN and the probability chart's void rows), in the result and on the copy-as-image card; 4th Dan adds a free raise per pre-roll VP -> `test_school_abilities.py::test_yogo_pre_roll_void_lowers_light_wounds_before_the_wound_check`
- [x] 3rd Dan probability chart does NOT include +5/VP -> `test_school_abilities.py::test_yogo_3rd_dan_wc_prob_chart_no_raise`
- [x] Serious wound grants temp VP -> `test_school_abilities.py::test_yogo_serious_wound_temp_vp_behavioral`

## JS Error Checks

- [x] No JS errors on sheet page (parametrized across 7 schools, including Mantis Wave-Treader) → `test_sheet_js_errors.py::test_sheet_has_no_javascript_errors`

## Void Point Spending

- [x] Roll menu shows void options when VP available → `test_void_spending.py::test_roll_menu_shows_void_options`
- [x] Roll menu skipped when no VP available → `test_void_spending.py::test_roll_menu_skipped_without_void`
- [x] Spending void deducts from counter → `test_void_spending.py::test_spending_void_deducts_from_counter`
- [x] Temp void deducted before regular → `test_void_spending.py::test_temp_void_deducted_before_regular`
- [x] Otherworldliness submenu appears on hover for basic skill → `test_void_spending.py::test_ow_submenu_appears_for_basic_skill_with_ow_available`
- [x] Otherworldliness spend increases rolled dice and decrements pool → `test_void_spending.py::test_ow_spend_increases_rolled_and_decrements_pool`
- [x] Otherworldliness submenu hidden on advanced skill → `test_void_spending.py::test_ow_submenu_hidden_on_advanced_skill`
- [x] Otherworldliness submenu appears for unskilled basic skill → `test_void_spending.py::test_ow_submenu_appears_for_unskilled_basic_skill`
- [x] Otherworldliness spend on unskilled roll enables 10s reroll → `test_void_spending.py::test_ow_spend_on_unskilled_roll_enables_reroll_tens`
- [x] Otherworldliness spend on unskilled roll while Impaired keeps no-reroll → `test_void_spending.py::test_ow_spend_on_unskilled_roll_while_impaired_keeps_no_reroll`
- [x] Otherworldliness submenu hidden when pool exhausted → `test_void_spending.py::test_ow_submenu_hidden_when_pool_exhausted`

### Commune activation cost (1 VP to roll)

- [x] Commune's roll menu states the 1-VP activation cost and labels the roll row "(1 VP)" → `test_rolls.py::test_commune_menu_states_its_void_cost`
- [x] A knack with no activation cost (iaijutsu) shows no cost note and no VP suffix → `test_rolls.py::test_other_knack_menu_has_no_void_cost_note`
- [x] Rolling commune deducts exactly 1 VP, adds no dice, and reports the activation in the result breakdown → `test_rolls.py::test_commune_roll_spends_one_void_point`
- [x] The activation deduction persists across a reload (real save, not local state) → `test_rolls.py::test_commune_spend_deduction_persists_across_reload`
- [x] Extra-VP options are capped by what's left after activation, while the per-roll cap itself is unchanged (commune offers 1, iaijutsu offers 2 from the same pool) → `test_rolls.py::test_commune_extra_void_capped_by_the_activation_cost`
- [x] With exactly 1 VP the roll is still available but offers no extra spend, and empties the pool → `test_rolls.py::test_commune_with_one_void_point_offers_no_extra_spend`
- [x] Choosing the extra point spends 2 total (1 activation + 1 for +1k1) → `test_rolls.py::test_commune_extra_void_spends_activation_and_dice_points`
- [x] With 0 VP the menu shows "Not enough void points" and no roll rows; nothing rolls → `test_rolls.py::test_commune_blocked_with_an_empty_void_pool`
- [x] Calling executeRoll directly with an empty pool is a no-op → `test_rolls.py::test_commune_blocked_roll_cannot_be_forced`
- [x] Temporary void points pay the activation cost ahead of regular ones → `test_rolls.py::test_commune_spends_temporary_void_points_first`
- [x] Commune offers no Kitsune ring-swap row (it already rolls the School Ring), just the plain roll row with its activation cost → `test_rolls.py::test_commune_offers_no_kitsune_ring_swap_row`
- [x] Copy-as-image / roll-history `extras` carry the activation-cost detail → `test_rolls.py::test_commune_image_payload_includes_activation_detail`
- [x] A non-editor can walk a commune roll through without the activation point leaving the sheet → `test_readonly_rolls.py::test_non_editor_commune_roll_does_not_spend_the_void_point`
- [x] A non-editor is held to the same empty-pool gate an editor is (rules gate, not an edit gate) → `test_readonly_rolls.py::test_non_editor_commune_still_gated_on_the_persisted_void_pool`

### Commune is rolled with the character's School Ring

- [x] The sheet's Commune row is badged with the character's School Ring, not "varies" → `test_rolls.py::test_commune_badge_shows_the_school_ring`
- [x] The badge tracks the chosen ring (a Fire-ringed fox shows Fire) → `test_rolls.py::test_commune_badge_follows_a_different_school_ring`
- [x] The commune roll formula and the result modal name the School Ring → `test_rolls.py::test_commune_roll_menu_and_result_use_the_school_ring`
- [x] Expanding the Commune knack spells the concrete ring out in the rules text → `test_rolls.py::test_commune_rules_text_names_the_school_ring`

## Dice Rolling

- [x] Click a skill row opens the modal with the skill name → `test_rolls.py::test_click_skill_opens_modal_with_skill_name`
- [x] Unskilled advanced skill rolls show the -10 penalty in the breakdown → `test_rolls.py::test_unskilled_advanced_skill_shows_minus_10_in_breakdown`
- [x] Click Attack opens attack modal → `test_rolls.py::test_click_attack_opens_attack_modal`
- [x] Click Feint opens the feint modal: TN prompt, Roll disabled until a TN is entered, the success note names the temp VP, the odds table appears and rises with void -> `test_feint.py::test_feint_modal_needs_a_tn_and_shows_the_odds`
- [x] Read-only viewer: a feint shows its outcome and the parried toggle works on the session, but the sheet's temp VP never moves -> `test_feint.py::test_a_non_editor_feint_shows_the_outcome_but_changes_nothing`
- [x] Bayushi 3rd Dan feint modal shows Damage (Xk1, +1k1 per void) and Avg Damage columns; a missed feint shows no temp VP and no damage button -> `test_feint.py::test_bayushi_feint_odds_show_damage_and_a_miss_hides_it`
- [x] Click Parry opens the dedicated parry modal (not a dropdown); TN prompt shown, chart hidden until a TN is entered, predeclared checkbox present → `test_rolls.py::test_click_parry_opens_parry_modal`
- [x] Entering a TN reveals the parry probability chart with a None (0 void) row → `test_rolls.py::test_parry_modal_chart_appears_after_tn`
- [x] Rolling from the parry modal produces a Parry result in the shared dice-roller modal → `test_rolls.py::test_parry_modal_rolls_with_tn`
- [x] Checking predeclared raises the charted success % (or holds at 100%) and rolls the +5 bonus → `test_rolls.py::test_parry_modal_predeclared_raises_odds_and_rolls_bonus`
- [x] Selecting a void point in the parry modal and rolling deducts the VP → `test_rolls.py::test_parry_modal_void_selection_spends_vp`
- [x] Parry modal void + stepper is disabled with 0 VP → `test_rolls.py::test_parry_modal_void_stepper_disabled_with_no_vp`
- [x] Parry rolled vs an entered TN it beats shows "Parry succeeded" + the TN in the result modal and the copy-as-image footer → `test_rolls.py::test_parry_result_shows_success_vs_tn`
- [x] Parry rolled vs an unreachable TN shows "Parry failed by N" + the TN in the result modal and the copy-as-image footer → `test_rolls.py::test_parry_result_shows_failure_vs_tn`
- [x] Parry rolled without a TN shows no outcome line and no copy-as-image footer → `test_rolls.py::test_parry_result_no_outcome_without_tn`
- [x] Parry modal shows the Athletics-parry toggle for athletics-everywhere schools (Togashi); toggling re-titles the modal → `test_rolls.py::test_parry_modal_shows_athletics_toggle`
- [x] Parry modal has no Athletics toggle for non-athletics-everywhere schools → `test_rolls.py::test_parry_modal_no_athletics_toggle_for_non_athletics_character`
- [x] Click a Ring on a character WITHOUT the athletics knack opens the picker with one row ("Roll <Ring>") and the resulting modal title is just the ring name → `test_rolls.py::test_click_ring_opens_bare_ring_modal_without_athletics`
- [x] Click a Ring on a character WITH the athletics knack opens the picker with two rows (bare + athletics), each addressable via dedicated data attributes; the bare row's modal title omits "Athletics" → `test_rolls.py::test_ring_tile_picker_with_athletics_shows_both_rows`
- [x] Ring tile picker rows each carry their own void-spending submenu so the player can pick VP independently for bare vs athletics → `test_rolls.py::test_ring_tile_picker_void_submenus_per_row`
- [x] Click a Ring always opens the roll menu (even with 0 VP) → `test_rolls.py::test_click_ring_always_shows_menu_even_with_zero_vp`
- [x] Click a Ring with VP shows "Spend N void points" dropdown options → `test_rolls.py::test_click_ring_shows_void_options_when_vp_available`
- [x] Roll menu flipped above the clicked element sits close to it (no large gap) → `test_rolls.py::test_roll_menu_flipped_above_is_close_to_clicked_element`
- [x] Knack roll trigger renders the d10 "kite" SVG icon (shared `#d10-die` sprite), visibly sized, and still triggers the roll on click - not the d6 die-face emoji → `test_rolls.py::test_knack_roll_trigger_shows_d10_kite_icon`
- [x] Roll-result modal carries a "Copy as image" button that pre-renders a PNG dice card while the animation is on screen and writes it to the clipboard on click (verifies the PNG actually lands on the clipboard) → `test_rolls.py::test_roll_result_copy_as_image_button`
- [x] Copy-as-image button is hidden during the dice animation and surfaces only once the pre-rendered PNG is ready → `test_rolls.py::test_roll_result_copy_button_hidden_during_animation`
- [x] On a share-capable touch device the result panel shows "Share image" (not Copy) and clicking it hands the PNG File to navigator.share → `test_rolls.py::test_roll_result_share_button_on_mobile`
- [x] Desktop default (no coarse pointer) keeps Copy and never shows the Share button → `test_rolls.py::test_roll_result_shows_copy_not_share_on_desktop`
- [x] Copy-as-image on the freeform-roll modal (its own Alpine scope with a local copy of the prerender state) → `test_rolls.py::test_freeform_modal_has_copy_as_image_button`
- [x] Copy-as-image on the dice-roller initiative result (action-dice panel) → `test_rolls.py::test_initiative_result_has_copy_as_image_button`
- [x] Initiative card carries dropped dice alongside the action dice AND passes ``show_total: false`` so the renderer skips the misleading "TOTAL <n>" trophy → `test_rolls.py::test_initiative_image_payload_includes_dropped_dice_and_no_total`
- [x] Copy-as-image payload's ``extras`` carries the "spent void point(s)" note when void was spent on the roll, so the rendered card's DETAILS section explains the inflated kept dice → `test_rolls.py::test_skill_roll_image_payload_includes_void_spent_detail`
- [x] Copy-as-image prerender overlaps the roll: the /roll-image POST fires while phase is still 'rolling' (kicked off from onDiceReady during the animation, not after the result settles) → `test_rolls.py::test_roll_image_prerender_overlaps_animation`
- [x] Copy-as-image on the wound-check result panel → `test_wound_check.py::test_wound_check_result_has_copy_as_image_button`
- [x] Copy-as-image on the attack-roll result panel → `test_attack_modal.py::test_attack_result_has_copy_as_image_button`
- [x] Copy-as-image on the attack damage-result panel (fresh card built from damage dice + damage total, not the attack snapshot; a rerolled 10 is its own die on the card and in the Damage dice line) → `test_attack_modal.py::test_attack_damage_result_has_copy_as_image_button`
- [x] Copy-as-image on the iaijutsu duel contested-result panel → `test_iaijutsu_duel.py::test_duel_contested_result_has_copy_as_image_button`
- [x] Copy-as-image on the iaijutsu duel strike-result panel → `test_iaijutsu_duel.py::test_duel_strike_result_has_copy_as_image_button`
- [x] Copy-as-image on the iaijutsu duel damage-result panel carries the damage dice and pool (it used to post an empty KEPT row) → `test_iaijutsu_duel.py::test_duel_damage_copy_image_carries_the_damage_dice`
- [x] Spending a 3rd Dan free raise on a settled skill roll re-prerenders the Copy-as-image card with the bumped total → `test_rolls.py::test_spend_3rd_dan_raise_reprerenders_copy_image`
- [x] Copy-as-image card lists Hiruma 3rd Dan's post-parry bonus as a BONUSES row (and the attack panel shows it once), and the card adds up to its total → `test_roll_card_bonuses.py::test_card_lists_hiruma_3rd_dan_on_attack`
- [x] Copy-as-image card lists Bayushi 4th Dan's banked raise applied after the roll (post-roll spends come from the server's session rows) → `test_roll_card_bonuses.py::test_card_lists_bayushi_4th_dan_raise_applied_after_the_roll`
- [x] Kakita 5th Dan contest card lists the 2nd Dan free raise (also on the panel), the damage result has its own Copy-as-image button, its card names 4th Dan's +5, and the damage gets its own history row; both cards draw a rerolled 10 as its own die → `test_roll_card_bonuses.py::test_kakita_5th_dan_cards_list_2nd_and_4th_dan_and_damage_has_copy`
- [x] Iaijutsu duel contested card lists Kakita 2nd Dan's free raise (duel cards used to send no bonuses) → `test_roll_card_bonuses.py::test_duel_contested_card_lists_kakita_2nd_dan`
- [x] Attack card lists ticked Specializations as a bonus and drops their "if related to Specialization" alternative rows → `test_advantage_details.py::test_attack_specialization_checkboxes_on_attack_modal`
- [x] Undoing a free raise re-prerenders the card back to the original total → `test_rolls.py::test_undo_raise_reprerenders_back_to_original_total`
- [x] Toggling the post-roll arbitrary attack bonus on the attack result panel re-prerenders the attack card → `test_rolls.py::test_post_roll_attack_bonus_reprerenders_attack_card`
- [x] Spend-then-undo (net-zero state change) hits the payload-signature dedupe and does NOT spawn a redundant prerender → `test_rolls.py::test_identical_payload_does_not_trigger_redundant_prerender`
- [x] Athletics knack die icon opens a ring picker (Air/Fire/Water/Earth) → `test_rolls.py::test_athletics_knack_icon_opens_ring_picker`
- [x] Selecting a ring from the athletics picker rolls that ring's Athletics formula → `test_rolls.py::test_athletics_knack_picker_rolls_selected_ring`
- [x] Hovering a ring in the athletics picker reveals a void-spend submenu → `test_rolls.py::test_athletics_knack_picker_void_submenu`
- [x] Athletics picker shows Athletics (Attack) and Athletics (Parry) buttons (athletics knack only) → `test_rolls.py::test_athletics_picker_shows_attack_and_parry_options`
- [x] Clicking Athletics (Attack) in the picker opens the attack modal with a doubled-TN (5+10*P) dropdown → `test_rolls.py::test_athletics_picker_attack_opens_attack_modal`
- [x] Clicking Athletics (Parry) in the picker rolls the athletics:parry formula → `test_rolls.py::test_athletics_picker_parry_rolls_athletics_parry`
- [x] Clicking Attack with athletics available opens a choice menu (Roll Attack / Athletics Attack) → `test_rolls.py::test_attack_button_shows_athletics_choice_when_athletics_available`
- [x] Clicking Attack opens a choice menu (Melee Attack / Archery Attack, no athletics attack without it); Melee opens the attack modal → `test_rolls.py::test_attack_button_offers_melee_and_archery`
- [x] Selecting Athletics Attack from the choice menu opens the modal with the doubled-TN dropdown → `test_rolls.py::test_attack_choice_athletics_opens_modal_with_doubled_tn`
- [x] Parry modal shows an Athletics-parry toggle when athletics-everywhere is available; toggling re-titles the modal → `test_rolls.py::test_parry_modal_shows_athletics_toggle`
- [x] Parry modal has no Athletics toggle for characters without athletics-everywhere → `test_rolls.py::test_parry_modal_no_athletics_toggle_for_non_athletics_character`
- [x] Modal shows Total and dice after the animation phase → `test_rolls.py::test_modal_shows_total_and_dice_after_animation`
- [x] Modal close button hides the modal → `test_rolls.py::test_modal_close_button`
- [x] Impaired character's roll modal shows "10s not rerolled" note → `test_rolls.py::test_impaired_character_modal_shows_no_reroll_note`
- [x] Unskilled roll modal names the zero-ranked skill in the no-reroll note → `test_rolls.py::test_unskilled_character_modal_names_skill_in_no_reroll_note`
- [x] Impaired indicator visible on the sheet when wounds ≥ Earth → `test_rolls.py::test_impaired_indicator_visible_on_sheet`
- [x] Impaired indicator absent when healthy → `test_rolls.py::test_impaired_indicator_absent_when_healthy`
- [x] Exported "Copy as image" card explains a stranded 10 (Impaired) in its DETAILS block → `test_rolls.py::test_exported_card_explains_an_impaired_ten`
- [x] Exported card stays quiet when no 10 was stranded → `test_rolls.py::test_exported_card_stays_quiet_when_no_ten_was_stranded`
- [x] Exported card explains an unskilled roll's stranded 10, naming the skill → `test_rolls.py::test_exported_card_explains_an_unskilled_ten`
- [x] Impaired suppresses the 10s reroll on everything but wound checks and damage - ring rolls included, per the GM's 2026-08-29 ruling → `test_rolls.py::test_impaired_suppresses_rerolls_except_wound_checks`
- [x] Becoming impaired mid-fight (serious wounds cross Earth with no reload) re-scopes the rerolls the same way → `test_rolls.py::test_becoming_impaired_mid_fight_updates_the_formulas`
- [x] Healing back out of impaired restores the rerolls, also without a reload → `test_rolls.py::test_healing_out_of_impaired_restores_the_rerolls`
- [x] Disabling animation in profile shows result panel immediately → `test_rolls.py::test_disable_animation_preference`
- [x] Die top angle is approximately 70 degrees → `test_rolls.py::test_die_top_angle_is_about_70_degrees`
- [x] Initiative roll shows action dice → `test_rolls.py::test_initiative_roll_shows_action_dice`
- [x] Initiative shows action dice (not Total) → `test_rolls.py::test_initiative_no_total_shown`

### Action-Dice Tracking (Actions section)

- [ ] Initiative roll populates the Actions section → `test_rolls.py::test_initiative_populates_action_dice_section`
- [ ] Clicking unspent die + 'Action was spent' marks spent → `test_rolls.py::test_action_die_dropdown_marks_spent`
- [ ] Clicking spent die + 'Mark as unspent' flips back → `test_rolls.py::test_spent_action_die_dropdown_marks_unspent`
- [x] An action die's menu 'Set value' sets it (to match physical dice); the dice stay in order → `test_rolls.py::test_action_die_set_value_matches_a_physical_roll`
- [ ] Clear button empties action dice and hides the section → `test_rolls.py::test_clear_action_dice_hides_section`
- [ ] Parry roll auto-spends the lowest unspent action die → `test_rolls.py::test_parry_auto_spends_lowest_action_die`
- [ ] Attack roll auto-spends the lowest unspent action die → `test_rolls.py::test_attack_auto_spends_lowest_action_die`
- [ ] Attack with no unspent dice still rolls without error → `test_rolls.py::test_attack_with_all_dice_spent_still_rolls`
- [ ] Rerolling initiative replaces previous action dice → `test_rolls.py::test_initiative_reroll_replaces_previous_action_dice`
- [ ] Parry annotates the spent die with the parry total → `test_rolls.py::test_parry_annotates_spent_die_with_result`
- [ ] Attack annotates the spent die with roll total + hit/miss → `test_rolls.py::test_attack_annotates_spent_die_with_result`
- [ ] Spent die tooltip updates when conviction is spent on damage → `test_rolls.py::test_attack_tooltip_updates_when_conviction_spent_on_damage`
- [ ] Die's title attribute exposes the spent_by text → `test_rolls.py::test_action_die_tooltip_uses_spent_by_text`
- [ ] Manual 'Action was spent' click leaves spent_by empty → `test_rolls.py::test_manual_spend_does_not_set_spent_by`
- [x] 3rd Dan spend raise button visible for applicable skill → `test_rolls.py::test_spend_raise_button_visible_for_applicable_skill`
- [x] 3rd Dan spend raise adds +5 to total → `test_rolls.py::test_spend_raise_adds_5_to_total`
- [x] 3rd Dan undo raise reverses spend → `test_rolls.py::test_undo_raise_reverses_spend`
- [x] 3rd Dan spend disabled at per-roll max → `test_rolls.py::test_spend_disabled_at_per_roll_max`
- [x] 3rd Dan undo disabled when none spent → `test_rolls.py::test_undo_disabled_when_none_spent`
- [x] No spend button for non-applicable skill → `test_rolls.py::test_no_spend_button_for_non_applicable_skill`
- [x] Athletics roll modal title includes the ring name → `test_rolls.py::test_athletics_label_in_modal`

### Freeform Roll (generic fallback dice roller)

- [ ] Freeform Roll button visible in Rings section header → `test_rolls.py::test_freeform_button_visible_on_sheet`
- [ ] Clicking Freeform Roll opens the modal with rolled/kept dropdowns and reroll checkbox → `test_rolls.py::test_freeform_button_opens_modal`
- [ ] Dice rolled and kept both default to 1 (1k1) → `test_rolls.py::test_freeform_defaults_to_1k1`
- [ ] Kept dropdown options never exceed the rolled value → `test_rolls.py::test_freeform_kept_cannot_exceed_rolled`
- [ ] Lowering rolled below kept clamps kept down → `test_rolls.py::test_freeform_lowering_rolled_clamps_kept`
- [ ] Reroll 10s checkbox checked by default for healthy character → `test_rolls.py::test_freeform_reroll_default_true_when_healthy`
- [ ] Reroll 10s checkbox unchecked by default for impaired character → `test_rolls.py::test_freeform_reroll_default_false_when_impaired`
- [ ] Reroll 10s checkbox can be toggled by the player either direction → `test_rolls.py::test_freeform_reroll_checkbox_togglable`
- [ ] Clicking Roll produces a result with a Total → `test_rolls.py::test_freeform_roll_shows_result_with_total`
- [x] The freeform card and result panel draw a rerolled 10 as its own die (10, then 7; the panel's shared `_dice_line.html` tooltips the sum), like every other roll → `test_rolls.py::test_freeform_card_draws_a_rerolled_ten_as_its_own_die`
- [ ] Roll Again button returns to the pre-roll phase → `test_rolls.py::test_freeform_roll_again_returns_to_pre_phase`
- [ ] × close button hides the freeform modal → `test_rolls.py::test_freeform_modal_close_button`
- [ ] Freeform 1k1 with reroll off keeps total in [1,10] with no bonuses applied → `test_rolls.py::test_freeform_roll_applies_no_bonuses`

## Sections (rich-text panels)

- [x] Add a single section, type body, persist after reload → `test_sections.py::test_add_single_section_persists`
- [x] Section labels can be any user-chosen string (Backstory, Allies, etc.) → `test_sections.py::test_section_label_can_be_anything`
- [x] Sections render on the character sheet with their label and HTML body → `test_sections.py::test_section_renders_on_sheet`
- [x] Delete a section (with confirm) → `test_sections.py::test_delete_section`
- [x] Reorder sections via up/down arrow buttons → `test_sections.py::test_reorder_sections_with_arrows`
- [x] Move-up disabled at top, move-down disabled at bottom → `test_sections.py::test_move_up_disabled_at_top_and_move_down_disabled_at_bottom`
- [x] Empty hint shown when no sections; hidden after first add → `test_sections.py::test_empty_sections_list_shows_hint`
- [x] Dangerous HTML (script tags, javascript: links) sanitized server-side → `test_sections.py::test_dangerous_html_is_sanitized`
- [x] Bold formatting via Quill toolbar persists round-trip and renders on sheet → `test_sections.py::test_section_with_formatting_persists`
- [x] Restricted checkbox exists on each section → `test_sections.py::test_restricted_checkbox_exists`
- [x] Restricted label lists editor names → `test_sections.py::test_restricted_label_lists_editors`
- [x] Restricted flag persists after reload → `test_sections.py::test_restricted_persists_on_reload`
- [x] Restricted sections visible to editors with label → `test_sections.py::test_restricted_section_visible_to_editor`
- [x] Restricted sections render with gray background → `test_sections.py::test_restricted_section_has_gray_background`
- [x] Unrestricted sections have no restricted label → `test_sections.py::test_unrestricted_section_has_no_label`

## Gaming Groups

- [x] Set group via editor dropdown persists → `test_groups.py::test_set_group_via_editor_persists`
- [x] Setting group does not create a "modified" badge → `test_groups.py::test_set_group_does_not_create_modified_badge`
- [x] Homepage clusters characters by group with section headings → `test_groups.py::test_homepage_clusters_characters_by_group`
- [x] Party member's Thoughtless adds inline +10 note on other character's Tact → `test_groups.py::test_party_thoughtless_inline_on_other_tact`
- [x] Party member Priest at 2nd Dan grants free raise to ally bragging (shown in tooltip and baked into formula) → `test_groups.py::test_party_priest_2nd_dan_grants_bragging_free_raise`
- [x] Party member Priest at 5th Dan exposes a "Spend [Priest]'s Conviction (+1)" button on ally roll results → `test_groups.py::test_party_priest_5th_dan_ally_conviction_button`
- [x] Self Thoughtless inline on own Tact (and not on Sincerity) → `test_groups.py::test_self_thoughtless_inline_on_own_tact`
- [x] Standalone Party Effects section is removed entirely → `test_groups.py::test_no_party_effects_section_present`

## Admin — Manage Gaming Groups

- [x] Admin page renders for admin (lists seeded groups) → `test_groups.py::test_admin_groups_page_renders_for_admin`
- [x] Admin page forbidden for non-admin → `test_groups.py::test_admin_groups_forbidden_for_non_admin`
- [x] Admin can create a new group → `test_groups.py::test_admin_create_new_group`
- [x] Admin can rename a group → `test_groups.py::test_admin_rename_group`
- [x] Admin can delete a group; member characters become unassigned → `test_groups.py::test_admin_delete_group_unassigns_characters`

## GM - Group XP Awards (group_xp.html)

- [x] Group Summary's GM "XP" link opens the page; a mass award (after a confirm dialog) raises every character's Earned XP and total inline with no reload, and the sheet then shows the new earned XP with no Draft changes → `test_group_xp.py::test_mass_award_updates_every_character_inline`
- [x] Dismissing the mass-award confirm dialog awards nothing → `test_group_xp.py::test_mass_award_cancelled_at_the_confirm_awards_nothing`
- [x] Inline individual award updates only that character → `test_group_xp.py::test_individual_award_updates_only_that_character`
- [x] Client-side validation refuses a blank reason and a fractional amount without posting → `test_group_xp.py::test_award_validation_refuses_without_posting`
- [x] A character whose player has an unapplied Earned XP change shows the mismatch on its card and in a warning above "Award to all" → `test_group_xp.py::test_unapplied_earned_xp_change_is_flagged`
- [x] The XP link is hidden from non-admins and the page rejects them (403) → `test_group_xp.py::test_xp_page_is_admin_only`
- [x] No horizontal overflow at 375px, and "Award to all" stays visible → `test_group_xp.py::test_xp_page_has_no_horizontal_overflow_on_a_phone`

## Night's Rest records + GM Rest page (roll_history.html, group_rest.html)

- [x] Every Night's Rest is a Roll History line (count in the header, "no serious wounds healed" result, before/after tooltip, no Hide / note, clicking opens nothing); the sheet's "nothing to restore" dialog offers "Rest anyway" → `test_rest.py::test_each_rest_is_a_roll_history_line`
- [x] Group Summary's GM "Rest" link opens the page; cards list rests from the last 8 days and what a rest would restore; "Apply Night's Rest" rests one character inline, "Rest everyone" (after a confirm) rests all, and both land in the Roll History → `test_rest.py::test_gm_rest_page_rests_one_then_everyone`
- [x] No horizontal overflow at 375px on the Rest page ("Rest everyone" visible) or the Group Summary with the extra nav link → `test_rest.py::test_rest_page_and_group_nav_fit_a_phone`
- [x] The sheet's Night's Rest dialog takes an optional in-game night (month / day dropdowns labelled from the festival calendar, day disabled until a month is picked); the next dialog names it as the previous rest, "Next night" picks the day after, and the Roll History shows each rest's night → `test_rest.py::test_sheet_rest_takes_an_in_game_night_and_next_night_follows_it`
- [x] A month without a day is refused in the dialog with a message, and the dialog stays open → `test_rest.py::test_sheet_rest_refuses_a_month_without_a_day`
- [x] The GM Rest page's picker dates "Rest everyone" (named in the confirm) and each card's rest; cards show the night; "Next night" counts from the group's latest dated rest and wraps the year → `test_rest.py::test_gm_rest_page_dates_the_rest_and_offers_the_next_night`
- [x] The picker with the longest day label fits a 375px screen → `test_rest.py::test_rest_date_picker_fits_a_phone`

## GM — Group Money Awards (group_money.html)

- [x] Nav title reads "<Group> Money" with the group name linking back to the Group Summary (group sub-page convention) → `test_group_money.py::test_money_page_nav_title_links_back_to_group`
- [x] Mass award adds the same income entry to every character and refreshes each on-hand inline (no reload) → `test_group_money.py::test_mass_award_updates_all_characters_inline`
- [x] Inline individual award updates only the targeted character's ledger + on-hand (no reload) → `test_group_money.py::test_individual_award_updates_only_that_character_inline`
- [x] Type = Expense on a card charges only that character (button reads "Charge", on-hand drops, no reload) → `test_group_money.py::test_individual_expense_charges_only_that_character_inline`
- [x] Type = Expense on the Everyone form charges every character (button reads "Charge all", on-hand drops, no reload) → `test_group_money.py::test_mass_expense_charges_every_character_inline`
- [x] GM money link hidden from non-admins and the money page rejects them (403) → `test_group_money.py::test_money_page_is_admin_only`
- [x] An existing award can be edited inline (label + amount + on-hand update, no reload) → `test_group_money.py::test_edit_existing_award_inline`
- [x] An existing award can be deleted inline via a confirm step (entry removed, on-hand drops, no reload) → `test_group_money.py::test_delete_existing_award_inline`
- [x] The locked Spring equinox disbursal row offers no edit/delete controls → `test_group_money.py::test_locked_disbursal_has_no_edit_or_delete`
- [x] An award at zeni precision (2.25, then edited to 0.07) round-trips into the ledger row and the on-hand total unrounded → `test_group_money.py::test_award_at_zeni_precision_survives_the_round_trip`

## Homepage (index.html)

- [x] Character list displays characters → `test_create_character.py::test_create_and_edit_character`
- [x] Draft badge shown for never-applied characters → `test_banners.py::test_homepage_draft_badge`
- [x] "Draft changes" badge shown for modified characters → `test_banners.py::test_homepage_draft_changes_badge`
- [x] No badge shown for cleanly applied characters → `test_banners.py::test_homepage_no_badge_after_apply`
- [x] Character card links to correct character sheet → `test_banners.py::test_character_card_links_to_sheet`
- [x] Empty state / homepage content for anonymous → `test_navigation.py::test_empty_state_create_link`

## Profile (profile.html)

- [x] Profile page loads when logged in → `test_profile_e2e.py::test_profile_loads`
- [x] Profile redirects to login when not logged in → `test_profile_e2e.py::test_profile_redirects_when_not_logged_in`
- [x] Display name can be changed and persists → `test_profile_e2e.py::test_profile_display_name_change`
- [x] Other users listed with grant checkboxes → `test_profile_e2e.py::test_profile_shows_other_users`
- [x] GM badge and access note shown → `test_profile_e2e.py::test_profile_gm_badge`
- [x] Sound toggle saves preference → `test_profile_e2e.py::test_sound_toggle_saves`

### Appearance / Dark mode

- [x] Dark mode toggle saves, applies `dark` class on <html> site-wide, persists on reload, and reverts when disabled → `test_profile_e2e.py::test_dark_mode_toggle_applies_site_wide`
- [x] Dark mode: bare form controls (text input, <select>) render on a dark surface, not the UA white field → `test_profile_e2e.py::test_dark_mode_form_fields_are_readable`

## Character Editor — Basics (edit.html)

- [x] Character name can be edited and auto-saves → `test_edit_character.py::test_edit_auto_saves`
- [x] Owner dropdown visible only for GM users → `test_permissions.py::test_owner_dropdown_visible_for_admin`
- [x] Owner dropdown hidden for non-GM users → `test_permissions.py::test_owner_dropdown_hidden_for_nonadmin`
- [x] No JS console errors on editor page → `test_editor_controls.py::test_editor_has_no_javascript_console_errors`
- [x] Earned XP field updates budget → `test_editor_controls.py::test_earned_xp_updates_budget`
- [x] Notes textarea saves → `test_editor_controls.py::test_notes_saves`
- [x] Save status shows "Saved" → `test_editor_controls.py::test_save_status_indicator`
- [x] Locked Choose School Ring picker displays the persisted ring (not the first option) after Apply Changes and after reload → `test_editor_controls.py::test_school_ring_picker_shows_persisted_ring_after_reload`

## Character Editor — Name Generator (edit.html)

- [x] Dice icon visible next to Name field → `test_name_generator.py::test_generator_icon_visible`
- [x] Modal opens showing a random name + explanation (male by default) → `test_name_generator.py::test_modal_opens_with_a_name_and_explanation`
- [x] Cancel button closes the modal → `test_name_generator.py::test_modal_closes_on_cancel`
- [x] Escape key closes the modal → `test_name_generator.py::test_modal_closes_on_escape`
- [x] Reroll icon produces a different name → `test_name_generator.py::test_reroll_changes_the_name`
- [x] Switching gender refetches from the correct endpoint → `test_name_generator.py::test_switching_to_female_refetches_from_female_endpoint`
- [x] "Use this name" with "New Character" placeholder replaces entire field → `test_name_generator.py::test_apply_replaces_default_placeholder_entirely`
- [x] "Use this name" with empty field replaces entire field → `test_name_generator.py::test_apply_replaces_empty_field_entirely`
- [x] "Use this name" with single-word name replaces entire field → `test_name_generator.py::test_apply_replaces_single_word_entirely`
- [x] "Use this name" with "Family Personal" replaces only personal name → `test_name_generator.py::test_apply_replaces_only_personal_name_for_two_word_name`
- [x] "Use this name" with "Family no House Personal" replaces only personal name → `test_name_generator.py::test_apply_replaces_only_personal_name_for_no_house_form`
- [x] "Use this name" auto-opens the explanation modal pre-populated with the generated text → `test_name_generator.py::test_apply_auto_opens_explanation_modal`

## Character Editor — Name Explanation (edit.html)

- [x] Note icon visible next to Name field → `test_name_explanation.py::test_explanation_icon_visible`
- [x] Modal shows the intro prompt text + empty textarea for a new character → `test_name_explanation.py::test_modal_opens_with_intro_text_and_empty_textarea`
- [x] Cancel button closes the modal → `test_name_explanation.py::test_modal_closes_on_cancel`
- [x] Escape key closes the modal → `test_name_explanation.py::test_modal_closes_on_escape`
- [x] Cancel discards unsaved textarea edits → `test_name_explanation.py::test_cancel_reverts_unsaved_edits`
- [x] Save persists the explanation (survives page reload) → `test_name_explanation.py::test_save_persists_and_reloads`
- [x] Icon switches to accent color once an explanation is saved → `test_name_explanation.py::test_icon_highlights_when_explanation_exists`

## Character Sheet — Name Explanation Modal (sheet.html)

- [x] Icon marker rendered + carries the explanation text in the modal subtree → `test_name_explanation.py::test_sheet_shows_tooltip_icon_when_explanation_exists`
- [x] No icon marker when the explanation is empty → `test_name_explanation.py::test_sheet_has_no_tooltip_icon_without_explanation`
- [x] Clicking the icon opens a modal showing the explanation → `test_name_explanation.py::test_sheet_explanation_modal_opens_and_shows_text`
- [x] Modal close (×) button dismisses the modal → `test_name_explanation.py::test_sheet_explanation_modal_closes_on_close_button`
- [x] Clicking the modal's dimmed backdrop dismisses the modal → `test_name_explanation.py::test_sheet_explanation_modal_closes_on_backdrop_click`
- [x] Pressing Escape dismisses the modal → `test_name_explanation.py::test_sheet_explanation_modal_closes_on_escape`

## Character Editor — School Selection

- [x] School dropdown loads school details via HTMX → `test_school_selection.py::test_school_selection_loads_details`
- [x] Switching schools updates details panel → `test_school_selection.py::test_switching_schools_updates_details`
- [x] School knack controls appear for selected school → `test_school_selection.py::test_school_knack_controls_appear`
- [x] School techniques displayed by Dan level → `test_school_selection.py::test_school_techniques_shown`
- [x] Fixed ring school auto-sets school ring → `test_school_rings.py::test_fixed_ring_school_sets_ring`
- [x] Multi-ring school shows ring dropdown → `test_school_rings.py::test_multi_ring_school_shows_dropdown`
- [x] "Air or Water" school shows ring dropdown → `test_school_rings.py::test_air_or_water_ring_dropdown`
- [x] Selecting ring from dropdown updates choice → `test_school_rings.py::test_selecting_ring_from_dropdown`
- [x] School ring min 3 enforced → `test_editor_controls.py::test_school_ring_min_3`
- [x] School ring below 4th Dan max 5 → `test_editor_controls.py::test_school_ring_below_4th_dan_max_5`
- [x] Non-school ring max 5 → `test_editor_controls.py::test_nonschool_ring_max_5`
- [x] Changing school resets knacks → `test_school_rings.py::test_changing_school_resets_knacks`
- [x] Multi-ring to fixed-ring hides dropdown → `test_school_rings.py::test_changing_multi_to_fixed_hides_dropdown`
- [x] Mantis Wave-Treader defaults school ring to Void and bumps Void to 3 → `test_editor_controls.py::test_mantis_defaults_ring_to_void`
- [x] Priest (variable-ring school) still defaults ring to Water → `test_editor_controls.py::test_priest_still_defaults_ring_to_water`
- [x] Mantis Wave-Treader is selectable and saves as a first version → `test_editor_controls.py::test_mantis_school_is_selectable_and_saves`

## Character Editor — Rings

- [x] Ring +/- buttons change value and update XP → `test_live_xp.py::test_xp_updates_on_ring_change`
- [x] Non-school ring min 2 (- disabled) → `test_editor_controls.py::test_nonschool_ring_min_2`
- [x] Non-school ring max 5 (+ disabled) → `test_editor_controls.py::test_nonschool_ring_max_5`
- [x] School ring min 3 (- disabled) → `test_editor_controls.py::test_school_ring_min_3`
- [x] School ring max 5 below 4th Dan (+ disabled) → `test_editor_controls.py::test_school_ring_below_4th_dan_max_5`
- [x] XP overspend turns remaining red → `test_live_xp.py::test_remaining_goes_negative_on_overspend`

## Character Editor — GM XP profile

- [x] Admin sees combat/rings/knacks profile with low/medium/high once XP is spent → `test_live_xp.py::test_gm_profile_visible_for_admin`
- [x] Non-admin editor never sees the GM profile (server-gated) → `test_live_xp.py::test_gm_profile_hidden_for_nonadmin`

## Character Editor — Knacks

- [x] Knack +/- buttons update XP → `test_live_xp.py::test_xp_updates_on_knack_change`
- [x] Knack - disabled at rank 1 → `test_editor_controls.py::test_knack_min_1`
- [x] Knack + disabled at rank 5 → `test_editor_controls.py::test_knack_max_5`
- [x] 4th Dan auto-raises school ring to 4 → `test_editor_controls.py::test_fourth_dan_auto_raises_school_ring`
- [x] 4th Dan school ring max is 6 (never higher) → `test_editor_controls.py::test_fourth_dan_school_ring_max_6`
- [x] Drop below 4th Dan caps school ring at 5 → `test_editor_controls.py::test_drop_below_4th_dan_caps_ring_at_5`
- [x] Drop below 4th Dan ring at 4 stays at 4 → `test_editor_controls.py::test_drop_below_4th_dan_ring_at_4_goes_to_3`
- [x] Ring max correct after repeated Dan toggle → `test_editor_controls.py::test_ring_max_correct_after_repeated_dan_toggle`
- [x] Ring max never exceeds bounds after many toggles → `test_editor_controls.py::test_ring_max_never_exceeds_bounds_after_many_toggles`
- [x] Ring at 5 stable across Dan toggle → `test_editor_controls.py::test_ring_at_5_stable_across_dan_toggle`
- [x] Changing school at Dan 4 clamps the old school ring back to non-school max (5) → `test_editor_controls.py::test_school_change_at_dan_4_clamps_old_school_ring`
- [x] Changing school_ring_choice (variable-ring school) clamps the old pick back to non-school max → `test_editor_controls.py::test_school_ring_choice_change_clamps_old_school_ring`
- [x] A persisted out-of-range ring value gets clamped on edit-page init → `test_editor_controls.py::test_corrupt_state_clamps_on_edit_page_load`
- [x] Round-trip school change (A → B → A) preserves the ring invariant after each step → `test_editor_controls.py::test_round_trip_school_change_keeps_invariant`
- [x] Round-trip school_ring_choice flip (variable-ring school cycled through several rings) preserves the invariant → `test_editor_controls.py::test_round_trip_school_ring_choice_keeps_invariant`
- [x] A long compound sequence touching Dan, school, school_ring_choice, and rings preserves the invariant after each step → `test_editor_controls.py::test_compound_dan_and_school_change_sequence`
- [x] - button stays appropriately disabled across a school swap that turns the school ring into a non-school ring → `test_editor_controls.py::test_lower_ring_blocked_at_min_then_school_swap`
- [x] 500-step deterministic fuzz across all four axes (knack +/-, ring +/-, school change, school_ring_choice flip), parametrized over three seeds, with a persist+reload round-trip every 100 steps that asserts the rehydrated state equals the pre-reload state (i.e. nothing the editor's load-time reconciler needs to clamp) → `test_editor_controls.py::test_fuzz_random_sequence_keeps_ring_invariant`

## Character Editor — Combat Skills

- [x] Attack/parry +/- update XP → `test_combat_skills.py::test_combat_skill_xp_live_calculation`
- [x] Parry cannot exceed attack + 1 → `test_combat_skills.py::test_parry_cannot_exceed_attack_plus_1`
- [x] Attack cannot go below parry - 1 → `test_combat_skills.py::test_attack_cannot_lower_below_parry_minus_1`
- [x] Combat skills persist through apply → `test_combat_skills.py::test_create_with_combat_skills_and_publish`
- [x] Sheet attack/parry rows: roll formula left of pips, pips vertically aligned with knack pips below → `test_combat_skills.py::test_attack_parry_pips_align_with_knack_pips`
- [x] XP updates on combat skill change → `test_live_xp.py::test_xp_updates_on_combat_skill_change`
- [x] Attack min 1 (- disabled) → `test_editor_controls.py::test_attack_min_1`
- [x] Attack max 5 (+ disabled) → `test_editor_controls.py::test_attack_max_5`

## Character Editor — Skills

- [x] Skill +/- buttons update XP → `test_live_xp.py::test_xp_updates_on_skill_change`
- [x] Skill - disabled at rank 0 → `test_editor_controls.py::test_skill_min_0`
- [x] Skill + disabled at rank 5 → `test_editor_controls.py::test_skill_max_5`
- [x] Basic skill XP increases spent → `test_editor_controls.py::test_basic_skill_xp_cost`
- [x] Advanced skill costs more → `test_editor_controls.py::test_advanced_skill_costs_more`
- [x] Per-row XP totals on skills, school knacks, rings, attack/parry read "N XP spent" (not "N XP"); advantages/disadvantages still read plain "N XP" → `test_editor_controls.py::test_per_row_xp_labels_say_spent_not_just_xp`

## Character Editor — Honor / Rank / Recognition

- [x] Honor +/- updates XP → `test_live_xp.py::test_xp_honor_change`
- [x] Honor min 1.0 (- disabled) → `test_editor_controls.py::test_honor_min`
- [x] Honor max 5.0 (+ disabled) → `test_editor_controls.py::test_honor_max`
- [x] Rank locked (both buttons disabled) → `test_editor_controls.py::test_rank_locked_buttons_disabled`
- [x] Recognition min 7.5 (- disabled) → `test_editor_controls.py::test_recognition_min_7_5`
- [x] Recognition max enforced → `test_editor_controls.py::test_recognition_max`
- [x] Halve sets recognition to 3.5 → `test_editor_controls.py::test_recognition_halve_sets_3_5`
- [x] Halve grants +3 XP → `test_editor_controls.py::test_recognition_halve_grants_3_xp`
- [x] Unhalve restores to 7.5 → `test_editor_controls.py::test_recognition_unhalve_restores`
- [x] Halved min is 3.5 → `test_editor_controls.py::test_recognition_halved_min_3_5`
- [x] Halved recognition can be raised → `test_editor_controls.py::test_recognition_halved_can_raise`

## Character Editor — GM-awarded Rank/Recognition Bonuses

- [x] GM-award button visible on editor → `test_gm_awards.py::test_award_button_visible_on_editor`
- [x] Award modal opens and closes → `test_gm_awards.py::test_award_modal_opens_and_closes`
- [x] Apply disabled without source text → `test_gm_awards.py::test_award_apply_disabled_without_source`
- [x] Apply disabled when both deltas are zero → `test_gm_awards.py::test_award_apply_disabled_when_both_zero`
- [x] Applying an award updates rank and recognition → `test_gm_awards.py::test_apply_award_updates_rank_and_recognition`
- [x] Award appears in history list → `test_gm_awards.py::test_award_appears_in_history_list`
- [x] First award locks Recognition +/- → `test_gm_awards.py::test_recognition_locked_after_first_award`
- [x] First award locks "Halve Recognition" checkbox → `test_gm_awards.py::test_recognition_halved_locked_after_first_award`
- [x] Editing an award's rank delta updates rank → `test_gm_awards.py::test_edit_award_rank_delta_updates_rank`
- [x] Deleting an award restores rank and recognition → `test_gm_awards.py::test_delete_award_restores_rank`
- [x] Source text edit does NOT trigger draft → `test_gm_awards.py::test_source_edit_does_not_trigger_modified_badge`
- [x] Reputation tab applies Good Reputation → `test_gm_awards.py::test_reputation_tab_applies_good_reputation`
- [x] Reputation award shows badge in history → `test_gm_awards.py::test_reputation_award_shows_badge_in_history`

## Character Editor — Advantages & Disadvantages

- [x] Advantage checkbox toggles XP → `test_live_xp.py::test_xp_updates_on_advantage_toggle`
- [x] Disadvantage checkbox adds XP to budget → `test_live_xp.py::test_xp_updates_on_disadvantage_toggle`
- [x] Wealthy disabled → `test_editor_controls.py::test_wealthy_disabled`
- [x] Poor disabled → `test_editor_controls.py::test_poor_disadvantage_disabled`
- [x] Campaign advantage toggles XP → `test_editor_controls.py::test_campaign_advantage_toggles_xp`
- [x] Campaign disadvantage toggles XP → `test_editor_controls.py::test_campaign_disadvantage_toggles_xp`
- [x] Campaign advantage tooltip renders full rules text → `test_editor_controls.py::test_campaign_advantage_tooltip_has_full_rules_text`
- [x] Campaign disadvantage tooltip renders full rules text (with bullets) → `test_editor_controls.py::test_campaign_disadvantage_tooltip_has_full_rules_text`
- [x] Skill tooltip on edit page renders canonical rules_text (matches view sheet) → `test_editor_controls.py::test_editor_skill_tooltip_has_canonical_rules_text`

## Character Editor — Exclusive Pairs

- [x] Vain disables Unkempt → `test_exclusive_pairs.py::test_vain_disables_unkempt`
- [x] Unkempt disables Vain → `test_exclusive_pairs.py::test_unkempt_disables_vain`
- [x] Lucky and Unlucky can coexist → `test_exclusive_pairs.py::test_lucky_and_unlucky_can_coexist`
- [x] Imperial Favor disables Imperial Disdain → `test_exclusive_pairs.py::test_imperial_favor_disables_imperial_disdain`
- [x] Imperial Disdain disables Imperial Favor → `test_exclusive_pairs.py::test_imperial_disdain_disables_imperial_favor`
- [x] Quick Healer disables Slow Healer → `test_exclusive_pairs.py::test_quick_healer_disables_slow_healer`
- [x] Slow Healer disables Quick Healer → `test_exclusive_pairs.py::test_slow_healer_disables_quick_healer`
- [x] Virtue disables Unconventional → `test_exclusive_pairs.py::test_virtue_disables_unconventional`
- [x] Unconventional disables Virtue → `test_exclusive_pairs.py::test_unconventional_disables_virtue`
- [x] Righteous Sting disables Venomous Sting → `test_exclusive_pairs.py::test_righteous_disables_venomous`
- [x] Venomous Sting disables Righteous Sting → `test_exclusive_pairs.py::test_venomous_disables_righteous`
- [x] Disabled pair shows "Cannot be taken with" tooltip → `test_exclusive_pairs.py::test_exclusive_tooltip_shows_reason`
- [x] Unchecking re-enables the other → `test_exclusive_pairs.py::test_unchecking_reenables_pair`

## Character Editor — Advantage Detail Fields

- [x] Higher Purpose: text field appears → `test_advantage_details.py::test_higher_purpose_shows_detail_fields`
- [x] Higher Purpose: text persists after reload → `test_advantage_details.py::test_higher_purpose_shows_detail_fields`
- [x] Higher Purpose: skill checkboxes appear → `test_advantage_details.py::test_higher_purpose_skill_checkboxes`
- [x] Virtue: text field appears → `test_advantage_details.py::test_virtue_shows_text_field`
- [x] Virtue: text shown on sheet → `test_advantage_details.py::test_virtue_shows_text_field`
- [x] Specialization sub-section: + Add / × remove buttons; multiple rows; each costs 2 XP → `test_advantage_details.py::test_specialization_sub_section_lets_you_add_multiple_rows`
- [x] Specialization full lifecycle (multi-row in editor → View Sheet renders one row each → roll modal alt-total carries the matching spec's text) → `test_advantage_details.py::test_specialization_full_lifecycle_multiple_rows_view_sheet_roll_modal`
- [x] Specialization dropdown includes Attack and Parry combat skills (persists to sheet) → `test_advantage_details.py::test_specialization_dropdown_includes_attack_and_parry`
- [x] Attack-Specialization checkbox on attack modal (per-spec checkbox, +10, breakdown, hit-chance shift) → `test_advantage_details.py::test_attack_specialization_checkboxes_on_attack_modal`
- [x] Attack-Specialization section hidden when no Spec on Attack → `test_advantage_details.py::test_attack_specialization_section_hidden_without_attack_spec`
- [x] Attack-Specialization checkbox shows on other attack-type modals (knack:double_attack) → `test_advantage_details.py::test_attack_specialization_checkbox_visible_on_other_attack_variants`
- [x] Dark Secret: private click-to-edit box + "GM has not yet chosen" knower line; no inline input / player dropdown → `test_advantage_details.py::test_dark_secret_shows_fields`
- [x] Dark Secret modal: opens from the box, shows the privacy explanation + textarea + knower help icon; Save persists via POST /dark-secret, Cancel discards; reload keeps text → `test_advantage_details.py::test_dark_secret_modal_saves_without_draft`
- [x] Dark Secret is metadata: saving text/knower never shows Apply Changes on a published character → `test_advantage_details.py::test_dark_secret_modal_saves_without_draft`, `test_dark_secret_gm_sets_knower`
- [x] Dark Secret on View Sheet for owner: text + padlock; "known by <player>" once the GM picks → `test_advantage_details.py::test_dark_secret_modal_saves_without_draft`, `test_dark_secret_gm_sets_knower`
- [x] Dark Secret knower: GM-only player dropdown in the modal (owner never listed); choice shown on the knower line, after reload, and on the sheet → `test_advantage_details.py::test_dark_secret_gm_sets_knower`
- [x] Dark Secret privacy: granted non-owner editor sees the private notice (no box/modal, no text in page source); GET/POST /dark-secret return 403 from a crafted fetch; owner's secret survives the editor's session → `test_advantage_details.py::test_dark_secret_hidden_from_granted_editor_and_viewers`
- [x] Dark Secret privacy: plain viewer sees the padlock "private" note on the sheet and no text → `test_advantage_details.py::test_dark_secret_hidden_from_granted_editor_and_viewers`
- [x] Jealousy: text field appears → `test_advantage_details.py::test_jealousy_shows_text`
- [x] Good Reputation: text field appears → `test_advantage_details.py::test_good_reputation_shows_text`
- [x] Bad Reputation: text field appears → `test_advantage_details.py::test_bad_reputation_shows_text`
- [x] Unconventional: text field appears → `test_advantage_details.py::test_unconventional_shows_text`
- [x] Detail fields hidden when unchecked → `test_advantage_details.py::test_detail_hidden_when_unchecked`
- [x] Editing the freeform text on a published advantage is metadata: Apply / Discard buttons stay hidden, text auto-persists → `test_advantage_details.py::test_text_only_edit_on_published_advantage_is_metadata`

## Character Editor — Auto-save

- [x] Changes auto-save and persist → `test_edit_character.py::test_edit_auto_saves`
- [x] Save status shows "Saved" → `test_editor_controls.py::test_save_status_indicator`
- [x] 5xx failures retry until save succeeds → `test_autosave_retry.py::test_5xx_failure_retries_until_save_succeeds`
- [x] 4xx failures are terminal, no retry → `test_autosave_retry.py::test_4xx_failure_is_terminal_no_retry`
- [x] beforeunload warns when save failed → `test_autosave_retry.py::test_beforeunload_warns_when_save_failed`

### Concurrent editors (build revision; edit.html conflict modal, _enqueueWrite, discard / apply)

- [x] An autosave from a tab that has not seen another editor's save is refused (409): the "changed somewhere else" modal opens, nothing is overwritten on the server, and this tab's text is left alone → `test_editor_conflict.py::test_stale_autosave_is_refused_and_the_editor_asks`
- [x] "Decide later" closes the modal; autosave stays paused (no further /autosave requests on edit), the status reads "Not saved - changed elsewhere", and the Resolve button reopens the modal → `test_editor_conflict.py::test_saving_stays_paused_until_the_user_decides`
- [x] "Load the latest version" reloads to the other editor's version with no beforeunload dialog, and the reloaded tab saves normally → `test_editor_conflict.py::test_load_the_latest_version`
- [x] "Keep my version" saves this tab's build over the other, hides the modal and the Resolve button, and un-pauses autosave → `test_editor_conflict.py::test_keep_my_version`
- [x] Apply Changes is refused (409, no redirect, conflict modal) when another editor saved after this tab's last save → `test_editor_conflict.py::test_apply_refuses_a_draft_this_tab_has_not_seen`
- [x] Discard Changes is refused when another editor saved after the diff list was drawn: nothing is discarded, the stale notice shows, the list refreshes to include their change, and confirming again discards → `test_editor_conflict.py::test_discard_refuses_a_change_that_was_never_listed`
- [x] A GM XP award while an editor tab is open: the tab's conflict modal says Earned XP changed, the field shows the awarded value, and "Keep my version" keeps the award → `test_editor_conflict.py::test_keep_my_version_keeps_a_gm_xp_award`
- [x] A tab whose own Earned XP edit is the refused save keeps its own value and shows no XP note → `test_editor_conflict.py::test_a_tab_that_changed_earned_xp_keeps_its_own_value`
- [x] The conflict modal's three buttons all fit a 375x700 viewport → `test_editor_conflict.py::test_conflict_modal_fits_a_phone_screen`

## Character Editor — Apply Changes Modal

- [x] Apply Changes button opens modal → `test_publish_revert.py::test_apply_redirects_to_view_sheet`
- [x] Modal requires description → `test_apply_modal.py::test_apply_disabled_when_empty`
- [x] First version pre-populates "Initial character creation" → `test_apply_modal.py::test_first_version_prepopulates`
- [x] Subsequent versions blank → `test_apply_modal.py::test_subsequent_version_blank`
- [x] Quick-fill "adventure XP" → `test_apply_modal.py::test_quickfill_adventure_xp`
- [x] Quick-fill "mid-adventure" → `test_apply_modal.py::test_quickfill_mid_adventure`
- [x] Apply disabled when empty → `test_apply_modal.py::test_apply_disabled_when_empty`
- [x] Apply disabled without school selected → `test_apply_modal.py::test_apply_disabled_without_school`
- [x] School locked after publish → `test_apply_modal.py::test_school_locked_after_publish`
- [x] Cancel closes modal → `test_apply_modal.py::test_cancel_closes_modal`
- [x] Apply redirects to sheet → `test_publish_revert.py::test_apply_redirects_to_view_sheet`
- [x] No draft banner after apply → `test_publish_revert.py::test_apply_then_no_draft_banner`
- [x] Discard Changes button hidden for never-applied draft (no published_state to revert to) → `test_apply_modal.py::test_discard_button_hidden_for_never_applied_draft`
- [x] Neither Apply nor Discard button visible when there are no unapplied changes → `test_apply_modal.py::test_neither_button_visible_when_no_unapplied_changes`
- [x] Discard full flow: edit -> click Discard -> modal lists diff lines -> Cancel keeps draft, Confirm reverts to published state and hides both buttons → `test_apply_modal.py::test_discard_full_flow_modal_diff_and_revert`
- [x] Age metadata: setting age does not flip the character to "unpublished changes" (Apply/Discard stay hidden); the View Sheet flags an unset age as a Validation Issue and that issue clears once the player sets a value → `test_apply_modal.py::test_age_metadata_does_not_count_as_unapplied_changes`
- [x] Age is bidirectionally linked between the Edit Sheet and the AI art generation form: setting age on the sheet pre-fills the art form; changing age on the art form syncs back to the sheet without flipping the character to "modified" → `test_character_art_generate.py::test_age_field_is_bidirectional_between_sheet_and_art_form`

## Character Editor — Visibility Toggle

- [x] New character starts hidden, banner above Basics + visibility chip read 'Hidden' → `test_create_character.py::test_new_character_starts_hidden_with_banner_and_chip`
- [x] Chip click flips hidden -> visible (banner hides, label updates, persists across reload) → `test_create_character.py::test_visibility_chip_toggles_hidden_to_visible`
- [x] Chip is bidirectional - clicking on a visible character re-hides it (banner reappears) → `test_create_character.py::test_visibility_chip_can_re_hide_a_visible_character`
- [x] Apply Changes does not auto-reveal: leaving the modal checkbox unchecked keeps is_hidden=True → `test_create_character.py::test_apply_changes_keeps_hidden_when_checkbox_unchecked`
- [x] Apply Changes with the modal checkbox ticked clears is_hidden in one action → `test_create_character.py::test_apply_changes_with_checkbox_makes_visible`
- [x] The Apply Changes modal omits the visibility checkbox when the character is already visible → `test_create_character.py::test_apply_changes_modal_omits_checkbox_when_already_visible`
- [x] Hidden character is not listed on the homepage for non-editors; appears once the chip is flipped → `test_create_character.py::test_hidden_draft_not_listed_on_homepage_for_non_editor`
- [x] Editors see hidden characters on the homepage with a dashed gray outline and a 'Hidden' pill → `test_create_character.py::test_homepage_card_styled_differently_when_hidden`
- [x] A visible character's card has no hidden marker or pill → `test_create_character.py::test_homepage_visible_card_omits_hidden_styling`
- [x] The View Sheet page renders a 'Hidden' pill next to the character name for hidden characters; pill disappears once toggled visible → `test_create_character.py::test_sheet_view_shows_hidden_indicator_next_to_name`

## Character Sheet — Header & Permissions

- [x] Edit button visible for editor → `test_permissions.py::test_edit_delete_visible_for_editor`
- [x] Delete button visible for editor → `test_permissions.py::test_edit_delete_visible_for_editor`
- [x] Edit hidden for non-editor → `test_permissions.py::test_edit_delete_hidden_for_nonadmin`
- [x] Delete hidden for non-editor → `test_permissions.py::test_edit_delete_hidden_for_nonadmin`
- [x] Delete shows confirmation → `test_permissions.py::test_delete_confirmation_dialog`
- [x] Draft name visible to all → `test_edit_character.py::test_view_sheet_shows_published_name`

## Character Sheet — Draft Banners

- [x] "Draft" banner for never-applied → `test_banners.py::test_draft_banner_for_new_character`
- [x] "Draft changes" banner for modified → `test_banners.py::test_draft_changes_banner_after_edit`
- [x] No banner for clean → `test_banners.py::test_no_banner_after_apply`

## Character Sheet — Status Display

- [x] Honor displayed → `test_sheet_display.py::test_honor_displayed`
- [x] Rank displayed without a "(locked)" indicator (the view sheet drops it; editor still shows it) → `test_sheet_display.py::test_rank_displayed_without_locked_indicator`
- [x] Rank row renders no pill markup when no contextual modifiers apply → `test_sheet_display.py::test_rank_no_pills_when_no_modifiers`
- [x] Status chevron expands a status row's detail breakdown (replaces the legacy hover tooltip) → `test_sheet_display.py::test_status_chevron_expands_detail`
- [x] A status row with two distinct pill labels renders the multi-modifier pill format with signed deltas → `test_sheet_display.py::test_status_multi_modifier_pills_show_signed_deltas`
- [x] Status row label, number, and chevron stay on the top line when pills wrap to multiple text lines → `test_sheet_display.py::test_status_row_chevron_stays_on_top_line_when_pills_wrap`
- [x] Homepage group header is a link to the Group Summary; chars listed alphabetically; social adv chip renders → `test_groups.py::test_homepage_group_header_links_to_group_summary`
- [x] Group Summary hides ``is_hidden`` characters even from admins → `test_groups.py::test_group_summary_hides_hidden_characters`
- [x] Dark Secret map: GM's Dark Secret chip on Group Summary links to `/groups/{id}/dark-secrets`; map renders knower -> holder arrow (data-from/data-to), portraits + names, halo on uninvolved character → `test_groups.py::test_dark_secret_map_page`
- [x] Dark Secret map: hovering an arrow lights it up (accent, thicker stroke) and shows the instant "<holder>'s dark secret is known by <knower>" tooltip; hovering a halo shows the "Righteousness is its own reward..." tooltip; tooltip keeps a fixed 288px width and flips left of the cursor near the right edge; leaving hides it; the group-name nav link (title reads "<Group> Dark Secrets") returns to the group → `test_groups.py::test_dark_secret_map_page`
- [x] Group Summary Unlucky chips render correct styling per-character (gold unused vs gray strikethrough used) when multiple party members have populated adventure_state - regression for the double-quoted x-data attribute that truncated on embedded JSON → `test_groups.py::test_group_summary_unlucky_chips_render_correct_styling_per_character`
- [x] Group Summary "Apply Unlucky" marks Unlucky used: chip turns gray, persists across reload, sheet toggle is on (sends the `toggle` op to `/track/op`, not the retired `/track`) → `test_groups.py::test_group_summary_apply_unlucky_marks_it_used`
- [x] Group Summary hidden chip tooltips (lineage, Honor, adv/disadv chips) are clamped on screen, so they never give the page an empty horizontal scroll (175% zoom, phone widths) → `test_groups.py::test_group_summary_hidden_tooltips_do_not_widen_the_page`
- [x] Imperial Favor's family + post modifiers collapse into a single ``for Imperials`` pill (and the expanded view still shows both contexts) → `test_sheet_display.py::test_status_imperial_favor_alone_renders_single_pill`
- [x] Lineage dropdown lifecycle (pick canonical, ``?`` help-tooltip carries the description, switch to Other, custom value round-trips, View Sheet shows it, metadata-only edit doesn't flip unpublished) → `test_apply_modal.py::test_lineage_metadata_full_lifecycle`
- [x] Lineage tooltip wraps canonical pick on the View Sheet (description in tooltip-content) → `test_apply_modal.py::test_lineage_tooltip_renders_on_view_sheet_for_canonical_pick`
- [x] Highest Regard adds a ``+2.0 for Wasp`` pill to Rank and Recognition (expanded shows the per-source context) → `test_sheet_display.py::test_status_highest_regard_renders_for_wasp_pill`
- [x] Minor Clan Major Ally adds a ``+3.0 for <Clan>`` pill to Rank and Recognition → `test_sheet_display.py::test_status_minor_clan_major_ally_renders_for_clan_pill`
- [x] Peasantborn campaign disadvantage renders a ``(0 in court)`` pill on the Rank row and the expanded bullet ``Peasantborn: <name> is never considered to be of peer standing with any samurai-born person.`` → `test_sheet_display.py::test_status_peasantborn_renders_zero_in_court_pill`
- [x] Recognition displayed → `test_sheet_display.py::test_recognition_displayed`
- [x] Money row displays both stipend and on-hand koku (locked Spring equinox disbursal, tracked to the nearest hundredth i.e. the zeni) → `test_sheet_display.py::test_money_row_displays_stipend_and_on_hand`
- [x] Money row chevron expands to show the stipend calculation breakdown alongside the ledger → `test_sheet_advanced.py::test_money_expand_shows_stipend_calculation`
- [x] Household Wealth bumps the Money row's stipend and on-hand disbursal → `test_sheet_advanced.py::test_money_with_household_wealth`
- [x] Merchant 4th Dan bumps the Money row's stipend (16 → 81) and the on-hand disbursal shows 81/4 = 20.25 in full at zeni precision → `test_sheet_advanced.py::test_money_with_merchant_4th_dan`
- [x] Spring equinox disbursal is locked: row renders but the × delete button is hidden → `test_sheet_advanced.py::test_money_locked_disbursal_has_no_visible_delete_button`
- [x] Add income flow: button opens modal, submitting label + amount POSTs to /money/add and on-hand reflects the new income immediately (whole koku render with one decimal) → `test_sheet_advanced.py::test_money_add_income_flow`
- [x] Add expense flow: amount deducts from on-hand and the entry's amount renders with a leading "-" (whole koku render with one decimal) → `test_sheet_advanced.py::test_money_add_expense_flow`
- [x] A user-added entry can be deleted via its × button; on-hand rebases and the locked disbursal stays put → `test_sheet_advanced.py::test_money_user_entry_can_be_deleted`
- [x] Modal client-side validation rejects a blank description without posting → `test_sheet_advanced.py::test_money_modal_rejects_blank_label`
- [x] Modal client-side validation rejects a non-positive amount without posting → `test_sheet_advanced.py::test_money_modal_rejects_non_positive_amount`
- [x] A fractional amount rounds half-up to the nearest hundredth/zeni (1.655 → 1.66) and the rounded value is what flows into on-hand and the ledger row → `test_sheet_advanced.py::test_money_fractional_amount_rounds_half_up_to_zeni`
- [x] A zeni-level amount (0.07) is kept at hundredth precision in the ledger row and on-hand, while whole-koku figures still render with a single decimal → `test_sheet_advanced.py::test_money_zeni_amount_kept_at_hundredth_precision`
- [x] Non-editor viewing someone else's published sheet sees the stipend but not the cash on-hand, the ledger entries, or the add-income/expense buttons; the private fields are also stripped from the embedded Alpine state so they can't be read via DevTools → `test_sheet_advanced.py::test_money_non_editor_sees_stipend_but_not_on_hand_or_ledger`
- [x] The "koku" glossary term renders in theme gold (rgb(184,134,11)) with the help cursor, distinct from the pointer cursor on the rest of the Money row → `test_sheet_advanced.py::test_koku_term_is_gold_with_help_cursor`
- [x] Clicking the koku term opens the currency reference modal (koku/bu/zeni/sen denominations) and does not toggle the Money row's expand/collapse → `test_sheet_advanced.py::test_koku_click_opens_currency_modal`
- [x] The currency modal closes via its X button and via Escape → `test_sheet_advanced.py::test_koku_modal_closes_via_button_and_escape`
- [x] A non-editor can open the currency reference modal from the stipend line (informational, not gated by read-only mode) → `test_sheet_advanced.py::test_koku_modal_available_to_non_editor`

## Character Sheet — Tracking

- [x] Initial values show 0 → `test_tracking.py::test_tracking_shows_initial_values`
- [x] Light wounds + opens modal → `test_light_wounds.py::test_plus_opens_modal`
- [x] Light wounds modal: add to total → `test_light_wounds.py::test_modal_add_to_total`
- [x] Light wounds modal: set total directly → `test_light_wounds.py::test_modal_set_total`
- [x] Light wounds modal: Add auto-opens wound check → `test_light_wounds.py::test_add_to_total_auto_opens_wound_check`
- [x] Light wounds modal: Set auto-opens wound check → `test_light_wounds.py::test_set_total_auto_opens_wound_check`
- [x] Light wounds modal: Set to 0 does not open wound check → `test_light_wounds.py::test_set_total_to_zero_does_not_open_wound_check`
- [x] Light wounds modal: take serious wounds and reset → `test_light_wounds.py::test_modal_take_serious_and_reset`
- [x] Light wounds - opens dropdown → `test_light_wounds.py::test_minus_dropdown_reset`
- [x] Light wounds - dropdown: reset to 0 → `test_light_wounds.py::test_minus_dropdown_reset`
- [x] Light wounds - dropdown: enter new total → `test_light_wounds.py::test_minus_dropdown_enter_new_total`
- [x] Light wounds - disabled at 0 → `test_light_wounds.py::test_minus_disabled_at_zero`
- [x] Light wounds persist via modal → `test_tracking.py::test_wound_tracking_persists`
- [x] Serious wounds +/- works → `test_tracking_advanced.py::test_serious_wounds_increment_decrement`
- [x] Serious wounds persist → `test_tracking_advanced.py::test_serious_wounds_persist`
- [x] Void points +/- works → `test_tracking.py::test_void_points_tracking`
- [x] Void points persist → `test_tracking_advanced.py::test_void_points_persist`
- [x] Void points max enforced → `test_tracking_advanced.py::test_void_points_max_enforced`
- [x] Wound - disabled at 0 → `test_tracking_advanced.py::test_wound_minus_disabled_at_zero`
- [x] Per-adventure renders with JSON → `test_tracking.py::test_tracking_renders_with_per_adventure_abilities`
- [x] Absorb Void: per-adventure counter (X uses where X = rank), each "use" regains 1 spent VP, button disabled at full VP, undo refunds the use AND re-spends the VP, no dice icon (not rollable) → `test_tracking.py::test_absorb_void_use_regains_one_spent_vp`
- [x] Lucky toggle works → `test_tracking_advanced.py::test_lucky_toggle_works`
- [x] Lucky toggle persists → `test_tracking_advanced.py::test_lucky_toggle_persists`
- [x] Unlucky toggle shown → `test_sheet_advanced.py::test_unlucky_toggle`
- [x] Reset per-adventure → `test_tracking_advanced.py::test_reset_per_adventure`
- [x] Reset modal lists abilities to restore → `test_tracking_advanced.py::test_reset_modal_lists_abilities_to_restore`
- [x] Togashi 3rd Dan sheet shows Daily Athletics Raises tracker → `test_tracking_advanced.py::test_togashi_3rd_dan_daily_raises_tracker_row`
- [x] Per-day abilities have a dedicated Reset button with tooltip → `test_tracking_advanced.py::test_per_day_ability_has_its_own_reset_button_with_tooltip`
- [ ] Per-day Reset button renders to the LEFT of the +/- counter → `test_tracking_advanced.py::test_per_day_reset_button_renders_left_of_counter`
- [x] Per-day reset button is disabled until spent → `test_tracking_advanced.py::test_per_day_reset_button_disabled_until_spent`
- [x] Per-day reset button restores just that pool → `test_tracking_advanced.py::test_per_day_reset_button_restores_pool`
- [x] Per-day reset leaves other counters alone → `test_tracking_advanced.py::test_per_day_reset_leaves_other_counters_alone`
- [x] Per-adventure reset still clears per-day pools → `test_tracking_advanced.py::test_per_adventure_reset_also_clears_per_day_pools`
- [ ] Per-adventure reset also clears leftover action dice; summary mentions them → `test_tracking_advanced.py::test_per_adventure_reset_also_clears_action_dice`
- [ ] Per-adventure Reset button stays enabled when the only stale state is action dice → `test_tracking_advanced.py::test_reset_button_enabled_with_only_action_dice`
- [x] Non-per-day counter has no per-ability reset button → `test_tracking_advanced.py::test_non_per_day_counter_has_no_reset_button`
- [x] Tracking buttons hidden for non-editors → `test_permissions.py::test_tracking_buttons_hidden_for_nonadmin`

### Night's Rest

- [x] Night's Rest button renders to the right of Reset when both are present → `test_tracking_advanced.py::test_nights_rest_button_renders_next_to_reset`
- [x] Night's Rest button renders for characters with no per-adventure abilities → `test_tracking_advanced.py::test_nights_rest_button_renders_without_per_adventure`
- [x] Night's Rest button hidden for non-editors → `test_tracking_advanced.py::test_nights_rest_button_hidden_for_non_editor`
- [x] "Nothing to restore" modal when nothing would change → `test_tracking_advanced.py::test_nights_rest_nothing_modal_when_no_changes`
- [x] Confirm modal lists effect bullets (Heal N LW, Restore N VP, etc) → `test_tracking_advanced.py::test_nights_rest_confirm_modal_lists_effects`
- [x] Confirm applies LW=0 and VP regen for a non-Ishi (1 VP per night) → `test_tracking_advanced.py::test_nights_rest_confirm_applies_heal_lw_and_vp`
- [x] Cancel button closes modal and leaves state unchanged → `test_tracking_advanced.py::test_nights_rest_cancel_leaves_state_unchanged`
- [x] Accelerate checkbox visible only when SW remains after the default heal → `test_tracking_advanced.py::test_nights_rest_accelerate_visible_only_with_sw_remaining`
- [x] Accelerate checkbox updates the displayed SW heal count in place → `test_tracking_advanced.py::test_nights_rest_accelerate_updates_heal_count_in_place`
- [x] Isawa Ishi VP regen = lowest ring (modal label) → `test_tracking_advanced.py::test_nights_rest_isawa_ishi_lists_lowest_ring_vp`
- [x] Refreshes Absorb Void for Isawa Ishi (per-day for that school only) → `test_tracking_advanced.py::test_nights_rest_refreshes_absorb_void_only_for_ishi`
- [x] Does NOT refresh Absorb Void for non-Ishi (Kitsune Warden: per-adventure) → `test_tracking_advanced.py::test_nights_rest_does_NOT_refresh_absorb_void_for_kitsune`
- [x] Does NOT clear Lucky toggle (per-adventure, not per-day) → `test_tracking_advanced.py::test_nights_rest_does_not_clear_lucky_toggle`
- [x] Clears leftover action dice and announces the count in the modal → `test_tracking_advanced.py::test_nights_rest_clears_action_dice`
- [x] Quick Healer heals 2 SW on the first night after becoming injured → `test_tracking_advanced.py::test_nights_rest_quick_healer_heals_2_on_first_night`
- [x] Slow Healer heals 0 SW on the first night after becoming injured (suppression) → `test_tracking_advanced.py::test_nights_rest_slow_healer_heals_0_on_first_night`

### Concurrent writers (tracking revision; `_tracking_js.html` save / adoptServerState, tracking.html notice)

- [x] A tracking OPERATION (a tracking-section button) from a tab that missed another tab's change still lands, and the tab catches up in the same reply - no notice, no reload → `test_tracking_concurrency.py::test_an_operation_from_a_tab_that_missed_a_change_still_lands`
- [x] A whole-state save (the flows not yet moved to operations) from a tab that has not seen another tab's change is refused (409) instead of overwriting it; the tab adopts the server's values (the other tab's void spend is NOT refunded), its own change is not applied, the "changed somewhere else" notice appears, and none of it reloads the page → `test_tracking_concurrency.py::test_stale_save_is_refused_and_the_tab_recovers_without_reload`
- [x] After recovering, the tab's next save lands, and both tabs' changes survive a reload → `test_tracking_concurrency.py::test_after_recovering_the_tab_can_save_again`
- [x] The stale notice has a working dismiss button → `test_tracking_concurrency.py::test_stale_notice_can_be_dismissed`
- [x] Clicks made while an operation is in flight are queued in order, not dropped: three rapid SW + clicks against a slowed /track/op all persist, with no stale notice → `test_tracking_concurrency.py::test_rapid_clicks_all_persist`
- [x] The stale notice stays inside a 375px viewport with no horizontal overflow → `test_tracking_concurrency.py::test_stale_notice_fits_a_phone_screen`

## Character Sheet — Skill Roll Display

- [x] Skills with rank show roll → `test_sheet_display.py::test_skill_with_rank_shows_roll`
- [x] Charming bonus on Etiquette → `test_sheet_display.py::test_charming_bonus_on_etiquette`
- [x] Fierce bonus on Bragging → `test_sheet_display.py::test_fierce_bonus_on_bragging`
- [x] Honor bonus on Bragging → `test_sheet_display.py::test_honor_bonus_on_bragging`
- [x] Discerning on Investigation → `test_skill_rolls_display.py::test_discerning_bonus_on_investigation`
- [x] Discerning on Interrogation → `test_skill_rolls_display.py::test_discerning_bonus_on_interrogation`
- [x] Edit Sheet shows +5 from Discerning on Interrogation but +10 from Discerning on Investigation (regression: JS treated both as flat +5) → `test_skill_rolls_display.py::test_discerning_editor_shows_plus_5_on_interrogation_and_plus_10_on_investigation`
- [x] Genealogist on Heraldry → `test_skill_rolls_display.py::test_genealogist_bonus_on_heraldry`
- [x] Tactician on Strategy → `test_skill_rolls_display.py::test_tactician_bonus_on_strategy`
- [x] Tactician on History → `test_skill_rolls_display.py::test_tactician_bonus_on_history`
- [x] Worldly on Commerce → `test_skill_rolls_display.py::test_worldly_bonus_on_commerce`
- [x] History synergy on Culture → `test_skill_rolls_display.py::test_history_synergy_on_culture`
- [x] Acting synergy on Sincerity → `test_skill_rolls_display.py::test_acting_synergy_on_sincerity`
- [x] History → Heraldry synergy is conditional ("for non-individuals") → `test_skill_rolls_display.py::test_history_heraldry_synergy_is_conditional_on_sheet`
- [x] Recognition bonus on Bragging → `test_skill_rolls_display.py::test_recognition_bonus_on_bragging`
- [x] Transparent note on Sincerity → `test_skill_rolls_display.py::test_transparent_note_on_sincerity`
- [x] Unkempt note on Culture → `test_skill_rolls_display.py::test_unkempt_note_on_culture`
- [x] Thoughtless note on Tact → `test_skill_rolls_display.py::test_thoughtless_note_on_tact`
- [x] Kind Eye +20 note on Tact and Sincerity → `test_skill_rolls_display.py::test_kind_eye_note_on_tact_and_sincerity`
- [x] Sincerity's Honor bonus labelled "on open rolls" → `test_skill_rolls_display.py::test_sincerity_honor_says_on_open_rolls`
- [x] Kind Eye "Alternative totals" rows in dice modal (Tact + Sincerity) → `test_rolls.py::test_kind_eye_alternative_totals_on_tact_and_sincerity`
- [x] Unkempt -10 to Culture: appears in edit-page parenthetical AND as an "Alternative totals" row in the View Sheet roll modal (never baked into flat formula) → `test_rolls.py::test_unkempt_alternative_total_on_culture_and_edit_note`
- [x] Alternative totals render number-first and append "if all of the above" when 2+ alts → `test_rolls.py::test_alternative_totals_render_number_first_with_all_of_the_above`
- [x] No "if all of the above" line when only one alternative total → `test_rolls.py::test_alternative_totals_no_all_of_the_above_when_only_one`
- [x] Streetwise +5 raise on etiquette/law/intimidation/underworld is purely conditional ("when invoking bounty hunter authority") - surfaces as an Alternative totals row, never baked into the unconditional flat → `test_rolls.py::test_streetwise_surfaces_as_alternative_total`

### Withdrawn (result ceiling of 15)

The codebase's only cap on a roll *result* rather than on dice. Applied at
display time, so a post-roll spend can't lift the total back over it.

- [x] Withdrawn note on Etiquette → `test_skill_rolls_display.py::test_withdrawn_note_on_etiquette`
- [x] Withdrawn note on Sincerity is qualified "on open rolls" (contested lying rolls are uncapped) → `test_skill_rolls_display.py::test_withdrawn_note_on_sincerity_says_open_rolls`
- [x] No Withdrawn note on unaffected skills; note IS present on Etiquette even when unskilled → `test_skill_rolls_display.py::test_withdrawn_no_note_on_unaffected_skill`
- [x] Etiquette roll over 15 displays 15 + "capped at 15 by Withdrawn (rolled N)" breakdown bullet → `test_rolls.py::test_withdrawn_caps_etiquette_roll_at_15`
- [x] Etiquette roll under 15 is untouched and shows no cap bullet (ceiling, not floor) → `test_rolls.py::test_withdrawn_leaves_a_low_etiquette_roll_alone`
- [x] Cap survives a post-roll spend that lifts the uncapped total past 15 → `test_rolls.py::test_withdrawn_cap_survives_a_post_roll_spend`
- [x] Sincerity: base (contested) total uncapped, "on open rolls" Alternative row capped at 15 with "(capped by Withdrawn)" → `test_rolls.py::test_withdrawn_caps_open_sincerity_alternative_only`
- [x] Sincerity open-roll Alternative row under 15 is uncapped and shows no cap note → `test_rolls.py::test_withdrawn_sincerity_alternative_uncapped_when_under_15`
- [x] Etiquette + a conditional bonus (Streetwise): Alternative row renders normally under the cap, caps with "(capped by Withdrawn)" near it, and the whole "Alternative totals" section disappears once the roll itself displays as 15 (the row would repeat the only total) → `test_rolls.py::test_withdrawn_hides_redundant_etiquette_alternative`

### Discordant (may not spend void points on skills)

Per the GM ruling, "skills" = skill:* rolls, attack, parry, and school knacks.
Void stays available on wound checks, athletics, and bare ring rolls. School-
ability void spends are separate handlers and unaffected. Server stamps a
per-formula `void_blocked` flag (`_discordant_blocks_void`); the roll UI hides
void controls where set.

- [x] Skill/attack/parry blocked (void_blocked + 0 options); athletics/ring/wound-check allowed → `test_rolls.py::test_discordant_blocks_void_on_skills_allows_others`
- [x] A skill roll rolls straight through with no void-spend menu for a Discordant character → `test_rolls.py::test_discordant_skill_roll_opens_no_void_menu`
- [x] Attack modal hides the void stepper and shows the "cannot spend void" note → `test_rolls.py::test_discordant_attack_modal_hides_void_shows_note`
- [x] Control: non-Discordant attack modal keeps the void stepper, no note (gating is conditional) → `test_rolls.py::test_non_discordant_attack_modal_keeps_void`
- [x] Parry void follows the active variant: regular parry blocked (cap 0), athletics-parry allowed (cap > 0) → `test_rolls.py::test_discordant_parry_void_follows_active_variant`

## Character Sheet — Advantages & Disadvantages Display

- [x] Advantages listed → `test_sheet_display.py::test_advantages_listed_on_sheet`
- [x] Advantage tooltip → `test_sheet_display.py::test_advantage_tooltip_on_hover`
- [x] Tooltips appear only after a 2000ms hover delay → `test_sheet_display.py::test_tooltip_has_hover_delay`
- [x] Disadvantages listed → `test_sheet_advanced.py::test_disadvantage_listed_on_sheet`
- [x] Detail text shown inline → `test_sheet_advanced.py::test_advantage_detail_inline_on_sheet`
- [x] Campaign advantage XP reflected → `test_sheet_advanced.py::test_campaign_advantage_xp_on_sheet`

## Character Sheet — School Knacks

- [x] Expanded view shows full upstream rules text → `test_sheet_display.py::test_school_knack_expanded_shows_full_rules`
- [x] Iaijutsu knack expanded text wraps "the other combat rules" in a new-tab link to upstream rules → `test_school_abilities.py::test_iaijutsu_knack_links_to_combat_rules`
- [x] Isawa Ishi's Absorb Void rules text inlines a strikethrough "per adventure" + bold "per day" + parenthetical note about the school's special ability → `test_sheet_display.py::test_isawa_ishi_absorb_void_shows_per_day_override`
- [x] Isawa Ishi's Absorb Void override also appears on the editor's school-details panel → `test_sheet_display.py::test_isawa_ishi_absorb_void_override_on_editor`
- [x] Kitsune Warden's Absorb Void rules text shows the canonical per-adventure wording with no override → `test_sheet_display.py::test_kitsune_warden_absorb_void_canonical_text`

## Homepage — Card Layout

- [x] "Draft changes" badge sits below the name row and right-aligned at the bottom of the card so the full character name has the entire top row → `test_banners.py::test_homepage_draft_changes_badge_does_not_truncate_name`

## Character Sheet — XP Summary

- [x] XP breakdown shown → `test_sheet_display.py::test_xp_breakdown_shown`
- [x] Budget shown → `test_sheet_display.py::test_xp_budget_includes_earned_and_disadvantages`
- [x] Overspend in red → `test_sheet_advanced.py::test_xp_overspend_red`
- [x] Disadvantages green → `test_sheet_advanced.py::test_disadvantages_green`
- [x] New category labels (School Knacks, Attack / Parry, HRR) and ordering → `test_sheet_display.py::test_xp_summary_new_labels_and_ordering`
- [x] Expansion panel collapsed by default → `test_sheet_display.py::test_xp_summary_collapsed_by_default`
- [x] Click to expand, switch sections, click same to collapse → `test_sheet_display.py::test_xp_summary_expand_switch_collapse`
- [x] Rings breakdown shows free school-ring 2->3 raise as 0 XP row → `test_sheet_display.py::test_xp_summary_rings_shows_free_school_ring_raise`
- [x] HRR always shows Wasp Campaign reminder → `test_sheet_display.py::test_xp_summary_hrr_always_shows_wasp_note`
- [x] Empty categories are not clickable → `test_sheet_display.py::test_xp_summary_empty_categories_not_clickable`
- [x] Disadvantages box on bottom row, expandable → `test_sheet_display.py::test_xp_summary_disadvantages_on_bottom_row`
- [x] Grand total equals sum of category totals → `test_sheet_display.py::test_xp_summary_grand_total_matches_categories`

## Character Sheet — Version History

- [x] Collapsed by default → `test_publish_revert.py::test_version_history_collapsed_by_default`
- [x] Click expands → `test_publish_revert.py::test_version_history_collapsed_by_default`
- [x] Version details shown → `test_sheet_display.py::test_version_entry_shows_details`
- [x] Summary editable via API → `test_sheet_advanced.py::test_version_summary_inline_edit`
- [x] Summary preserved on reload → `test_sheet_advanced.py::test_version_edit_escape_cancels`
- [x] Revert not shown on latest → `test_sheet_display.py::test_revert_not_shown_on_latest`
- [x] Revert modal with reason → `test_publish_revert.py::test_revert_with_reason`
- [x] Revert reloads with old data → `test_publish_revert.py::test_revert_with_reason`
- [x] Show changes button hidden on first version → `test_version_diff.py::test_show_changes_button_hidden_on_first_version`
- [x] Show changes loads diff partial via HTMX → `test_version_diff.py::test_show_changes_loads_diff_partial`
- [x] Diff entries grouped by category headers → `test_version_diff.py::test_show_changes_groups_by_category`
- [x] Sections are metadata: never appear in the version diff drill-down → `test_version_diff.py::test_sections_are_metadata_and_omitted_from_version_diff`
- [x] Section edits on a published character do NOT flip it to Draft → `test_version_diff.py::test_section_edit_does_not_flip_character_to_draft`
- [x] Toggle collapses on second click → `test_version_diff.py::test_show_changes_collapses_on_second_click`
- [x] Diff endpoint 403 for non-editor → `test_version_diff.py::test_diff_endpoint_returns_403_for_non_editor`
- [x] Diff endpoint 404 for first version → `test_version_diff.py::test_diff_endpoint_returns_404_for_first_version`
- [x] Draft-changes preview block hidden when no unpublished changes → `test_version_diff.py::test_draft_diff_hidden_when_no_unpublished_changes`
- [x] Draft-changes preview block visible with categories after editing → `test_version_diff.py::test_draft_diff_visible_after_editing_without_apply`
- [x] Draft-changes preview block has distinct (blue) styling → `test_version_diff.py::test_draft_diff_has_distinct_visual_styling`

## Roll History

- [x] Roll History button visible to owner (blue, top-right) → `test_roll_history_clicktest.py::test_roll_history_button_visible_for_editor`
- [x] Roll History button hidden for anonymous viewer → `test_roll_history_clicktest.py::test_roll_history_button_hidden_for_anonymous`
- [x] Roll History button hidden for non-editor logged-in user → `test_roll_history_clicktest.py::test_roll_history_button_hidden_for_non_editor`
- [x] Delete button removed from View Sheet top-right → `test_roll_history_clicktest.py::test_delete_button_moved_off_top_bar`
- [x] Delete button rendered red, floated right on Version History header row → `test_roll_history_clicktest.py::test_delete_button_in_version_history_row`
- [x] Delete still works from new location → `test_roll_history_clicktest.py::test_delete_button_works_from_version_history`
- [x] Owner roll is recorded server-side → `test_roll_history_clicktest.py::test_owner_roll_persists`
- [x] Admin/GM rolling on someone else's sheet is NOT recorded (even if also an editor) → `test_roll_history_clicktest.py::test_gm_roll_does_not_persist`
- [x] Anonymous viewer's roll attempt is NOT recorded → `test_roll_history_clicktest.py::test_anonymous_roll_does_not_persist`
- [ ] Non-owner editor's roll IS recorded with is_owner_roll=false → `test_roll_history_clicktest.py::test_non_owner_editor_roll_tagged` *(skipped: clicktest editor-grant plumbing TODO; Python unit covers the same behavior)*
- [x] Discretionary bonus toggle updates the saved row in place → `test_roll_history_clicktest.py::test_discretionary_bonus_updates_row`
- [x] /roll-history page renders empty state when no rolls → `test_roll_history_clicktest.py::test_roll_history_page_renders_empty_state`
- [x] /roll-history page groups rolls by local date → `test_roll_history_clicktest.py::test_roll_history_page_renders_rolls`
- [x] Time column uses "h:mmam/pm" local format → `test_roll_history_clicktest.py::test_local_time_format`
- [x] TN column populated for attack rolls → `test_roll_history_clicktest.py::test_tn_column_shown_for_attack_roll`
- [x] TN column blank for skill rolls (no known TN) → `test_roll_history_clicktest.py::test_tn_column_blank_for_skill_roll`
- [x] Type column shows tooltip/explainer with underlying mechanic's rules text → `test_roll_history_clicktest.py::test_explainer_tooltip_renders`
- [x] Show-hidden toggle defaults OFF; hidden rolls appear faded when ON → `test_roll_history_clicktest.py::test_show_hidden_toggle_default_off`
- [x] Hide-and-unhide flow toggles is_hidden round-trip → `test_roll_history_clicktest.py::test_hide_unhide_flow`
- [x] Annotation autosaves and persists across reload → `test_roll_history_clicktest.py::test_annotation_autosave`
- [x] Readonly modal opens from the View button → `test_roll_history_clicktest.py::test_readonly_modal_opens`
- [x] Readonly modal only exposes Close + Copy as image → `test_roll_history_clicktest.py::test_readonly_modal_only_close_and_copy`
- [x] Readonly modal Copy-as-image pre-render completes → `test_roll_history_clicktest.py::test_readonly_modal_copy_image_status_reaches_ready`
- [x] Readonly modal shows TN line for attack rolls → `test_roll_history_clicktest.py::test_readonly_modal_shows_tn_for_attack`
- [x] Readonly modal hides TN line for skill rolls → `test_roll_history_clicktest.py::test_readonly_modal_hides_tn_for_skill`
- [x] Readonly modal initiative variant renders action dice → `test_roll_history_clicktest.py::test_readonly_modal_initiative_renders_action_dice`
- [x] Readonly modal explainer panel renders the underlying-mechanic rules text → `test_roll_history_clicktest.py::test_readonly_modal_explainer_panel`
- [x] Result chip is gold for a TN hit, muted for a miss, plain for no-TN rolls → `test_roll_history_clicktest.py::test_result_chip_reflects_pass_fail`
- [x] Rows stack into cards at phone width with no horizontal overflow → `test_roll_history_clicktest.py::test_roll_history_no_horizontal_overflow_on_mobile`
- [x] Clicking a roll row opens the read-only results modal (no separate View button) → `test_roll_history_clicktest.py::test_row_click_opens_modal`
- [x] Clicking the note input focuses it and does NOT open the modal → `test_roll_history_clicktest.py::test_clicking_note_input_does_not_open_modal`
- [x] Impaired tag has its own tooltip naming the character and the 10s-reroll restriction → `test_roll_history_clicktest.py::test_impaired_tag_tooltip`
- [x] Lucky badge renders next to the roll type when payload.lucky is present → `test_roll_history_clicktest.py::test_roll_history_shows_lucky_badge`
- [x] Result column shows both totals (original + reroll) when kept='original'; reroll is styled muted/strikethrough → `test_roll_history_clicktest.py::test_roll_history_shows_both_totals_kept_original`
- [x] Result column shows both totals when kept='reroll'; original is styled muted/strikethrough → `test_roll_history_clicktest.py::test_roll_history_shows_both_totals_kept_reroll`
- [x] Readonly modal renders the Lucky pair section with a "kept" chip on the surviving half → `test_roll_history_clicktest.py::test_readonly_modal_shows_lucky_pair`

## Character Sheet — View as Non-Editor

- [x] Edit hidden → `test_permissions.py::test_edit_delete_hidden_for_nonadmin`
- [x] Delete hidden → `test_permissions.py::test_edit_delete_hidden_for_nonadmin`
- [x] Version history hidden → `test_permissions.py::test_version_history_hidden_for_nonadmin`
- [x] Tracking +/- buttons hidden for non-editors → `test_permissions.py::test_tracking_buttons_hidden_for_nonadmin`
- [x] /track endpoint forbidden for non-editors → `test_permissions.py::test_track_endpoint_forbidden_for_nonadmin`
- [x] Data visible → `test_permissions.py::test_character_visible_to_nonadmin`

---

## Pytest Marks

Tests are tagged with `pytest.mark.<mark>` so you can run a subset by feature area:
```bash
python3 -m pytest tests/e2e/ -m tracking --browser chromium
python3 -m pytest tests/e2e/ -m "skills or rings" --browser chromium
```

| Mark | Sections covered | Test files |
|------|-----------------|------------|
| `navigation` | Navigation | `test_smoke.py`, `test_navigation.py` |
| `homepage` | Homepage | `test_banners.py` |
| `profile` | Profile | `test_profile_e2e.py` |
| `school` | School Selection | `test_school_selection.py` |
| `school_rings` | School ring dropdown/interactions | `test_school_rings.py` |
| `rings` | Rings +/- | `test_live_xp.py`, `test_editor_controls.py` |
| `knacks` | Knacks +/- | `test_live_xp.py`, `test_editor_controls.py` |
| `combat_skills` | Attack/Parry | `test_combat_skills.py`, `test_live_xp.py`, `test_editor_controls.py` |
| `skills` | Skills +/- | `test_live_xp.py`, `test_editor_controls.py` |
| `honor_rank_recognition` | Honor/Rank/Recognition controls | `test_live_xp.py`, `test_editor_controls.py`, `test_gm_awards.py` |
| `gm_awards` | GM-awarded Rank/Recognition bonuses (modal, history, lock) | `test_gm_awards.py` |
| `name_generator` | Random name generator, name explanation modal, and sheet tooltip | `test_name_generator.py`, `test_name_explanation.py` |
| `responsive` | Responsive design sanity (overflow, hamburger, label widths) | `test_responsive.py` |
| `advantages` | Advantage/disadvantage checkboxes | `test_live_xp.py`, `test_editor_controls.py` |
| `exclusive_pairs` | Mutually exclusive pairs | `test_exclusive_pairs.py` |
| `advantage_details` | Detail fields (text, skills, dropdowns) | `test_advantage_details.py` |
| `autosave` | Auto-save, save status, concurrent editors | `test_edit_character.py`, `test_autosave_retry.py`, `test_editor_conflict.py` |
| `apply_changes` | Apply Changes modal | `test_create_character.py`, `test_publish_revert.py`, `test_apply_modal.py` |
| `permissions` | Edit/delete visibility, non-editor | `test_permissions.py` |
| `banners` | Draft status banners | `test_banners.py` |
| `keepalive` | Fly Keep-alive Pinger | `test_keepalive.py` |
| `roll_stats` | Roll statistics (average badges, statistics modal) and the /probabilities page | `test_roll_stats.py`, `test_probabilities.py` |
| `telemetry` | Client diagnostics: error reports, dead-tab detection, memory samples, new-version banner | `test_telemetry.py` |
| `combat` | GM combat tracker, generated NPCs, public combat page, combat rolls view | `test_combat.py` |
| `archery` | Archery attacks: the Attack row's Archery Attack choice, the attack modal's archery mode, arrow damage and serious wounds | `test_archery.py` |
| `server_rolls` | Rolls the server makes for the sheet: server dice, error + Retry, simulate mode | `test_server_rolls.py` |
| `pcp` | Player Character Points (confirm modal, reroll/free-raise/reroll-10s, void refresh, XP category, undo, read-only) | `test_pcp.py` |
| `status_display` | Status section on sheet | `test_sheet_display.py`, `test_sheet_advanced.py` |
| `tracking` | Wounds, void points, per-adventure, concurrent writers | `test_tracking.py`, `test_tracking_advanced.py`, `test_tracking_concurrency.py`, `test_light_wounds.py`, `test_sheet_advanced.py` |
| `skill_rolls` | Skill roll display with bonuses | `test_sheet_display.py`, `test_skill_rolls_display.py` |
| `xp_summary` | XP breakdown on sheet | `test_sheet_display.py`, `test_sheet_advanced.py` |
| `version_history` | Version list, revert, inline edit | `test_publish_revert.py`, `test_sheet_display.py`, `test_sheet_advanced.py` |
| `groups` | Gaming groups, party effects, admin manage groups | `test_groups.py` |
| `rolls` | Click-to-roll dice, attack modal, wound check, iaijutsu, school abilities | `test_rolls.py`, `test_attack_modal.py`, `test_wound_check.py`, `test_iaijutsu_duel.py`, `test_sheet_js_errors.py`, `test_void_spending.py`, `test_school_abilities.py` |
| `sections` | Rich-text freeform sections | `test_sections.py` |
| `roll_history` | Roll persistence, Roll History page, readonly modal, hide/unhide, annotation autosave | `test_roll_history_clicktest.py` |
| `professions` | Wave Man profession selection, ability steppers, and its roll effects | `test_professions.py` |

Marks are defined in `pytest.ini`. When adding a new test file, tag it with `pytestmark` at module level and add it to this table.

## Responsive Design Sanity Checks

- [x] Sheet page no horizontal overflow at phone width → `test_responsive.py::test_sheet_no_horizontal_overflow`
- [x] Edit page no horizontal overflow at phone width → `test_responsive.py::test_edit_no_horizontal_overflow`
- [x] Edit page Basics section visually contains its inputs/selects/buttons at 320-375 px → `test_responsive.py::test_edit_basics_section_contains_its_controls`
- [x] Edit page advantage row chevron expands rules text on phone → `test_responsive.py::test_edit_advantage_chevron_expands_rules_text_on_phone`
- [x] Wave Man ability steppers (ten rows of control + rules text) fit a phone with no overflow → `test_responsive.py::test_profession_abilities_fit_a_phone`
- [x] No ability row collapses to zero width at phone size → `test_responsive.py::test_profession_ability_rows_are_not_zero_width`
- [x] The sheet's profession panel fits a phone with no overflow → `test_responsive.py::test_profession_panel_fits_a_phone_on_the_sheet`
- [x] Edit page advantage chevron does not toggle the checkbox → `test_responsive.py::test_edit_advantage_chevron_does_not_toggle_checkbox`
- [x] Edit page disadvantage row chevron expands rules text on phone → `test_responsive.py::test_edit_disadvantage_chevron_expands_rules_text_on_phone`
- [x] Edit page campaign-advantage row chevron expands rules text on phone → `test_responsive.py::test_edit_campaign_advantage_chevron_expands_rules_text_on_phone`
- [x] Edit page skill row uses 2-info-cols + chevron grid layout on phone → `test_responsive.py::test_edit_skill_row_mobile_layout`
- [x] Edit page skill row name + pips + chevron pin to top of row when roll text is tall on phone → `test_responsive.py::test_edit_skill_row_mobile_long_roll_pins_name_ctrls_top`
- [x] Edit page skill row stays single-line flex on desktop → `test_responsive.py::test_edit_skill_row_desktop_layout_unchanged`
- [x] Edit page chevrons hidden on desktop (advantage + skill) → `test_responsive.py::test_edit_chevron_hidden_on_desktop`
- [x] Homepage no horizontal overflow at phone width → `test_responsive.py::test_homepage_no_horizontal_overflow`
- [x] Hamburger visible on phone, nav items hidden → `test_responsive.py::test_hamburger_visible_on_phone`
- [x] Hamburger toggle shows/hides nav items → `test_responsive.py::test_hamburger_toggle_shows_nav`
- [x] Nav dropdown stays hidden on mobile during pre-Alpine FOUC window → `test_responsive.py::test_nav_dropdown_hidden_on_mobile_before_alpine_init`
- [x] Nav dropdown stays visible on desktop pre-Alpine (no regression) → `test_responsive.py::test_nav_dropdown_visible_on_desktop_before_alpine_init`
- [x] Nav visible without hamburger on desktop → `test_responsive.py::test_nav_visible_without_hamburger_on_desktop`
- [x] No zero-width truncated labels on editor → `test_responsive.py::test_no_zero_width_labels_on_editor`
- [x] No zero-width truncated labels on sheet → `test_responsive.py::test_no_zero_width_labels_on_sheet`
- [x] Dan badge text stays horizontally centered when wrapped at phone width → `test_responsive.py::test_dan_badge_text_centered`
- [x] Skill tap on touch opens menu with View rules text option that opens rules modal showing the canonical upstream rules text → `test_mobile_rules_text.py::test_skill_tap_opens_menu_with_view_rules_text`
- [x] Attack tap on touch opens the Melee / Archery choice menu with the View rules text row → `test_mobile_rules_text.py::test_attack_tap_opens_menu_with_roll_and_view_rules`
- [x] Parry menu on touch includes appended View rules text row → `test_mobile_rules_text.py::test_parry_menu_includes_view_rules_text_on_touch`
- [x] Advantage tap toggles inline tooltip via tap-to-toggle (no menu) → `test_mobile_rules_text.py::test_advantage_tap_shows_inline_tooltip`
- [x] No "?" indicator on touch tooltip-trigger ::after pseudo → `test_mobile_rules_text.py::test_no_question_mark_after_pseudo_element`
- [x] Skill row with many roll modifiers stacks roll text below name+pips on phone → `test_responsive.py::test_skill_row_stacks_long_modifiers_on_phone`
- [x] Skill rows stay single-line three-column at desktop width regardless of modifiers → `test_responsive.py::test_skill_row_stays_three_column_on_desktop`

---

## Google Sheets Export

- [ ] Export to Sheets button visible to logged-in users on character sheet
- [ ] Export to Sheets button hidden for anonymous visitors
- [ ] Export button present alongside Edit/Delete for editors
- [ ] Success banner displays with link after export (requires mocked Google API)
- [ ] Error banner displays on export failure (requires mocked Google API)

---

## Character Import (mark: `import`)

Clicktests in `tests/e2e/test_import.py` cover the interactive surface.
Gemini is stubbed via `IMPORT_USE_TEST_STUB=1` (set in
`tests/e2e/conftest.py`); the stub dispatches on document-content
markers so the same fixtures drive both happy and rejection paths.

Entry points & nav:

- [x] Nav "New Character" dropdown opens on click -> `test_import.py::test_new_character_dropdown_opens_on_click`
- [x] Dropdown "Create a character" posts to /characters (pre-import
      flow) -> `test_import.py::test_dropdown_create_option_posts_to_characters`
- [x] Dropdown "Import a character" option navigates to /import -> `test_import.py::test_dropdown_import_option_navigates_to_import`
- [x] Dropdown closes on click-outside -> `test_import.py::test_dropdown_closes_on_click_outside`

Import form (`/import`):

- [x] Upload-file tab is selected by default -> `test_import.py::test_import_form_defaults_to_file_tab`
- [x] Tabs switch between file and URL panels -> `test_import.py::test_import_form_tabs_switch_visible_panel`
- [x] Submit with no file and no URL shows the inline error banner -> `test_import.py::test_submit_with_no_source_shows_inline_error`
- [x] Happy-path file import ends on the edit page -> `test_import.py::test_happy_file_import_ends_on_edit_page_with_banner`
- [x] Oversize file shows the 1 MB error banner -> `test_import.py::test_oversize_file_shows_size_error`
- [x] Unsupported-format file shows the format-error banner -> `test_import.py::test_unsupported_format_shows_format_error`

Progress page (`/import/progress/{id}`):

- [x] Happy path redirects to /characters/{id}/edit on success -> `test_import.py::test_progress_page_shows_stage_text_before_redirecting`
- [x] Error banner surfaces after a multi-character rejection -> `test_import.py::test_multi_character_fixture_shows_split_error`
- [x] Not-a-character-sheet rejection surfaces -> `test_import.py::test_not_a_character_sheet_fixture_shows_not_a_sheet_error`
- [ ] Progress page rejects jobs that belong to a different user
      (covered by unit suite
      `test_import_routes.py::test_progress_page_rejects_other_users_jobs`;
      awkward in Playwright because the shared browser context uses
      one auth header throughout a session)

Edit-page affordances:

- [x] Import Notes banner appears on drafts created by the importer -> `test_import.py::test_happy_file_import_ends_on_edit_page_with_banner`
- [x] Import Notes banner disappears after Apply Changes -> `test_import.py::test_edit_page_banner_disappears_after_apply_changes`
- [ ] Non-imported drafts do NOT show the banner (covered by unit
      suite: `test_import_routes.py::test_edit_page_no_import_banner_for_non_imported_characters`)

Kill switch & rate limit (covered by unit suite only):

- [ ] GET /import with `IMPORT_ENABLED=false` shows the 503 banner
      (unit: `test_import_routes.py::test_get_import_kill_switch_shows_503`;
      clicktest would need to restart the shared live server with
      a different env var, which the current harness doesn't support)
- [ ] Navbar "New Character" collapses to a single submit button when
      `IMPORT_ENABLED=false` OR unset (fail-closed default)
      (unit: `test_routes.py::TestImportKillSwitchNavBar`; same env-var
      restart limitation prevents a clicktest)
- [x] Navbar "New Character" shows dropdown with Import option when
      `IMPORT_ENABLED=true` -> `test_create_character.py::test_new_character_dropdown_shows_import_option_when_enabled`
      (the clicktest harness sets `IMPORT_ENABLED=true` on the live server)
- [ ] Rate-limit hit shows the banner
      (unit: `test_import_routes.py::test_post_rate_limit_blocks_before_job_creation`)

Responsive sanity:

- [x] /import - no horizontal overflow at phone width -> `test_import.py::test_import_page_no_horizontal_overflow_at_phone_width`
- [x] /import/progress/{id} - no horizontal overflow at phone width -> `test_import.py::test_progress_page_no_horizontal_overflow_at_phone_width`

JS-error sanity:

- [x] No JS errors on /import -> `test_import.py::test_no_js_errors_on_import_page`
- [x] No JS errors on /import/progress/{id} -> `test_import.py::test_no_js_errors_on_progress_page`

---

## Character Art

- [x] "Upload new art" button visible on edit page for users with edit access ->
      `test_character_art_upload.py::test_character_art_menu_visible_on_edit_page`
- [-] "Upload new art" button hidden for users without edit access
      (non-editors get a 403 on the edit page, proven by
      `test_art_routes.py::TestLandingPage::test_403_when_not_editor`;
      the button can never render because the page never renders)
- [x] Upload rejects non-image file with clear error banner ->
      `test_character_art_upload.py::test_upload_rejects_non_image_file`
- [-] Upload rejects oversized file (> 5 MB) with clear error banner
      (committing a > 5 MB fixture would bloat the repo; server-side 413
      verified by `test_art_routes.py::TestUploadEndpoint::test_oversized_upload_rejected_413`,
      banner wording shares the code path with the non-image-file clicktest)
- [x] Upload rejects image outside allowed aspect ratio with clear error banner ->
      `test_character_art_upload.py::test_upload_rejects_wrong_aspect_ratio`
- [x] Upload of valid PNG redirects to crop page ->
      `test_character_art_upload.py::test_upload_and_save_crop_end_to_end`
- [-] Upload of valid JPG redirects to crop page
      (format variant of the PNG path; server-side decode proven by
      `test_art_routes.py::TestUploadEndpoint::test_valid_upload_redirects_to_crop[jpg-_jpeg_bytes]`)
- [-] Upload of valid WEBP redirects to crop page
      (same: `test_valid_upload_redirects_to_crop[webp-_webp_bytes]`)
- [x] Crop page seeds the crop box from detected face bbox ->
      `test_character_art_upload.py::test_upload_and_save_crop_end_to_end`
      (the `wait_for_function` on `input[name=w]` > 0 confirms Cropper
      seeded its box from the detected bbox emitted by `detect_face`)
- [-] Crop page falls back to centered-square when no face detected
      (fully covered by `test_art_face_detect.py::TestEndToEndNoFaceFixture`
      at the detector layer; same Cropper-init path)
- [-] Crop page enforces locked aspect ratio during drag
      (library concern: we'd be testing Cropper.js, not our code)
- [x] Save-crop writes full + headshot, redirects back to edit page with success banner ->
      `test_character_art_upload.py::test_upload_and_save_crop_end_to_end`
- [x] Replacing existing art: "Upload new art" navigates straight to the art
      page (no confirm modal; the art page explains retention + recovery) ->
      `test_character_art_upload.py::test_upload_new_art_goes_straight_to_art_page_when_art_exists`
- [x] Delete-art confirm modal removes art and reverts to placeholder ->
      `test_character_art_upload.py::test_delete_art_dropdown_entry_appears_when_art_exists`
      (covers dropdown entry visibility + successful deletion + banner;
      the 2-click Alpine confirm itself is timing-flaky in Playwright and
      is unit-tested via `test_art_routes.py::TestDeleteEndpoint`)
- [x] "Your current art is safe" retention note hidden with no art, shown on the
      art page once art exists ->
      `test_character_art_upload.py::test_retention_note_shows_once_art_exists`
      (also shown on the generate wizard step 1 when art exists, unit-verified
      via `test_art_routes.py` landing tests)
- [x] "Previous versions" panel lists archived versions and Restore rolls one
      back (edit page shows the restored banner) ->
      `test_character_art_upload.py::test_previous_versions_panel_and_restore`
      (the 2-click Alpine restore confirm is timing-flaky in Playwright and is
      unit-tested via `test_art_routes.py::TestRestore`)
- [x] Character list page shows headshot for characters that have art ->
      `test_character_art_display.py::test_list_page_shows_headshot_for_character_with_art`
- [x] Character list page shows placeholder for characters without art ->
      `test_character_art_display.py::test_list_page_shows_headshot_for_character_with_art`
      (same test: two characters rendered, one with img and one with placeholder)
- [x] Character list page does not overflow horizontally at 375 px viewport ->
      `test_responsive.py::test_homepage_headshot_placeholder_fits_card_at_phone_width`
      + `test_homepage_no_horizontal_overflow`
- [x] View Sheet floats full art to the right of the school section at >= lg breakpoint ->
      `test_character_art_display.py::test_sheet_page_shows_art_grid_when_character_has_art`
- [x] View Sheet art column height matches the School+Rings left-column stack ->
      `test_character_art_display.py::test_sheet_art_height_matches_left_column`
- [x] Clicking the sheet art opens a lightbox with the uncropped full image ->
      `test_character_art_display.py::test_sheet_art_click_opens_full_image_modal`
- [x] Lightbox closes on backdrop click, X button, and Escape ->
      `test_character_art_display.py::test_sheet_art_modal_closes_on_backdrop_and_escape`
- [x] View Sheet stacks full art and school section below lg breakpoint ->
      `test_responsive.py::test_sheet_no_horizontal_overflow_across_widths`
      (covers 375 / 768 / 1280 px)
- [x] View Sheet omits art block for characters without art (no empty column) ->
      `test_character_art_display.py::test_sheet_page_hides_art_grid_when_character_has_no_art`
- [x] "Generate with AI" button opens step 1 (gender) ->
      `test_character_art_generate.py::test_generate_wizard_step1_opens_from_dropdown`
- [x] Step 1 -> step 2 carries gender forward; pronouns are correct ->
      `test_character_art_generate.py::test_wizard_carries_gender_forward_with_correct_pronoun`
- [x] Step 2 age checkbox cannot be unchecked ->
      `test_character_art_generate.py::test_age_checkbox_cannot_be_unchecked`
- [x] Step 2 optional rows disable their text input until the checkbox is checked ->
      `test_character_art_generate.py::test_optional_rows_disable_text_input_until_checkbox_checked`
- [x] Step 2 "Create Prompt" assembles the prompt and advances to step 3 ->
      `test_character_art_generate.py::test_create_prompt_advances_to_step3_with_textarea`
- [x] Step 3 textarea is editable before "Generate Art" is clicked ->
      `test_character_art_generate.py::test_create_prompt_advances_to_step3_with_textarea`
      (asserts textarea.is_disabled() is False)
- [-] Step 3 textarea locks while generation is in flight; unlocks on success or failure
      (the locked-while-generating state is transient and hard to reliably
      catch in Playwright - the stub returns bytes within milliseconds. The
      unlocked-on-completion state IS exercised by
      `test_generation_happy_path_in_place_crop_and_save`; Alpine's
      `:disabled="state === 'generating'"` binding is the only code path
      and it's unit-tested via `TestReviewTemplateHasCropper`)
- [x] Successful generation shows the generated art + Cropper on the SAME review page ->
      `test_character_art_generate.py::test_generation_happy_path_in_place_crop_and_save`
- [x] Re-generation after a successful first generation: edited prompt produces a new image, img.src cache-busts, old Cropper is destroyed (regression: stale image after second Generate click) ->
      `test_character_art_generate.py::test_re_generation_after_prompt_edit_loads_new_image`
- [x] Download Screenshot button: saves the generated image locally with a per-character filename so the player can iterate on prompts before committing one as the headshot. Save Headshot remains visible after download ->
      `test_character_art_generate.py::test_download_screenshot_button_serves_the_generated_image`
- [-] Failed generation shows the error + re-enables textarea for retry
      (route-level failure paths are covered by
      `test_art_routes.py::TestGenerateStatusEndpoint::test_failed_payload_includes_error_code_and_message`;
      driving a failure in the clicktest env would require toggling the
      rate-limit per-test, which is process-wide state on the uvicorn
      subprocess. Left as a Phase 11 follow-up if we ever flip on a
      per-request failure injector)
- [-] Generation stub returns the expected canned image based on prompt keyword (smoke check)
      (the stub itself is exhaustively unit-tested at
      `test_art_generate.py::TestStubMode` - 5 cases including distinct
      content per keyword and no-HTTP-in-stub-mode)
- [-] Per-user rate limit blocks the 26th generation in 24 h with a clear banner
      (route-level 429 proven by `test_art_routes.py::TestGenerateSubmit::test_429_when_rate_limit_hit`;
      driving 26 generations in a clicktest would take minutes and the
      rate-limit counter is process-wide state)
- [x] ART_GEN_ENABLED=false disables the "Generate with AI" button with a disabled-state tooltip ->
      `test_character_art_generate.py::test_generate_entry_enabled_when_art_gen_enabled`
      (verifies the live link branch; the disabled branch is unit-tested at
      `test_art_routes.py::TestEditPageGenerateLink::test_generate_with_ai_shows_disabled_when_switch_off`)
- [-] Deleting the character also removes its S3 art keys (checked via orphan cleanup)
      (S3 key lifecycle isn't browser-visible; fully covered by
      `test_art_backup.py::TestCharacterDeleteRemovesArt` +
      `TestCleanupOrphans` cases at the unit layer)

---

## Read-only Roll Mode (sheet.html for viewers)

Rolls work for viewers without edit access, but nothing persists. A red
banner renders inside every roll-result panel for non-editors. Phase 1
builds the infrastructure; Phases 2-7 un-gate each roll category.

- [x] Editor sees no banner in the DOM at all ->
      `test_readonly_rolls.py::test_editor_sees_no_banner_anywhere`
- [x] Anonymous visitor: banner partial rendered per roll-result panel,
      all copies hidden (inside x-show/x-cloak'd modal bodies) ->
      `test_readonly_rolls.py::test_anon_sees_banner_hidden_in_dom`
- [x] Anonymous banner carries a login link with return_to pointing at
      the current sheet, plus "not logged in" copy ->
      `test_readonly_rolls.py::test_anon_banner_carries_login_link`
- [x] Logged-in non-editor: banner renders with "don't have edit access"
      copy and NO login link inside the banner ->
      `test_readonly_rolls.py::test_non_editor_sees_banner_hidden_in_dom`

### Phase 2 - action dice

- [x] Anon rolls initiative on a sheet with no persisted action dice:
      the dice modal animates and closes, but the action-dice-section
      stays hidden; the bridge's actionDice array remains empty ->
      `test_readonly_rolls.py::test_anon_init_roll_does_not_change_action_dice_display`
- [x] Anon rolls initiative on a sheet where the editor previously
      rolled initiative: those persisted dice stay visible exactly
      as they were; the non-editor's roll cannot replace or clear
      them ->
      `test_readonly_rolls.py::test_anon_init_roll_preserves_editor_action_dice`
- [x] Action-dice section's Clear button is hidden for non-editors
      (sheet-state mutator with no roll component); editor regression:
      Clear button still rendered for the owner ->
      `test_readonly_rolls.py::test_action_dice_clear_button_editor_only`
- [x] Non-editor opens the per-die action menu on a seeded action
      die: 'Mark as spent' / 'Mark as unspent' buttons are absent
      (pure-bookkeeping mutators, editor-only). Other roll-action
      options (Roll Attack, Parry, etc.) still render. Editor
      regression: Mark as spent IS present for the owner ->
      `test_readonly_rolls.py::test_non_editor_action_die_menu_lacks_mark_spent_buttons`
- [x] Non-editor picks 'Roll Attack' from a per-die menu: the attack
      modal opens, but the bridge's actionDice array stays untouched
      - the die that 'paid' for the attack does not get marked spent ->
      `test_readonly_rolls.py::test_non_editor_action_die_menu_action_does_not_spend_die`
- [x] Server regression: /track 403s on action_dice field specifically
      for a non-editor (backend last line of defense) ->
      `tests/test_routes.py::TestTrackState::test_track_rejects_non_editor_action_dice`

### Phase 3 - void points

- [x] Non-editor selects 2 VP on an attack roll. The roll executes
      with the +10 reflected (modal-local computation preserved) but
      the bridge's voidPoints stays at the persisted value -
      simulation works, costs don't apply ->
      `test_readonly_rolls.py::test_non_editor_spends_vp_on_attack_does_not_change_vp`
- [x] Tracking-section Serious Wounds, Void Points, and Temp Void +/-
      buttons absent from non-editor DOM (sheet-state mutations are
      editor-only); the labels and counts still render. Editor
      regression: all six counter buttons render ->
      `test_readonly_rolls.py::test_non_editor_sw_vp_temp_vp_buttons_hidden`
- [x] Mirumoto Bushi auto-grants 1 temp VP after every parry. For a
      non-editor: the parry walks through but the auto-grant is
      gated on canEdit, so tempVoidPoints stays at the persisted
      value ->
      `test_readonly_rolls.py::test_non_editor_mirumoto_parry_does_not_grant_temp_vp`
- [x] Akodo 4th Dan 'spend VP for free raise after seeing the WC':
      non-editor seeing this option sees the +5 applied to
      wcRollTotal but bridge voidPoints stays put ->
      `test_readonly_rolls.py::test_non_editor_akodo_wc_vp_raise_does_not_change_vp`
- [x] Skill roll via the generic dice-roller modal with NO VP spent:
      banner partial is in the DOM (non-editor) but x-show'd off, so
      no warning clutters a roll where nothing was 'spent' ->
      `test_readonly_rolls.py::test_non_editor_skill_roll_no_vp_no_banner`
- [x] Skill roll with 'Spend 1 void point' chosen from the roll menu:
      banner is visible inside the dice-roller modal so the non-editor
      knows the spend isn't real. Reactive to post-roll spends too
      (raises / conviction / priest pool) via the
      `_resourcesSpentForBanner` getter ->
      `test_readonly_rolls.py::test_non_editor_skill_roll_with_vp_shows_banner`

### Phase 4 - wound checks + wounds

- [x] Non-editor with LW>0 walks through the WC modal, rolls, picks
      Take Serious. The displayed lightWounds and seriousWounds stay
      anchored at the persisted server values throughout - the modal
      is informational only for non-editors. Banner visible inside
      the WC modal ->
      `test_readonly_rolls.py::test_non_editor_rolls_wc_does_not_change_displayed_counts`
- [x] Non-editor on a 0-LW character clicks LW + and enters '43'.
      The WC modal opens with TN=43 (`wcLightWounds` reflects the
      entered amount via event detail), but the sheet's displayed
      lightWounds stays at 0 - no mutation of the bridge state ->
      `test_readonly_rolls.py::test_non_editor_lw_plus_does_not_change_displayed_lw`
- [x] LW - button stays in the DOM for non-editors but is disabled
      regardless of LW count (so layout doesn't shift between
      viewer / editor); editors see it enabled when LW > 0 ->
      `test_readonly_rolls.py::test_non_editor_lw_minus_button_disabled`

### Phase 5 - per-adventure consumables

- [x] Lucky 'Mark as used' / 'Undo' toggle buttons absent from
      non-editor DOM; state label ('Lucky: unused') still rendered.
      Editor regression: button is present for the owner ->
      `test_readonly_rolls.py::test_non_editor_lucky_mark_used_button_hidden`
- [x] Per-adventure counter +/- buttons and per-day Reset buttons
      absent from non-editor DOM; remaining-count text still rendered.
      Uses courtier school to trigger the worldliness counter at
      default rank-1 ->
      `test_readonly_rolls.py::test_non_editor_per_adventure_counter_buttons_hidden`
- [x] School-specific banked-bonus 'Mark spent' button absent from
      non-editor page source even when the school grants the ability
      (3rd Dan akodo_bushi). Editor regression: 'Mark spent' is in
      the rendered HTML for the owner. Representative for all six
      banked-bonus blocks (Akodo / Bayushi / Hiruma / Hida /
      Isawa-Shinjo / Matsu) since they share the Jinja gate ->
      `test_readonly_rolls.py::test_non_editor_banked_bonus_mark_spent_button_hidden`
- [x] Reset Per-Adventure Abilities button absent from non-editor DOM
      (Principle 6: hide no-op controls) ->
      `test_readonly_rolls.py::test_reset_per_adventure_button_hidden_for_non_editor`
- [x] Mantis Wave-Treader Posture section absent from non-editor DOM
      when no posture has been declared yet (would be a 'Posture'
      header floating above whitespace). Editors still see it ->
      `test_readonly_rolls.py::test_non_editor_mantis_posture_section_hidden_with_no_history`
- [x] Mantis Wave-Treader Posture section reappears for non-editors
      once history is recorded; current-posture line visible, buttons
      still hidden ->
      `test_readonly_rolls.py::test_non_editor_mantis_posture_section_shown_with_history`

### Phase 6 - priest precepts pool (own priest)

- [x] Non-editor priest viewer clicks Generate dice pool: pool populates
      locally, refresh restores an empty server-side pool. In-modal
      self-swap shares the same save shim so it is transitively covered ->
      `test_readonly_rolls.py::test_non_editor_generates_priest_pool_no_persist`

### Phase 7 - gaming-group interactions (cross-character)

- [x] Non-editor viewer of an ally character spends a party Priest
      5th Dan's conviction on an attack. Local Alpine state reflects
      the spend; the save shim short-circuits the POST; after refresh
      the priest's `conviction_used` is still 0. Banner visible in
      the attack modal ->
      `test_readonly_rolls.py::test_non_editor_ally_conviction_no_persist`
- [x] Server-side tightened auth regressions (back-end last line of
      defence, covers both endpoints):
      - `/ally-conviction` requires `rolling_character_id` for non-owner
        callers, 403s if caller cannot edit the rolling character, 403s
        if the rolling character is in a different gaming group, accepts
        non-owner editors of a party-mate character (e.g. granted via
        `editor_discord_ids`) ->
        `tests/test_routes.py::TestPriestAllyConviction::test_requires_rolling_character_id`,
        `::test_rejects_rolling_char_caller_cannot_edit`,
        `::test_rejects_rolling_char_in_different_group`,
        `::test_allows_non_owner_editor_of_rolling_char`
      - `/precepts-pool` same treatment, with the owner-as-caller fast
        path still allowed ->
        `tests/test_routes.py::TestPriestPreceptsPoolEndpoint::test_non_owner_requires_rolling_character_id`,
        `::test_rejects_non_editor_viewer_of_rolling_char`,
        `::test_allows_non_owner_editor_of_rolling_char`

Phase 8 runs the full regression suite as the exit gate.

---

## Foreign School Knacks (edit.html, sheet.html)

- [x] Foreign School Knacks section heading + verbatim description text on edit page → `test_foreign_knacks.py::test_section_visible_on_edit_page`
- [x] Picker excludes own school's knacks, supernatural knacks, and already-taken → `test_foreign_knacks.py::test_picker_options_exclude_own_school_supernatural_and_taken`
- [x] Picker default is the disabled "Select another school knack" placeholder → `test_foreign_knacks.py::test_picker_placeholder_is_default_and_disabled`
- [x] "Never mind" option dismisses the picker without persisting any change → `test_foreign_knacks.py::test_never_mind_dismisses_without_change`
- [x] Selecting a knack adds the row at rank 1 with +/- toggle visible → `test_foreign_knacks.py::test_pick_adds_row_at_rank_1`
- [x] Decrementing rank-1 removes the foreign-knack entry entirely → `test_foreign_knacks.py::test_decrement_to_zero_removes_row`
- [x] Editor's gross XP increases by 10 on the rank-1 premium → `test_foreign_knacks.py::test_xp_summary_reflects_10_xp_premium`
- [x] Sheet's Foreign-knacks XP card hidden when empty, appears at value 10 after add → `test_foreign_knacks.py::test_xp_summary_card_appears_only_when_present`
- [x] Expanding the Foreign-knacks XP card lists the 10 XP 0->1 premium row → `test_foreign_knacks.py::test_xp_card_expansion_shows_premium_row`
- [x] Sheet renders foreign knacks under their own heading with 'foreign' badge → `test_foreign_knacks.py::test_foreign_knack_listed_distinctly_on_sheet`
- [x] Foreign-knack rules-text disclosure shows the 'foreign / learned outside your school' preface → `test_foreign_knacks.py::test_foreign_knack_tooltip_includes_foreign_note`
- [x] Foreign athletics rank 1 enables athletics roll buttons on the sheet → `test_foreign_knacks.py::test_foreign_athletics_enables_athletics_roll_on_sheet`
- [x] Foreign worldliness grants the per-adventure Worldliness pool → `test_foreign_knacks.py::test_foreign_worldliness_grants_pool`
- [x] Foreign conviction shows Spend Conviction (+1) on roll results and the spend registers → `test_foreign_knacks.py::test_foreign_conviction_shows_spend_button_on_roll`

---

## Player Character Points (rules/10; sheet.html, modal_pcp_confirm.html, xp_summary_section.html, tracking.html, edit.html)

- [x] PCP confirmation modal opens on a roll-result option with the ordinal spend count, escalating XP cost, and the unspent-vs-debt breakdown; Cancel closes without spending → `test_pcp.py::test_confirm_modal_opens_with_cost_and_breakdown`
- [x] PCP free raise applies +5 to the roll, shows the result-panel line, persists (pcp_count bumps), and is once-per-roll (button hides) → `test_pcp.py::test_free_raise_applies_and_persists`
- [x] PCP reroll does not stack with Lucky (using one hides the other) → `test_pcp.py::test_reroll_does_not_stack_with_lucky`
- [x] PCP reroll persists, blocks a second reroll, and shows the keep-better pair banner labelled "Player Character Point reroll" → `test_pcp.py::test_pcp_reroll_persists_and_blocks_further_reroll`
- [x] Reroll-10s option is gated on impaired + a 10 rolled + a 10s-rerollable roll (excludes initiative, iaijutsu strike, unskilled) → `test_pcp.py::test_reroll_tens_gating`
- [x] Void-refresh button spends a PCP and regains one spent void point (capped at max) → `test_pcp.py::test_void_refresh_spends_pcp_and_regains_point`
- [x] Spend is blocked (accept disabled + message) when the sheet has pending draft changes → `test_pcp.py::test_gate_blocks_spend_when_modified`
- [x] XP Summary shows the PCP category card live after a spend; Undo collapses it and surfaces the pending-change note → `test_pcp.py::test_xp_summary_category_and_undo_on_view_sheet`
- [x] Edit page shows the PCP spend line with an Undo control that decrements it as a draft change → `test_pcp.py::test_edit_page_shows_pcp_undo_line`
- [x] A non-editor walking through a PCP free raise sees the +5 effect but nothing persists (read-only contract) → `test_pcp.py::test_readonly_viewer_effect_is_local_only`

---

## Fly Keep-alive Pinger (base.html, static/js/keepalive.js, GET /keepalive)

Pure window logic (`shouldKeepAlive`, `inSessionWindow` / `inActivityWindow`, DST, option overrides) is pinned in `tests/js/keepalive.test.js`; these clicktests cover the browser wiring.

- [x] `keepalive.js` is loaded on every page and exposes `window.L7RKeepAlive` (60s interval, `/keepalive` URL) - `test_keepalive.py::test_keepalive_script_loads_and_exposes_api`
- [x] `tick()` inside the Mon/Tue 7-11pm New York window issues `GET /keepalive` -> 200 with `Cache-Control: no-store` - `test_keepalive.py::test_keepalive_tick_pings_server_inside_window`
- [x] `tick()` outside the window sends no request - `test_keepalive.py::test_keepalive_tick_is_silent_outside_window`
- [x] Script + endpoint work for an anonymous visitor (logged-out pages) - `test_keepalive.py::test_keepalive_works_for_anonymous_visitor`

### Activity window (`EXTENDED_KEEPALIVE_DISCORD_IDS`)

Per-account opt-in: while a listed viewer has a page open, pings continue for an hour after their last interaction, on top of the Mon/Tue session window everyone gets. The e2e live server opts the `page` fixture's user in and nobody else.

- [x] `data-extended-keepalive="1"` renders on `<html>` for a listed viewer, and `currentOptions().extended` is true - `test_keepalive.py::test_extended_flag_is_rendered_for_an_opted_in_viewer`
- [x] The attribute is absent, and `extended` false, for everyone else - `test_keepalive.py::test_extended_flag_is_absent_for_everyone_else`
- [x] Loading a page counts as an interaction, so `tick()` pings off-night straight away - `test_keepalive.py::test_loading_a_page_starts_the_activity_window`
- [x] An hour after the last interaction the pings stop (a forgotten tab goes quiet) - `test_keepalive.py::test_an_hour_after_the_last_interaction_the_pings_stop`
- [x] Clicking restarts the hour, and pings resume - `test_keepalive.py::test_clicking_restarts_the_activity_window`
- [x] An ordinary viewer's off-night tab is still silent (the opt-in changes nothing for them) - `test_keepalive.py::test_off_night_is_still_silent_for_an_ordinary_viewer`

## Client Diagnostics (mark: `telemetry`; base.html, static/js/telemetry.js, POST /client-log)

Pure decisions (limiter, dead-tab detection, heap tracking, sample query, stale-build check) are pinned in `tests/js/telemetry.test.js`; the telemetry query and response hook on the keepalive ping in `tests/js/keepalive.test.js`; the access line, headers and both report endpoints in `tests/test_telemetry.py`. The e2e server runs as build `e2e-build`.

- [x] Every page renders `data-build`, loads telemetry.js, and registers its tab in localStorage - `test_telemetry.py::test_page_carries_its_build_and_registers_its_tab`
- [x] An uncaught error is POSTed to `/client-log` with message, stack, page and build - `test_telemetry.py::test_uncaught_error_is_reported`
- [x] An unhandled promise rejection is reported - `test_telemetry.py::test_unhandled_rejection_is_reported`
- [x] An Alpine expression error carries the offending expression - `test_telemetry.py::test_alpine_expression_error_carries_the_expression`
- [x] The same error repeated is reported once - `test_telemetry.py::test_repeated_errors_are_reported_once`
- [x] A tab killed by a real renderer crash (CDP `Page.crash`) is reported as `unclean_exit` by the next page, once - `test_telemetry.py::test_a_crashed_tab_is_reported_by_the_next_page`
- [x] A tab still open (answers the probe) and a page that navigated away are NOT reported - `test_telemetry.py::test_open_and_closed_tabs_are_not_reported`
- [x] The live keepalive ping carries tab id, uptime, build and heap MB - `test_telemetry.py::test_keepalive_ping_carries_the_memory_sample`
- [x] No banner while the server's `X-App-Build` matches the page - `test_telemetry.py::test_no_banner_while_the_build_matches`
- [x] A newer build shows the update banner; "Later" hides it for the rest of the page's life - `test_telemetry.py::test_new_build_shows_the_banner_and_later_dismisses_it`
- [x] "Reload" reloads the page - `test_telemetry.py::test_reload_button_reloads_the_page`
- [x] The banner fits a 375px phone screen with both buttons visible and no horizontal overflow - `test_telemetry.py::test_banner_fits_a_phone_screen`

## Professions (mark: `professions`)

A profession is taken INSTEAD of a school, so these cover a character shape nothing else in the suite has: no school, no School Ring, no school knacks, Dan 0. There is one character type, "Profession", whose abilities pool across every available profession and mix freely. Abilities are free but rationed by total XP; most may be taken twice, Priest rituals once. Design and the GM's rulings live in `profession-design/design.md` and `profession-design/priest-and-pooling.md`; Wave Man ability numbering (W1-W10) follows `rules/09-professions.md`. Pure roll math is pinned in `tests/js/wave_man.test.js`.

### Editor

- [x] One "Profession" option in the school dropdown, and no per-profession ones - `test_professions.py::test_the_dropdown_offers_one_profession_option`
- [x] Picking it loads the Profession details panel - `test_professions.py::test_profession_is_selectable_and_shows_its_panel`
- [x] Ninja abilities are absent entirely - `test_professions.py::test_ninja_abilities_are_absent_entirely`
- [x] Priest groups carry the "each may be taken once" chip and Wave Man does not - `test_professions.py::test_priest_rituals_are_marked_once_only`
- [x] Every visible ability renders with a stepper (40 across four professions) - `test_professions.py::test_every_visible_ability_renders_with_a_stepper`
- [x] Picking a profession hides the School Ring picker and the school-knack controls - `test_professions.py::test_picking_a_profession_hides_the_school_ring_and_knacks`
- [x] An ability can be taken twice, and its + then disables at the per-ability ceiling - `test_professions.py::test_taking_an_ability_twice`
- [x] A Priest ritual stops at 1 while a Wave Man ability reaches 2, in one character - `test_professions.py::test_a_priest_ritual_stops_at_one_while_a_wave_man_ability_reaches_two`
- [x] Spending the last pick disables every other + - `test_professions.py::test_the_allowance_ceiling_disables_every_plus`
- [x] The allowance grows with earned XP (150 -> 1 pick, 180 -> 3) - `test_professions.py::test_the_allowance_grows_with_xp`
- [x] Stepping an ability back down, and - disabling at 0 - `test_professions.py::test_stepping_an_ability_back_down`
- [x] Switching from a profession to a school clears the abilities - `test_professions.py::test_switching_from_a_profession_to_a_school_clears_abilities`
- [x] A profession character can still buy foreign school knacks - `test_professions.py::test_a_wave_man_can_buy_foreign_knacks`

### View sheet

- [x] The profession panel replaces the school panel, with an x2 chip on a doubled ability - `test_professions.py::test_sheet_shows_the_profession_panel`
- [x] A mixed build publishes and renders grouped by source profession - `test_professions.py::test_a_mixed_build_publishes_and_renders_grouped`
- [x] The sheet lists only the abilities taken, not the whole catalogue - `test_professions.py::test_the_sheet_lists_only_the_abilities_taken`
- [x] A reference-only ability the character took carries its "tell your GM" note - `test_professions.py::test_sheet_flags_a_reference_only_ability`
- [x] The XP summary card counts picks, not XP - `test_professions.py::test_sheet_xp_card_counts_picks_not_xp`
- [x] No JavaScript errors on the sheet for a bare or a mixed profession character - `test_sheet_js_errors.py::test_sheet_has_no_javascript_errors[profession]` and `[profession:mixed]`

### Wave Man ability rolls

- [x] W1 raises a missing attack into a hit, and yields no extra damage dice - `test_professions.py::test_w1_raises_a_missing_attack_into_a_hit`
- [x] W1 spends only the raises it needs - `test_professions.py::test_w1_uses_only_the_raises_it_needs`
- [x] W1 does not fire on an attack that already hit, which keeps its excess dice - `test_professions.py::test_w1_does_not_fire_on_an_attack_that_already_hits`
- [x] Without W1 the same roll still misses - `test_professions.py::test_a_character_without_w1_still_misses`
- [x] W1 reaches the iaijutsu strike (wider than `ATTACK_TYPE_KEYS`) but not parry or initiative - `test_professions.py::test_w1_reaches_the_iaijutsu_strike`
- [x] W2 / W10 render a "tell your GM" line with the numbers for the copy count - `test_professions.py::test_w2_and_w10_show_a_tell_your_gm_line`
- [x] W3 adds weapon damage dice below four, shown as its own breakdown line - `test_professions.py::test_w3_adds_weapon_dice_below_four`
- [x] W4 rounds the damage total up and shows the raw roll beside it - `test_professions.py::test_w4_rounds_the_damage_total_up`
- [x] W5 frees a die while Impaired without clearing the suppression - `test_professions.py::test_w5_explodes_a_ten_while_impaired`
- [x] W5 is absent when the character is not Impaired - `test_professions.py::test_w5_is_absent_when_not_impaired`
- [x] W6 adds an unkept initiative die per copy - `test_professions.py::test_w6_adds_an_unkept_initiative_die`
- [x] W7 adds two unkept wound-check dice per copy - `test_professions.py::test_w7_adds_four_unkept_wound_check_dice`
- [x] W9's toggle appears only once a failed parry is declared - `test_professions.py::test_w9_toggle_appears_only_with_a_failed_parry`
- [x] W9 recovers dice the failed parry removed, capped by the parry skill - `test_professions.py::test_w9_recovers_damage_dice_the_failed_parry_removed`

### Priest rituals taken as profession abilities

- [x] Taking only "bless research" gives only that button - `test_professions.py::test_taking_only_bless_research_gives_only_that_button`
- [x] Taking only "bless conversation topic" gives only that button - `test_professions.py::test_taking_only_bless_topic_gives_only_that_button`
- [x] A profession character with neither gets no buttons - `test_professions.py::test_a_profession_character_without_the_rituals_gets_no_buttons`
- [x] The bless button opens a 2k1 roll - `test_professions.py::test_the_bless_button_rolls_2k1`
- [x] A character with the sick-or-impaired ritual appears in their own blesser list - `test_professions.py::test_a_character_with_the_ritual_can_bless_themselves`
- [x] The self-blessing button reads "You blessed yourself", not "<name> priest blessed" - `test_professions.py::test_the_self_blessing_button_says_you_blessed_yourself`
- [x] A character without the ritual has no blesser entry - `test_professions.py::test_a_character_without_the_ritual_has_no_blessing_button`

### Worker and Merchant abilities

Almost all of these are conditional free raises, which render as "Alternative totals" rows; the condition is label text the player judges. Two do not fit that shape and have their own coverage: the Merchant's extra commerce dice (a pre-roll variant, because an alternative cannot add dice to a roll that already happened) and its business reroll.

- [x] Worker and Merchant blocks are live, not the greyed previews they were - `test_professions.py::test_worker_and_merchant_blocks_are_live`
- [x] Only the campaign-specific Worker ability is disabled, inside an otherwise-live block - `test_professions.py::test_only_the_campaign_specific_worker_ability_is_disabled`
- [x] Each ability's own money bonus renders in its editor row, and the "none" one does not - `test_professions.py::test_the_editor_shows_per_ability_money_bonuses`
- [x] A conditional free raise becomes an alternative row with the right number - `test_professions.py::test_a_conditional_free_raise_becomes_an_alternative_row`
- [x] Taking it twice doubles the row - `test_professions.py::test_taking_it_twice_doubles_the_alternative`
- [x] Two abilities on one skill stay separate rows - `test_professions.py::test_two_abilities_on_one_skill_render_as_separate_rows`
- [x] Feats of strength land on Water athletics and not Earth - `test_professions.py::test_feats_of_strength_land_on_water_athletics_only`
- [x] The commerce tile offers both roll options in order - `test_professions.py::test_the_commerce_tile_offers_both_roll_options`
- [x] The business commerce roll uses four more dice - `test_professions.py::test_the_business_commerce_roll_uses_four_more_dice`
- [x] No variant picker without the ability - `test_professions.py::test_no_variant_picker_without_the_ability`
- [x] The business reroll button appears for a holder and not otherwise - `test_professions.py::test_the_business_reroll_button_appears_for_a_holder`, `::test_no_business_reroll_button_without_the_ability`
- [x] The reroll spends a void point, rerolls, and locks itself out afterwards - `test_professions.py::test_the_business_reroll_spends_a_void_point_and_rerolls`
- [x] The accumulated money bonus renders and reaches the stipend calculation - `test_professions.py::test_the_money_bonus_renders_and_moves_the_stipend`, `::test_no_money_bonus_chip_without_one`
- [x] No JavaScript errors for a Worker/Merchant character - `test_sheet_js_errors.py::test_sheet_has_no_javascript_errors[profession:trade]`

### Read-only Roll Mode

- [x] A non-editor walks the Merchant business reroll and their void points do not move - `test_professions.py::test_a_non_editor_rerolls_without_paying`
- [x] A non-editor walks the whole Wave Man attack + damage flow and no persisted counter moves - `test_professions.py::test_non_editor_can_walk_a_wave_man_attack_without_moving_the_sheet`
- [x] A non-editor gets no ability steppers on the sheet or the edit URL - `test_professions.py::test_non_editor_cannot_change_profession_abilities`

## GM Combat Tracker and Generated NPCs (mark: `combat`; group_combat.html, static/js/combat_page.js, group_combat_rolls.html)

The combat page is public (design D27): the GM gets the tracker, everyone else the public view built from an allow-listed payload. NPCs are generated by the combat simulator and resolved on the server; see `combat-design/design.md`.

- [x] Group page links to the combat page for everyone; with no fight a player sees "No fight in progress", the PCs, and no GM controls - `test_combat.py::test_group_page_links_to_combat_for_everyone`
- [x] GM starts a fight, generates Wave Men, rolls a new round; NPC dice are the sheet's die icon; a die opens the NPC roll overlay with the SHEET's die menu and attack modal, whose Target picker lists the fight's PCs; the attack and its damage roll, the die is spent, and the fight log records target, outcome and damage; the PC's wounds are untouched - `test_combat.py::test_gm_generates_npcs_and_one_attacks_a_pc`
- [x] NPC parry through the sheet's parry modal (TN entered) is logged as parried; the sheet menu's "Mark as spent" spends the die without a log line - `test_combat.py::test_npc_parries_and_marks_a_die_spent`
- [x] Players see an NPC's spent dice (one die however often it is spent / unspent / spent; no NPC rolls are shown to players), and next round a "?" die per action known from earlier rounds, which turns into a spent die when used - `test_combat.py::test_players_see_spent_dice_once_however_often_the_gm_changes_their_mind`
- [x] Closing the die menu without choosing removes the overlay and logs nothing - `test_combat.py::test_a_die_menu_closed_without_choosing_removes_the_overlay`
- [x] "Took damage" opens the sheet's light-wounds modal and its wound check modal in the overlay; a failed check's serious wounds land, and 2 x Earth serious wounds prompts unconscious / dead and sets the status - `test_combat.py::test_npc_takes_damage_and_goes_down`
- [x] Public view shows the NPC's name, this round's actions with totals, and a "?" die for last round's action, but no unspent dice, void, XP or GM controls; the public poll's NPC keys are exactly the allow-list - `test_combat.py::test_public_view_shows_totals_but_not_how`
- [x] GM "Player view" opens a new tab (`?view=player`) rendered as players see it (no GM controls, no XP), with a "GM view" way back; every PC card there carries its player's controls (clickable dice, Roll initiative); it follows the GM's actions in the other tab by polling, and the GM's tab keeps the tracker - `test_combat.py::test_gm_opens_a_player_view_tab_that_follows_the_fight`
- [x] Players see an NPC's TN to be hit only after it was attacked (took damage here; parrying also reveals it, unit-tested) - `test_combat.py::test_players_see_an_npcs_tn_only_after_it_was_attacked`
- [x] Player view: PC and NPC cards carry "LW n · SW n" (and TN once known) on the name line, right-aligned, wrapping on a phone without overflow; the GM's cards keep their stats row - `test_combat.py::test_player_view_puts_wounds_on_the_name_line`
- [x] A player gets 404 on an NPC sheet; the home page never lists NPCs; the GM can open the sheet - `test_combat.py::test_players_cannot_open_an_npc_sheet_and_home_never_lists_npcs`
- [x] Ending a fight keeps its NPCs in the roster; a new fight brings one back with gained XP - `test_combat.py::test_roster_brings_an_npc_back_to_the_next_fight`
- [x] Rebuild (earned XP + combat %) and rename an NPC from its card - `test_combat.py::test_rebuild_and_rename_an_npc`
- [x] Obsidian Portal backport panel: one line per built NPC after generate / rename, quiet for `off` / `no_record`, accent for `ambiguous` / `failed`, Dismiss hides it - `test_combat.py::test_gm_sees_the_obsidian_portal_backport_outcome`
- [x] Backport panel never shows on the public view - `test_combat.py::test_backport_panel_is_gm_only`
- [x] Combat rolls view lists the fight's rolls and filters PC / NPC - `test_combat.py::test_combat_rolls_view_filters_npc_rolls`
- [x] No JS errors and no horizontal overflow at phone width - `test_combat.py::test_combat_page_has_no_js_errors_and_fits_a_phone`
- [x] PC names on the combat page (GM and player views) link to the character sheet in a new tab - `test_combat.py::test_pc_names_link_to_their_sheets_in_a_new_tab`
- [x] A PC's attack during a fight opens on "who are you attacking?": melee lists only NPCs within striking distance (the rest named out of reach), unknown TNs say "TN not yet known" with the can't-take-it-back note; confirming reveals the TN on the public combat page, locks it in the pre-roll form and the roll is judged against it; a known TN is listed next time; "Change target" returns to the list; "Not one of these" gives the ordinary TN inputs - `test_combat.py::test_a_pcs_attack_starts_by_choosing_a_target_whose_tn_it_locks`
- [x] An archery attack during a fight lists every NPC, reach or not, and locks the base TN input to the target's TN - `test_combat.py::test_an_arrow_may_target_anyone_in_the_fight`
- [x] GM sets a PC's weapon dice from the PC kebab (card shows "Weapon 5k3"); the PC's attack modal shows them disabled with "Set by the GM for this fight"; Clear restores the editable inputs - `test_combat.py::test_the_gm_sets_a_pcs_weapon_for_the_fight`
- [x] GM puts a PC in an iaijutsu duel from the PC kebab: both cards say "In an iaijutsu duel with ..." (players too); the PC's duel modal shows the NPC's duel TN instead of the XP input and can proceed; the PC's Evaluate Stance result names the opponent and says "exactly" / "at least" for its Fire and TN instead of the general explanation; choosing "Nobody" ends it - `test_combat.py::test_the_gm_puts_a_pc_in_a_duel_and_their_duel_and_stance_rolls_know_the_opponent`
- [x] A PC without the iaijutsu knack gets no "In an iaijutsu duel with" picker in the PC kebab (the weapon row is still there) - `test_combat.py::test_a_pc_without_iaijutsu_is_not_offered_a_duel`
- [x] GM moves the fight's phase with back / next (back disabled at 0); players see "Phase N" without the buttons; New round resets it to 0 - `test_combat.py::test_the_gm_moves_the_phase_and_players_see_it`
- [x] Public view: an NPC within striking range of a Kakita 3rd Dan PC shows its next action die (tooltip names who knows it) to everyone, anonymous viewers included; removing the striking line hides it on the next poll - `test_combat.py::test_everyone_sees_the_next_action_a_kakita_3rd_dan_knows`
- [x] A Kakita's card kebab on the combat page: "Iaijutsu interrupt (2 highest dice)" spends the 2 highest dice and opens the iaijutsu attack in the overlay; "Kakita 5th Dan contest" opens the 5th Dan modal; with 1 die left the interrupt is greyed out ("Needs 2 unspent action dice"), and outside phase 0 both are ("Only in phase 0"); the GM's Player-view tab shows the same kebab without the GM's items - `test_combat.py::test_a_kakitas_phase_zero_options_in_the_pc_kebab`
- [x] A Kakita 3rd Dan in a fight: the attack modal counts from the fight's phase ("phase 5", not the die's) and, once a target in striking range is chosen, shows its next action (the picker hidden); the roll's breakdown names both - `test_combat.py::test_a_kakita_attacks_in_the_fights_phase_knowing_the_targets_next_action`
- [x] A Mantis in a fight cannot declare a posture ahead of the GM's phase (error shown, the button stays on that phase); after the GM advances it can, and the combat page's "Posture this phase" goes from "not yet chosen" to the pick for players too - `test_combat.py::test_a_mantis_waits_for_the_gms_phase_and_the_combat_page_shows_the_posture`
- [x] A Priest's "Blessing this phase" on the combat page: "not yet chosen", picked from the card's dropdown, shown to players (no dropdown for them), cleared by the next phase - `test_combat.py::test_a_priest_blesses_the_current_phase_on_the_combat_page`
- [x] A Kitsune Warden 3rd Dan: no blessing line on the card until chosen; picked from the PC kebab, shown to players; the sheet's ritual block says each costs a 3rd Dan free raise, a Bless conversation roll spends one, and "Bless this combat phase" on the sheet blesses the fight's phase (and spends one) - `test_combat.py::test_a_kitsune_warden_blesses_a_phase_and_performs_rituals_for_free_raises`
- [x] A Shinjo's parry in a fight shows the fight's phase in place of the picker and applies the held bonus - `test_combat.py::test_a_shinjos_parry_in_a_fight_is_spent_at_the_fights_phase`
- [x] A player, on the combat page, rolls initiative for their own PC (the sheet's initiative roll, in the overlay) and sets a die with "Set value"; another player's PC offers no controls and its overlay is refused - `test_combat.py::test_a_player_rolls_initiative_and_sets_a_die_on_their_own_pc`
- [x] GM adds striking lines from an NPC's and a PC's kebab ("Can strike" checkboxes); they draw between the columns in both views (players cannot remove one); clicking a line highlights it and Remove deletes it; a phone shows "Can strike: ..." on the card; the "Striking lines" switch hides them everywhere - `test_combat.py::test_gm_draws_striking_lines_players_see_them_and_the_gm_can_hide_them`
- [x] The "Can strike" flyout (PC and NPC kebabs) stays open while the pointer moves slowly from the menu item into it - no gap between them - `test_combat.py::test_a_can_strike_flyout_stays_open_while_the_pointer_crosses_to_it`
- [x] An NPC put Down (or Dead) from the dying-threshold prompt loses its striking lines in both views; other NPCs' lines stay - `test_combat.py::test_an_npc_going_down_loses_its_striking_lines`
- [x] GM drags PC and NPC cards by their grips to reorder each side (on a wide screen, to a place in the line); the order persists for the fight and the player view (no grips) follows; dragging an NPC over the PC column changes neither column - `test_combat.py::test_gm_drags_each_side_into_the_order_they_stand_in`
- [x] GM NPC card: the build (type, earned / total XP, combat / non-combat %) is a tooltip on the name that really shows on hover; Roll initiative / Adjust / Rebuild / Rename / Sheet / Leave fight and the Fighting / Down / Dead status live in a kebab menu (a non-fighting NPC shows a Down / Dead label); LW opens the sheet's light-wounds modal; Impaired is an orange SW count with a tooltip, for players too - `test_combat.py::test_gm_card_keeps_npc_controls_in_a_kebab_menu`
- [x] Builder row from Obsidian Portal: an ambiguous name lists the candidates; picking one fills the row (type, exact XP, one NPC, no extra roll) and shows the type's reason, traits, NPC numbers and the lines not used; Generate builds the NPC under its OP name and the row resets - `test_combat.py::test_a_builder_row_filled_from_obsidian_portal`
- [x] An unmapped school (an Imperial) is shown in red with the type left blank and the row's XP kept; Generate refuses with "Pick a type for <name> first."; Clear restores an ordinary row - `test_combat.py::test_an_unmapped_school_waits_for_the_gm_and_clear_resets_the_row`
- [x] Every card shows a headshot left of the name, in both views: the character's art (loaded), or a same-size placeholder with the initial for an NPC without a portrait - `test_combat.py::test_cards_show_headshots_or_a_placeholder`
- [x] The GM's PC kebab has "Sheet", opening the PC's sheet in a new tab - `test_combat.py::test_the_gms_pc_kebab_opens_the_sheet`
- [x] A page with a centered nav title (a group's pages) shows just "L7R" as the site name on a phone, so the two no longer overlap; the full name on wide screens and on pages without a title - `test_responsive.py::test_a_centered_nav_title_does_not_overlap_the_site_name_on_a_phone`
- [x] Player view: a PC's kebab sits at the card's top right, after its wounds, on the name line (it used to sit halfway across) - `test_combat.py::test_player_view_kebab_sits_at_the_top_right`
- [x] The line: the GM drags an NPC half a card down and it stands between two PCs, pushing the NPCs below it; it persists, players see the same line, and a phone still stacks the sides without overflow - `test_combat.py::test_gm_staggers_the_line_shoulder_to_shoulder`
- [x] NPC kebab "Headshot from Obsidian Portal" posts to the route and shows its answer (the clicktest server has no gm-assistant: "lookups are off", placeholder kept); the import itself, and generate from an OP row, are unit-tested (`tests/test_npc_art.py`) - `test_combat.py::test_the_npc_kebab_asks_obsidian_portal_for_a_headshot`

## Server-made Rolls (mark: `server_rolls`; server-rolls-design; POST /characters/{id}/roll)

The server rolls the sheet's dice (skills, knacks, rings, athletics, bless, the Xk1 3rd Dan roll, freeform so far - one phase at a time) and records the roll; the tab animates the server's dice. Clicktests force dice through `tests/e2e/dice_control.py`, which scripts the server roller via `X-Test-Dice`.

- [x] The dice and total shown are the server's; the tab adopts the history row the server wrote - `test_server_rolls.py::test_the_dice_shown_are_the_servers`
- [x] A failed request shows an error and Retry; Retry re-sends the same `request_id` - `test_server_rolls.py::test_a_failed_roll_offers_retry_with_the_same_request`
- [x] A non-editor's roll is made in simulate mode and records nothing - `test_server_rolls.py::test_a_non_editor_rolls_on_the_server_without_changing_anything`
- [x] A 3rd Dan raise on a server-made roll shows at once, is applied by the server (pool and recorded total), and survives a reload - `test_server_rolls.py::test_a_raise_on_a_server_roll_is_applied_by_the_server`
- [x] Lucky rerolls a server-made roll on the server: the sheet shows the server's dice and total, the pair banner appears, and Lucky stays spent after a reload - `test_server_rolls.py::test_lucky_rerolls_on_the_server_and_the_sheet_shows_its_dice`
- [x] A refused reroll shows its error in the result modal and leaves the dice, total and the Lucky button as they were - `test_server_rolls.py::test_a_refused_reroll_says_so_and_changes_nothing`
- [x] Togashi 4th Dan reroll on a server-made roll takes the new (lower) result, keeps the one history row, and shows the discarded original - `test_server_rolls.py::test_togashi_4th_dan_reroll_is_one_server_roll`
- [x] PCP reroll-10s explodes only an Impaired server roll's 10s, and the server spends the PCP - `test_pcp.py::test_reroll_tens_explodes_only_the_tens`
- [x] Initiative is rolled by the server: the sheet shows the server's action dice, the round starts with them, and they survive a reload - `test_server_rolls.py::test_initiative_is_rolled_by_the_server_and_starts_the_round`
- [x] Lucky on a server initiative replaces the action dice with the reroll and shows the original set - `test_server_rolls.py::test_lucky_on_initiative_replaces_the_action_dice`
- [x] A predeclared parry goes to the server as a roll choice and its +5 comes back on the formula - `test_server_rolls.py::test_a_predeclared_parry_is_rolled_by_the_server`
- [x] Mirumoto: initiative fills the 3rd Dan points on the server, a parry grants the temp void point there, and a point spent in the result panel is persisted (survives a reload) - `test_server_rolls.py::test_mirumoto_parry_hooks_and_points_are_the_servers`
- [x] Akodo feint that meets its TN gets 4 temp void points from the server; ticking "parried" takes it back to 1, and that survives a reload - `test_server_rolls.py::test_akodo_feint_void_points_are_granted_by_the_server`
- [x] Shiba 3rd Dan parry damage is rolled (and recorded) by the server - `test_server_rolls.py::test_shiba_parry_damage_is_rolled_by_the_server`
- [x] The attack goes to the server with the modal's TN; the sheet shows the server's total, hit and extra dice; "Make Damage Roll" rolls the damage on the server and adopts its history row - `test_server_rolls.py::test_the_attack_and_its_damage_are_the_servers`
- [x] A failed attack request shows the attack modal's error and Retry, which re-sends the same request - `test_server_rolls.py::test_a_failed_attack_request_offers_retry`
- [x] The wound check is rolled by the server against the character's light wounds; a failure with nothing to spend applies itself on the server and survives a reload - `test_server_rolls.py::test_a_failed_wound_check_is_rolled_and_applied_by_the_server`
- [x] A failed wound-check request shows the modal's error and Retry, which re-sends the same request - `test_server_rolls.py::test_a_failed_wound_check_request_offers_retry`
- [x] The duel's contested roll and strike are made by the server; the strike's hit / excess and the recorded row are the server's - `test_server_rolls.py::test_the_duels_rolls_are_the_servers`
- [x] Kakita 5th Dan's contest is made by the server, which latches the once-per-round use (survives a reload) - `test_server_rolls.py::test_kakita_5th_dan_is_latched_by_the_server`
- [x] Precepts pool swaps (own, and an ally's upward-only) are made by the server on a real roll, and the priest's pool is saved - `test_school_abilities.py::test_priest_3rd_dan_swap_pool_die_with_lower_rolled_die`, `test_priest_3rd_dan_swap_promotes_unkept_die_into_kept`, `test_priest_3rd_dan_self_swap_can_impair_roll_to_refresh_pool`, `test_ally_swaps_priest_pool_die_and_broadcasts`
- [x] Roll History rows come from the server's rolls: attack / damage keys and TN, the wound check's outcome lines, the damage breakdown, no void leak into damage - `test_roll_history_clicktest.py` (the attack / damage / wound-check tests, rewritten on real rolls)

---

## Coverage Summary

**Covered:** ~357 test functions across 35 test files
**Uncovered:** 0

All interactive UI features are covered by at least one e2e clicktest.

## Roll Statistics (mark: `roll_stats`; probability-design; profile.html, partials/sheet/roll_stats.html, _roll_avg.html)

The numbers are pinned by `tests/test_roll_stats.py`; these clicktests cover the browser wiring.

- [x] Off by default: no average badges and no modal on the sheet - `test_roll_stats.py::test_off_by_default_no_badges`
- [x] Profile "Show roll statistics" turns on badges on attack, parry, wound check, rings, skills and knacks - `test_roll_stats.py::test_badges_open_the_modal_with_void_and_keep_better`
- [x] Clicking a badge opens the statistics modal, not the roll menu; its average matches the badge - `test_roll_stats.py::test_badges_open_the_modal_with_void_and_keep_better`
- [x] Void stepper +: the count, the dice ("Rolling NkM") and the average all move - `test_roll_stats.py::test_badges_open_the_modal_with_void_and_keep_better`
- [x] "Keep the better of two rolls" raises the average and shows its assumption line - `test_roll_stats.py::test_badges_open_the_modal_with_void_and_keep_better`
- [x] Hovering a bar fills the detail panel (chance, chance to reach, dice part) - `test_roll_stats.py::test_badges_open_the_modal_with_void_and_keep_better`
- [x] Escape closes the modal; reopening starts from 0 void; the roll picker switches rolls; the close button closes it - `test_roll_stats.py::test_badges_open_the_modal_with_void_and_keep_better`
- [x] Post-roll bonuses (3rd Dan free raises) are listed as notes under the chart - `test_roll_stats.py::test_post_roll_bonuses_are_notes_not_chart`
- [x] Shosuro 5th Dan's lowest three dice appear in the breakdown and in a bar's detail - `test_roll_stats.py::test_shosuro_5th_dan_breakdown`
- [x] Becoming Impaired re-fetches the averages and the skill badge drops - `test_roll_stats.py::test_averages_follow_impaired`
- [x] Phone width: no horizontal overflow with the badges or the modal; ring badges hidden (the picker still offers the rings); tapping a bar shows its detail - `test_roll_stats.py::test_modal_fits_a_phone`
- [x] No JS errors with the setting on, stepping the modal through every roll (Kitsune Warden, profession) - `test_roll_stats.py::test_no_javascript_errors_with_stats_on`
- [x] Whole-number averages; in the skills list the badge comes before the dice - `test_roll_stats.py::test_badges_open_the_modal_with_void_and_keep_better`
- [x] "When keeping the better of two rolls" label - `test_roll_stats.py::test_badges_open_the_modal_with_void_and_keep_better`
- [x] Out of void points, the stepper still reaches the per-roll limit - `test_roll_stats.py::test_void_stepper_ignores_the_points_held`
- [x] Isawa Ishi 3rd Dan "Spend 1 VP to add Xk1" has a badge; its modal shows the void row with the reason - `test_roll_stats.py::test_isawa_ishi_3rd_dan_xk1_has_an_average`

## Probability Charts page (mark: `roll_stats`; probability-design; probabilities.html, GET /probabilities, /probabilities/roll)

- [x] Public: averages table 1k1..10k10 with 3k7-style cells blank; "Reroll 10s" changes the numbers and the URL; a cell opens the chart modal (title, keep-better, bar hover, Escape) - `test_probabilities.py::test_average_table_toggles_reroll_and_opens_a_chart`
- [x] TN table: chances per TN, the reroll toggle, a row click opens the chart, `?chart=tn` opens on it - `test_probabilities.py::test_tn_table_rows_open_the_chart`
- [x] The settings tip links to `/profile#roll-statistics`, which targets the checkbox - `test_probabilities.py::test_settings_link_lands_on_the_checkbox`
- [x] Phone width: no page overflow on either table - `test_probabilities.py::test_page_fits_a_phone`
- [x] Links: every roll modal's menu (attack and parry before a roll, the result modal after) has "See probability chart" in a new tab; footer; statistics modal; roll history page - `test_probabilities.py::test_roll_modals_link_to_the_chart`
- [x] One kept die rerolling 10s explains the dip in a footnote (not for 4k2, not without rerolls); no dice / bonus split on the generic page - `test_probabilities.py::test_one_kept_die_explains_the_dip`
- [x] The chart modal's own "Reroll 10s" box switches the chart in place; the page's toggle, table and URL follow - `test_probabilities.py::test_modal_toggles_rerolling_tens_in_place`
