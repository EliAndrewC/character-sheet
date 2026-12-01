"""E2E: Skill roll display on character sheet — advantage bonuses, synergies, disadvantage notes."""

import re

from tests.e2e.helpers import select_school, click_plus, apply_changes, start_new_character
import pytest

pytestmark = pytest.mark.skill_rolls

def _create_char_with_skills(page, live_server_url, advantages=None, disadvantages=None,
                              skills=None, school="akodo_bushi", name="Roll Test"):
    """Create a character with specific skills and advantages, apply, return URL."""

    page.goto(live_server_url)
    start_new_character(page)
    page.wait_for_selector('input[name="name"]')
    page.fill('input[name="name"]', name)
    select_school(page, school)
    for sid, ranks in (skills or {}).items():
        click_plus(page, f"skill_{sid}", ranks)
    for adv in (advantages or []):
        page.check(f'input[name="adv_{adv}"]')
    for dis in (disadvantages or []):
        page.check(f'input[name="dis_{dis}"]')
    page.wait_for_selector('text="Saved"', timeout=5000)
    apply_changes(page, "Test character")
    return page.url


def test_discerning_bonus_on_investigation(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"investigation": 1}, advantages=["discerning"],
                              name="Discerning Inv")
    assert "Discerning" in page.text_content("body")


def test_discerning_bonus_on_interrogation(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"interrogation": 1}, advantages=["discerning"],
                              name="Discerning Int")
    assert "Discerning" in page.text_content("body")


def test_discerning_editor_shows_plus_5_on_interrogation_and_plus_10_on_investigation(
    page, live_server_url,
):
    """The Edit Sheet's live skill-roll parenthetical must show +5 from
    Discerning on Interrogation but +10 on Investigation. Regression for
    the JS treating both skills as a flat +5."""
    page.goto(live_server_url)
    start_new_character(page)
    page.wait_for_selector('input[name="name"]')
    page.fill('input[name="name"]', "Disc Edit")
    select_school(page, "akodo_bushi")
    click_plus(page, "skill_interrogation", 1)
    click_plus(page, "skill_investigation", 1)
    page.check('input[name="adv_discerning"]')
    page.wait_for_timeout(200)

    interrogation_roll = page.locator(
        '[x-text="skillRollDisplay(\'interrogation\')"]'
    ).first.text_content()
    investigation_roll = page.locator(
        '[x-text="skillRollDisplay(\'investigation\')"]'
    ).first.text_content()

    assert "+5 from Discerning" in interrogation_roll, (
        f"interrogation row should show '+5 from Discerning'; got: {interrogation_roll!r}"
    )
    assert "+10 from Discerning" in investigation_roll, (
        f"investigation row should show '+10 from Discerning'; got: {investigation_roll!r}"
    )
    # And no double-pushed +5 alongside the +10.
    assert "+5 from Discerning" not in investigation_roll, (
        f"investigation row must not also show '+5 from Discerning'; "
        f"got: {investigation_roll!r}"
    )


def test_genealogist_bonus_on_heraldry(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"heraldry": 1}, advantages=["genealogist"],
                              name="Genealogist")
    assert "Genealogist" in page.text_content("body")


def test_tactician_bonus_on_strategy(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"strategy": 1}, advantages=["tactician"],
                              name="Tactician Str")
    assert "Tactician" in page.text_content("body")


def test_tactician_bonus_on_history(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"history": 1}, advantages=["tactician"],
                              name="Tactician His")
    assert "Tactician" in page.text_content("body")


def test_worldly_bonus_on_commerce(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"commerce": 1}, advantages=["worldly"],
                              name="Worldly Com")
    body = page.text_content("body")
    assert "Worldly" in body


def test_history_synergy_on_culture(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"culture": 1, "history": 2}, name="History Syn")
    assert "History" in page.text_content("body")


def test_acting_synergy_on_sincerity(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"sincerity": 1, "acting": 1}, name="Acting Syn")
    assert "Acting" in page.text_content("body")


def test_history_heraldry_synergy_is_conditional_on_sheet(page, live_server_url):
    """History→Heraldry surfaces as a conditional 'for non-individuals'
    note next to the heraldry roll, not as a flat baked-in bonus."""
    _create_char_with_skills(page, live_server_url,
                              skills={"heraldry": 1, "history": 2}, name="HisHer Syn")
    assert "for non-individuals" in page.text_content("body")


def test_recognition_bonus_on_bragging(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"bragging": 1}, name="Recog Brag")
    assert "Recognition" in page.text_content("body")


def test_transparent_note_on_sincerity(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"sincerity": 1}, disadvantages=["transparent"],
                              name="Transparent")
    assert "always considered 5" in page.text_content("body")


def test_unkempt_note_on_culture(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"culture": 1}, disadvantages=["unkempt"],
                              name="Unkempt")
    assert "unkempt" in page.text_content("body").lower()


def test_thoughtless_note_on_tact(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"tact": 1}, disadvantages=["thoughtless"],
                              name="Thoughtless")
    assert "Manipulation" in page.text_content("body")


def test_withdrawn_note_on_etiquette(page, live_server_url):
    _create_char_with_skills(page, live_server_url,
                              skills={"etiquette": 1}, disadvantages=["withdrawn"],
                              name="Withdrawn Etiquette")
    assert "never considered higher than 15 from Withdrawn" in page.text_content("body")


def test_withdrawn_note_on_sincerity_says_open_rolls(page, live_server_url):
    """The sincerity note must qualify the cap as open-rolls-only - a
    contested lying roll is not capped."""
    _create_char_with_skills(page, live_server_url,
                              skills={"sincerity": 1}, disadvantages=["withdrawn"],
                              name="Withdrawn Sincerity")
    body = page.text_content("body")
    assert "never considered higher than 15 on open rolls from Withdrawn" in body


def test_withdrawn_no_note_on_unaffected_skill(page, live_server_url):
    """Scoped to the Tact row, not the page: the Skills panel lists every
    skill (unskilled ones included), so Etiquette's own note is on the page
    for any Withdrawn character regardless of what they have ranks in."""
    _create_char_with_skills(page, live_server_url,
                              skills={"tact": 1}, disadvantages=["withdrawn"],
                              name="Withdrawn Tact")
    tact_row = page.locator('[data-roll-key="skill:tact"]').text_content() or ""
    assert "never considered higher than 15" not in tact_row
    # ...and it *is* present on Etiquette, even though the character is
    # unskilled in it - the cap is on the roll, not on having ranks.
    etiquette_row = page.locator('[data-roll-key="skill:etiquette"]').text_content() or ""
    assert "never considered higher than 15" in etiquette_row


def test_kind_eye_note_on_tact_and_sincerity(page, live_server_url):
    """Kind Eye surfaces the +20 servants-and-mistreated note on both skills."""
    _create_char_with_skills(page, live_server_url,
                              skills={"tact": 1, "sincerity": 1},
                              advantages=["kind_eye"],
                              name="Kind Eye Note")
    body = page.text_content("body")
    assert body.count("+20 for servants and the mistreated") == 2


def test_sincerity_honor_says_on_open_rolls(page, live_server_url):
    """Sincerity's honor bonus is annotated as 'on open rolls' rather than flat."""
    _create_char_with_skills(page, live_server_url,
                              skills={"sincerity": 1}, name="Sincerity Honor")
    # With its number: it is not in the formula, so "(from Honor on open
    # rolls)" alone hid how much it is (character 20, 2026-11-30).
    assert re.search(r"\+\d+ from Honor on open rolls", page.text_content("body"))


def test_unskilled_precepts_shows_honor_and_note(page, live_server_url):
    """Unskilled Precepts (rank 0) still shows the Honor bonus and unskilled note."""
    _create_char_with_skills(page, live_server_url,
                              skills={}, name="Unskilled Precepts")
    body = page.text_content("body")
    # Precepts gets +2 from Honor (2 * default 1.0). Note appears on sheet.
    assert "from Honor" in body
    assert "unskilled: no 10s reroll" in body


def test_unskilled_advanced_shows_minus_10_on_sheet(page, live_server_url):
    """Unskilled advanced skill (e.g. History) shows -10 in the roll display."""
    _create_char_with_skills(page, live_server_url,
                              skills={}, name="Unskilled Adv")
    body = page.text_content("body")
    # The advanced-penalty annotation appears in the parenthetical.
    assert "unskilled: -10 advanced" in body


def test_unskilled_formula_shown_on_edit_page(page, live_server_url):
    """Edit page renders the unskilled roll formula for rank-0 skills too."""
    page.goto(live_server_url)
    start_new_character(page)
    page.wait_for_selector('input[name="name"]')
    page.fill('input[name="name"]', "Edit Unskilled")
    select_school(page, "akodo_bushi")
    page.wait_for_selector('text="Saved"', timeout=5000)
    body = page.text_content("body")
    # Rank-0 Precepts should show honor bonus and unskilled note.
    assert "unskilled: no 10s reroll" in body
    # Rank-0 History (advanced) should show the -10 advanced penalty text.
    assert "unskilled: -10 advanced" in body
