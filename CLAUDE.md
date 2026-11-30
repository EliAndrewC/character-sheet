# L7R Character Builder

A character sheet and character builder web app for L7R, a Legend of the Five Rings homebrew tabletop RPG system.

<!-- Dev-container config consumed by launch-container (lives in the this-laptop repo: ~/this-laptop/host-scripts/launch-container.sh; /host-scripts, read-only, in the container). Format is HOST:CONTAINER. -->
<!-- Primary = the FastAPI/uvicorn app (container 8080). Secondary (container 8090) is reserved for a future blind-eval webapp; nothing listens there yet. Host ports are unique across the GM's repos so several containers can run at once. -->
<!-- container-ports: 8081:8080 8092:8090 -->
<!-- Mount the parent l7r repo at /host-l7r-repo; its rules/ dir holds the canonical L7R rules this project encodes. -->
<!-- container-mounts: ..:/host-l7r-repo -->
<!-- (distinct mount path per repo so Claude memory under ~/.claude/projects/ stays separate across sibling repos) -->
<!-- System packages auto-installed on a fresh container launch (see "Setup"); alsa-utils is added by the launcher for everyone. Language-level deps (pip, playwright) are NOT covered - still run those by hand. -->
<!-- container-apt: libmagic1 antiword libcairo2 -->

## Tech Stack

- **Backend:** Python / FastAPI
- **Database:** SQLite via SQLAlchemy (persistent volume on Fly.io)
- **Frontend:** Jinja2 templates + HTMX (server interactions) + Alpine.js (client-side reactivity) + Tailwind CSS (build-time compiled to `app/static/css/app.css`, see "Styling / CSS build") - all self-hosted in /static/, no CDN
- **Testing:** pytest (unit), Playwright + headless Chromium (e2e clicktests)
- **Deployment:** Fly.io with Docker

## Setup

The dev environment is the `docker.io/docker/sandbox-templates:claude-code` container. To install dependencies:

```bash
sudo apt-get install -y libmagic1 antiword libcairo2  # system deps for the importer + dice-card PNG renderer
pip install --break-system-packages -r requirements.txt
pip install --break-system-packages reportlab         # test-only: used to build PDF fixtures in tests/test_import_llm.py
pip install --break-system-packages -e /host-l7r-repo/simulator   # the combat simulator's NPC generator (see below)
playwright install chromium
playwright install-deps chromium
```

`libmagic1` is required by `python-magic` (importer format detection) and `antiword` is required by the `.doc` ingest path in `app/services/import_ingest.py`. `libcairo2` is required by `cairocffi`/`CairoSVG`, used by the dice-card PNG renderer; without it `tests/test_dice_card.py` errors out at collection time. All three are missing from `requirements.txt` because they are system packages; without them `app.main` fails to import and large portions of the unit suite never run. `reportlab` is a dev-only dependency (PDF fixtures); it is not imported by `app/` at runtime, so it lives outside `requirements.txt`.

The combat simulator (`l7r-combat-simulator`, package `simulation`) generates the GM's NPCs (see "GM combat tracker and generated NPCs"). It is deliberately NOT in `requirements.txt`: locally it is an **editable install of the checkout** at `/host-l7r-repo/simulator`, so a change there is live here at once; without that mount, `pip install "l7r-combat-simulator @ git+https://github.com/EliAndrewC/claude-guided-l7r-combat-simulator@master"`. Deploys bundle it from the same checkout: `scripts/deploy.sh` exports the simulator's committed `HEAD` into the gitignored `build-simulator/` and the Dockerfile installs that copy (see Deployment). `app.services.npc_generator` imports it at module load, so without it `app.main` fails to import.

If `apt-get install` can't find the packages, run `sudo apt-get update` first (a fresh container may have a stale package index).

The three apt packages are also declared in the `container-apt:` directive at the top of this file, so `launch-container.sh` installs them (plus `alsa-utils`, for Claude Code's `/voice`) automatically when it creates a fresh container. That is best-effort - if the install failed, or you are in a container created before that directive existed, run the `apt-get` line by hand. The `pip` and `playwright` steps are never automated.

### Newer-than-supported OS quirks (e.g. Ubuntu 26.04 "resolute")

The sandbox container can be a newer Ubuntu release than Playwright supports, which breaks two of the setup steps. Both have simple workarounds:

- **`playwright install chromium` fails** with `Playwright does not support chromium on ubuntu26.04-x64`. This is a host-OS version gate, not a missing binary. Temporarily spoof `/etc/os-release` to the most recent supported LTS, install, then restore it:
  ```bash
  sudo cp /etc/os-release /tmp/os-release.bak
  sudo sed -i 's/26.04/24.04/g; s/VERSION_CODENAME=resolute/VERSION_CODENAME=noble/; s/UBUNTU_CODENAME=resolute/UBUNTU_CODENAME=noble/' /etc/os-release
  playwright install chromium && playwright install-deps chromium
  sudo cp /tmp/os-release.bak /etc/os-release    # restore - the downloaded browser runs fine on the real OS
  ```
- **`node --test tests/js/` errors** with `Cannot find module '/character-sheet/tests/js'` on newer Node (e.g. v22.22). The directory-argument form is unreliable on that version; pass an explicit glob instead: `node --test tests/js/*.test.js`.

## Environment Variables

A `.env` file (gitignored) holds credentials for deployment and external services:

- `FLY_API_TOKEN` - Fly.io API token for deployments
- `MAGIC_LOGIN_TOKENS` - UUID-to-discord-id mapping for backup login URLs (format: `uuid:discord_id,uuid:discord_id`). Covers test users plus any campaign player who needs a Discord-bypass link. The legacy name `TEST_LOGIN_TOKENS` is still read for backward compat.
- `GOOGLE_CLIENT_ID` - Google OAuth 2.0 client ID (for Google Sheets export)
- `GOOGLE_CLIENT_SECRET` - Google OAuth 2.0 client secret
- `GITHUB_TOKEN` - fine-grained GitHub PAT (contents: read/write, this repo only) that Claude Code uses to push (see "Git Workflow")
- `ROLL_QUERY_TOKEN` - shared secret for the GM read-only API (`/api/rolls`, `/api/characters`); see "GM read-only API and Discord integration". Also a Fly secret. Unset means those endpoints 503.
- `GM_WRITE_TOKEN` - the SEPARATE secret for the GM API's one write surface, `/api/conversation`; see "Discern Honor". Also a Fly secret. Unset means those routes 503; the read token is a 401 on them.
- `DISCORD_BOT_TOKEN` - bot token for the "L7R Character Sheet" Discord application (registering slash commands; the interactions endpoint itself does not need it)
- `DISCORD_APPLICATION_ID` / `DISCORD_PUBLIC_KEY` - the slash-command application's snowflake and its Ed25519 `verify_key`. The public key is not a secret. Either one unset means `POST /discord/interactions` returns 503 - that is the bot's off switch.
- `DISCORD_TEST_GUILD_ID` - guild to register slash commands into while developing ("Robot Role Call")
- `DISCORD_ROLL_CHARACTER_OVERRIDES` - optional `discord_id:character_id` pins for slash-command rolls, same format as `MAGIC_LOGIN_TOKENS`
- `EXTENDED_KEEPALIVE_DISCORD_IDS` - comma-separated discord ids whose open tabs keep the Fly machine warm for an hour after their last interaction (see "Fly Keep-alive Pinger"). Empty by default.
- `GM_ASSISTANT_URL` / `GM_ASSISTANT_NAMES_TOKEN` - where generated NPCs get suggested names (gm-assistant's `GET /api/names`, e.g. `https://l7r-gm-assistant.fly.dev`) and the bearer token it expects (its `[character_sheet] names_token`). Either unset means numbered fallback names ("Wave Man 1..N"). Also Fly secrets.

Values with spaces or special characters must be quoted (e.g. `KEY="value with spaces"`). Load before deploying: `set -a && source .env && set +a`

The following are stored as **Fly secrets** (not in `.env`):

- `DISCORD_CLIENT_ID` / `DISCORD_CLIENT_SECRET` - Discord OAuth credentials
- `DISCORD_WHITELIST_IDS` - comma-separated Discord IDs allowed to log in
- `ADMIN_DISCORD_IDS` - comma-separated Discord IDs with GM/admin privileges
- `MAGIC_LOGIN_TOKENS` - also set as a Fly secret (same value as in `.env`)
- `ROLL_QUERY_TOKEN` / `GM_WRITE_TOKEN` - also set as Fly secrets (same values as in `.env`)
- `DISCORD_BOT_TOKEN` / `DISCORD_APPLICATION_ID` / `DISCORD_PUBLIC_KEY` / `DISCORD_ROLL_CHARACTER_OVERRIDES` - also set as Fly secrets (same values as in `.env`)
- `EXTENDED_KEEPALIVE_DISCORD_IDS` - also set as a Fly secret (same value as in `.env`)
- `GM_ASSISTANT_URL` / `GM_ASSISTANT_NAMES_TOKEN` - also set as Fly secrets (same values as in `.env`)
- `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` - also set as Fly secrets (same values as in `.env`)
- `S3_BACKUP_BUCKET` - S3 bucket name for database backups (e.g. `l7r-character-sheet-backups`)
- `S3_BACKUP_REGION` - AWS region (default: `us-east-1`)
- `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` - IAM credentials for S3 backup (needs PutObject, GetObject, DeleteObject, ListBucket on the bucket)

## Running the App

```bash
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```

The app auto-creates the SQLite database (`l7r.db` by default) on first startup. Set the `DATABASE_URL` env var to change the path (file path only, the app prepends `sqlite:///`).

## Styling / CSS build

Tailwind is **compiled at build time** into `app/static/css/app.css` (a purged, minified stylesheet, ~50KB) - NOT the in-browser Play CDN runtime (that ~407KB `tailwind.js` was removed). `base.html` links `app.css` and keeps its hand-written rules in the inline `<style>` block.

- **Theme** (custom colors `accent`/`gold`/`success`/`info`, the `display` font family, warm `boxShadow`) lives in `tailwind.config.js` - the single source of truth. Keep it in sync with the `@font-face` / custom CSS in `base.html`.
- **Build:** `scripts/build-css.sh` (uses the standalone Tailwind CLI, no Node; downloads it to gitignored `bin/` on first run). Pass `--watch` during local dev.
- **Committed artifact:** `app/static/css/app.css` is committed so a fresh checkout + `uvicorn` (and the e2e suite) work with zero setup. **After editing templates/classes, rerun `scripts/build-css.sh`** so the committed CSS matches - otherwise new classes won't be styled locally.
- **Deploys** rebuild it automatically: the Dockerfile `cssbuild` stage runs the CLI against the templates and overwrites the committed copy, so `fly deploy` always ships a current, fully-purged stylesheet.
- **Purge caveat:** only classes that appear *literally* in `content` files (`app/templates/**/*.html`, `app/static/js/**/*.js`) survive. A class assembled by string concatenation in JS will be dropped - add such classes to `safelist` in `tailwind.config.js`.
- **Button system:** reusable button colour variants live in an `@layer components` block in `tailwind-input.css`: `.btn-primary` (accent), `.btn-secondary` (ink), `.btn-danger` / `.btn-danger-soft` (red), `.btn-info` (slate), `.btn-gold`, `.btn-ghost`, and `.btn-pip` (the square +/- stepper). Each centralizes only the colour/hover treatment; callers keep their own size/padding utilities (e.g. `class="btn-primary px-4 py-2 rounded text-sm font-medium"`). Use these for new buttons so a restyle stays one-touch. (Dropdown menu-items - `w-full text-left ... hover:bg-parchment` - are a separate pattern, not buttons.)
- **Dark mode** is a per-user opt-in (Profile > Appearance) and works **without per-element `dark:` variants**. The theme colours in `tailwind.config.js` resolve through CSS custom properties (`rgb(var(--color-ink) / <alpha-value>)`, etc.) defined for both `:root` (light) and `.dark` in `tailwind-input.css`. Tailwind is set to `darkMode: 'class'`; toggling the `dark` class on `<html>` flips every `bg-parchment`/`text-ink/60`/`bg-accent` (and opacity variants) at once. Three things the blanket variable-swap can't reach are patched by authored `.dark ...` rules at the bottom of `tailwind-input.css`: (1) **inverted/chrome surfaces** that must stay dark-with-light-text in both themes (the navbar via `.dark nav`, tooltips via `.dark .tooltip-content`, and an opt-in `.dark-surface` class on standalone dark menus/buttons) re-pin `--color-ink`/`--color-parchment` locally; (2) **modal scrims** (`bg-ink/60|80` on `fixed inset-0`) forced dark; (3) **`bg-white` cards** -> an elevated dark surface, plus the standard-Tailwind status palettes (red/amber/orange/rose banners) that don't flow through the theme variables. Hardcoded `rgba(44,24,16,…)` ink colours in `base.html`'s inline `<style>` were switched to `rgb(var(--color-ink) / …)` so they flip too. The `dark` class is server-rendered from `dark_mode_enabled(request)` (a Jinja global in `app/main.py`): the account preference (`User.preferences["dark_mode_enabled"]`, carried on `request.state.user` in a real session) is authoritative, with a `dark_mode` cookie fallback (set by `POST /profile`) for logged-out pages and the header-based test-auth bypass, whose synthetic user dict has no `preferences`. **When adding a new dark "chip"/menu/badge that uses `bg-ink text-parchment`, add the `dark-surface` class; when adding a banner in a non-theme palette, add a matching `.dark` override.**

## Running Tests

### Unit tests (fast, run constantly during development)

```bash
python3 -m pytest tests/ --ignore=tests/e2e -v                        # run unit tests
python3 -m pytest tests/ --ignore=tests/e2e --cov=app --cov-report=term-missing  # with coverage
```

Unit tests use an in-memory SQLite database and FastAPI's TestClient (via httpx). No external services needed.

### E2E clicktests (slower, run selectively by feature area)

```bash
python3 -m pytest tests/e2e/ --browser chromium -k "impaired or exported_card"   # PREFER THIS
python3 -m pytest tests/e2e/ --browser chromium -m keepalive                     # a small mark
python3 -m pytest tests/e2e/ --browser chromium                                  # ALL of them (~46 min)
```

Clicktests start a live uvicorn server on a random port with a temp database, then drive headless Chromium via Playwright. Tests are tagged with `pytest.mark` by feature area, documented in `tests/e2e/COVERAGE.md` ("Pytest Marks") and defined in `pytest.ini`.

**Gate on a `-k` filter naming the tests that cover your change, not on a whole mark.** A mark is only a reasonable gate when it is genuinely small. The marks are wildly uneven, and the big ones are not "targeted" in any useful sense - `rolls` alone is **782 of the suite's 1392 tests, 56% of everything**:

| mark | tests | | mark | tests |
|---|---:|---|---|---:|
| `rolls` | 782 | | `skills` | 67 |
| `school_abilities` | 136 | | `roll_history` | 45 |
| `tracking` | 102 | | `character_art` | 32 |
| `advantages` | 67 | | `readonly_rolls` | 29 |

**Never OR several marks together.** `-m "rolls or tracking or pcp or readonly_rolls or roll_history"` is 938 tests and takes ~57 minutes - longer than the full suite, while still skipping a third of it. If you find yourself reaching for a second `or`, you want `-k` instead.

A good gate is seconds to a couple of minutes. For scale: the Impaired-reroll change was fully covered by `test_rolls.py -k "impaired or mid_fight or heal_back or exported_card"` (10 tests, 43s) plus `test_school_abilities.py -k "hida or dragon"` (18 tests, 62s) - 28 tests in under two minutes, versus the 47 minutes `-m "school_abilities or rolls"` cost for no extra signal. Name the test file too when you know it; it skips collecting the rest.

**This is enforced, not just advised.** Selecting more than **100** clicktests fails the run immediately - in ~2 seconds, before the live server or the browser starts - unless you say why:

```bash
E2E_REASON="Reworked base.html, so every page's chrome needs a pass" pytest tests/e2e/ --browser chromium
pytest tests/e2e/ --browser chromium --e2e-reason="..."     # same thing as a flag
```

The reason must be at least 30 characters, is echoed in a banner so it lands in the log, and exists to make you stop and reconsider rather than to keep anyone out. `--collect-only` is exempt, so measuring a mark's size is always free. The limit is `E2E_MAX_TESTS`; the logic is `tests/e2e/selection_guard.py`, wired up in `tests/e2e/conftest.py` and unit-tested in `tests/test_e2e_selection_guard.py`.

The threshold is an absolute count, not a percentage, on purpose: the cost being guarded is wall clock (~3.6s per test), which tracks the count and not the fraction - and a percentage would misfire on `pytest tests/e2e/test_keepalive.py`, which selects 10 of the 10 tests it collected (100%) and is a perfectly good targeted run.

### JS unit tests (pure roll-math helpers)

Pure roll/engine math extracted from the sheet's Alpine layer lives in
`app/static/js/roll_math.js` (no DOM/Alpine deps; exposed as `window.L7RRollMath`
for the browser and `module.exports` for Node). It is unit-tested with Node's
built-in runner - no npm install, no framework, ~0.2s:

```bash
node --test tests/js/
```

**This MUST pass before any deploy** (see the Development Workflow / Deployment
sections). **The server decides every result** (see "Server-side rolls" under Key
Architectural Decisions): a roll's dice, total, hit, wound-check outcome, damage
pool and every state change are Python. `roll_math.js` keeps only what the sheet
shows WITHOUT a round trip - probability charts and averages, pre-roll previews,
and the optimistic display of a +/- button before the server's answer replaces it
(`woundCheckResult`, `attackEffectiveTn`, ...). Do not add result arithmetic
there: put it on the server and let the sheet adopt the answer.

### Coverage Policy

**Coverage must report 100%.** Either write a real test, or add `# pragma: no cover` with a one-line comment explaining why the line is untestable. The pragma forces the "why not" to be deliberate and visible in the diff, instead of hidden in a policy doc that drifts out of date.

Qualifying reasons for `# pragma: no cover` (look at the existing uses for examples):
- **Framework scaffolding overridden by tests** - e.g. `database.py:get_db()`, which the test fixture replaces with an in-memory engine. Testing the real body would just test SQLAlchemy's session lifecycle.
- **First-run-on-old-schema migration branches** - e.g. the `ALTER TABLE ADD COLUMN` paths in `_migrate_add_columns`. Tests use a fresh in-memory DB where `create_all` covers every column, so these branches never fire. Exercising them requires staging a pre-migration schema snapshot, which doesn't catch real bugs.
- **Import-time guards** that raise on malformed static data (e.g. the `SCHOOL_RING_OPTIONS` fallback in `game_data.py`). These fire only if someone mistypes the data at dev time.
- **Defensive `except: pass` blocks** where the failure is non-critical and the trigger is a contrived DB/service injection that doesn't model a real failure mode.

Do NOT use `# pragma: no cover` for:
- Error paths you haven't gotten around to testing (write the test).
- Rarely-hit branches that are still reachable (write the test).
- Permission checks, validation, or any code that guards a security/data-integrity invariant (write the test).

When adding new code, write tests that exercise all branches including error/edge cases (invalid inputs, boundary values, unknown IDs, permission denials). Prefer a real test over a pragma every time you have a choice.

## Development Workflow

New features follow this cycle:

1. **Write failing unit tests (TDD red).** Define the expected behavior in `tests/` before writing any implementation.
2. **Implement the feature.** Write the code to make the tests pass.
3. **Iterate until unit tests pass (TDD green).** Check coverage to ensure all new branches are covered.
4. **Update the clicktest coverage checklist.** Before writing code, add new lines to `tests/e2e/COVERAGE.md` for each interactive behavior the feature introduces (buttons, fields, toggles, conditional visibility, AJAX calls). Mark them `[ ]`. This makes missing coverage visible.
5. **Write clicktests for frontend changes (REQUIRED).** Any feature that touches templates, client-side JS, HTMX interactions, or user-facing workflows MUST have corresponding e2e tests in `tests/e2e/`. Clicktests validate that the full user flow works end-to-end in a real browser - things like AJAX handlers returning JSON instead of rendering a page, redirects landing on the right URL, and interactive UI state (overlays, disabled buttons, tooltips) behaving correctly. These catch bugs that unit tests cannot. Tag new tests with the appropriate `pytest.mark` for the feature area. After writing tests, mark the corresponding lines in `COVERAGE.md` as `[x]` with the test reference.
6. **Run the clicktests that cover your change - and only those.** Prefer a `-k` filter naming them, scoped to the test file when you know it: `pytest tests/e2e/test_rolls.py -k "impaired or exported_card" --browser chromium`. Fall back to `-m <mark>` only when the mark is small (see the table above; `rolls` is 57% of the suite, so it is not a gate). Never OR marks together. Iterate until they pass.

The key distinction: unit tests use TDD (tests first), clicktests are written after the feature works. Clicktests are run selectively, not as part of every iteration loop. **Do not skip clicktests** - if a feature changes frontend behavior, it needs a clicktest. The coverage checklist in `tests/e2e/COVERAGE.md` is the source of truth for what's tested. **After writing clicktests, always update `tests/e2e/COVERAGE.md`** with entries for every new test function. This is required, not optional - every test must appear in COVERAGE.md.

7. **Deploy after UI changes.** Any change that touches the frontend (templates, CSS, client-side JS) should be deployed to Fly.io after tests pass so the live site stays current. **Before every deploy, `node --test tests/js/` MUST pass** (the pure roll-math layer, ~0.2s) - alongside the unit suite and the relevant clicktests.

**Do NOT auto-run the full e2e suite**, and do not approximate it by OR-ing large marks. The full suite takes ~46 minutes on the dev container and is not part of the per-feature loop. The targeted `-k` selection in step 6 is the only e2e gate before declaring a feature done. Only run the full suite when the user explicitly asks for it.

## Git Workflow (Claude commits and pushes)

Claude Code handles git for this project. **After every round of changes** (tests green, clicktests for the touched area passing), commit and push to `main` without asking:

```bash
git add -A && git commit -m "<detailed message>" && git push origin main
```

- **Detailed commit messages.** A one-line summary, then a body explaining what changed and why, which tests/clicktests were run, and any deploy notes. End with `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`.
- **Append-only history.** Never `git push --force` / `--force-with-lease`, never rebase or amend commits that have been pushed, never delete or reset past commits, never delete branches on the remote. If a pushed commit is wrong, fix it with a new commit (`git revert` is fine).
- **Never commit secrets.** `.env` stays gitignored; before `git add -A`, glance at `git status` for anything that looks like a credential or a local DB.
- **Auth:** the remote is HTTPS and pushes authenticate with a fine-grained GitHub PAT (contents: read/write on this repo only). The token lives in `.env` as `GITHUB_TOKEN` and in `~/.git-credentials` (git `credential.helper store`), both outside version control. If a fresh container can't push, recreate `~/.git-credentials` from `.env`:
  ```bash
  set -a && source .env && set +a
  printf 'https://x-access-token:%s@github.com\n' "$GITHUB_TOKEN" > ~/.git-credentials && chmod 600 ~/.git-credentials
  git config --global credential.helper store
  git remote set-url origin https://github.com/EliAndrewC/character-sheet.git
  ```
- Commit identity is set per-repo (`git config user.name` / `user.email`); set it again in a fresh container if `git commit` complains.

## Project Structure

```
app/
  main.py              - FastAPI app entry point, template + static config
  game_data.py         - All L7R rules as Python dataclasses (schools, skills, knacks, etc.)
  database.py          - SQLAlchemy engine, session, Base, get_db dependency
  models.py            - Character SQLAlchemy model
  services/xp.py       - XP calculation engine
  services/sheets.py   - Google Sheets spreadsheet building and formatting
  routes/pages.py      - Full HTML page routes (index, create, view, edit)
  routes/characters.py - Character CRUD + HTMX partial endpoints
  routes/google_sheets.py - Google OAuth2 flow + Sheets export
  routes/gm_api.py     - token-authed read-only JSON API for the GM's tooling
  routes/discord.py    - Discord interactions endpoint (slash commands)
  services/roll_engine.py - server-side dice + result payload (the bot's roller), incl. initiative
  services/void_spend.py  - void limits, draw order, spend + school consequences (server-side)
  services/roll_sessions.py - the sheet's rolls on the server: sessions, their actions, rerolls
  services/tracking_ops.py  - tracking operations (every non-roll change the sheet makes)
  services/attack_rolls.py / wound_checks.py / duels.py / parry_feint.py / special_rolls.py - per-roll rules
  services/tracking.py    - tracking revision check, tracking snapshot, starting a combat round
  services/party.py    - gaming-group party lookup shared by sheet and bot
  services/conversations.py - the GM's open conversation + the /discern-honor lookup
  routes/combat.py     - the combat page (public) + the GM's encounter / NPC / action routes
  services/npc_generator.py - NPC builds from the combat simulator (XP roll, combat share, id mapping)
  services/npcs.py     - NPC characters, encounters, roster, npc_guard
  services/combat_actions.py - NPC attack / parry / damage / wound check / rounds, on the server
  services/combat_math.py    - Python twin of roll_math.js's attack/damage/wound-check arithmetic
  services/combat_view.py    - the GM's tracker state and the allow-listed public state
  services/combat_targets.py - a PC's attack target (TN lock, reveal, reach) and GM-set weapon in a fight
  services/roll_stats.py     - roll averages and distributions for the opt-in statistics modal
  templates/           - Jinja2 templates
tests/                 - Unit test suite (pytest)
tests/shared/          - JSON case tables run by BOTH the pytest and the Node suites
discord-design/        - slash-command requirements (from gm-assistant) + the front-end / concurrency audit
combat-design/         - the GM combat tracker + generated NPCs design, decisions D1-D47 and phase checklist
probability-design/    - roll statistics (averages + probability charts) design, decisions P1-P11
archery-design/        - archery attacks design (rules read-through, decisions A1-A11, GM questions, phase checklist)
tests/e2e/             - E2E clicktests (Playwright)
```

## L7R Rules

The canonical rules live in the `rules/` directory of the GM's `l7r` repo. When this project runs in its dev container that repo is bind-mounted at `/host-l7r-repo`, so read the rules directly from the local filesystem - e.g. `/host-l7r-repo/rules/04-schools.md` - which is faster and more reliable than fetching them over the network. If that mount is not present (e.g. someone outside the GM's setup cloned this repo), fall back to the public GitHub copy at https://github.com/EliAndrewC/l7r/tree/master/rules.

**GM rulings on ambiguous rules text live in the docstring of the code that applies them**, dated and pinned by a test, and per school in `school-features/`. Grep `app/` for "GM ruling" before reading a rule a second way. Two that look alike and must stay separate: `_discordant_blocks_void` (Discordant still allows void on athletics and ring rolls) and `_reroll_fields` (Impaired still suppresses their 10s).

`app/game_data.py` encodes these rules as Python data structures. When rules change upstream, this file needs to be updated to match. The same is true for any campaign-specific supplemental rules; prefer the local container mount when it is available, with the public GitHub repos as the fallback.

## Key Architectural Decisions

- **XP calculation lives only in `services/xp.py` (single source of truth).** The editor no longer recomputes XP in Alpine; it POSTs its current state to `POST /characters/{id}/xp` (read-only, ~250ms debounced) and renders the returned `editor_xp_view()` payload - the footer figures (`spent`/`budget`/`remaining`), per-control "X XP spent" totals (`costs`), and the +/- tooltip marginal hints (`marginal`). The initial paint is seeded server-side via `xp_initial` in the edit route. The published sheet's XP breakdown is server-rendered separately via `calculate_xp_breakdown()`. Trade-off: live edit feedback lags an edit by the debounce + a tiny round-trip instead of being instant - the deliberate cost of removing the former client/server duplication.
- **TemplateResponse uses keyword arguments** (`request=`, `name=`, `context=`) - required by the installed Starlette version.
- **School selection uses `htmx.ajax()` called from Alpine.js** - not HTMX attributes on the select element. This is because the URL is dynamic (includes the school ID) and HTMX attribute-based triggers don't reliably fire from Alpine-managed elements.
- **School ring choice is stored explicitly** because some schools let the player choose their school ring (e.g. "any non-Void"). The `school_ring_choice` field records which ring was actually selected.
- **Knacks start at rank 1 for free** (given by the school). XP cost for knacks only applies for ranks above 1.
- **Dan = minimum school knack rank.** A character's Dan level equals the lowest rank among their three school knacks.
- **New model columns require a migration entry.** When adding a column to any SQLAlchemy model, you MUST also add it to `_migrate_add_columns()` in `database.py`. The production SQLite database on Fly.io persists across deploys - `create_all` only creates new tables, it does not add columns to existing ones. Tests won't catch this because they use a fresh in-memory database each run.
- **Tracking state is guarded by a revision (`Character.tracking_rev`), and whole-state writers must name it.** Every change the sheet makes is now an OPERATION (`POST /characters/{id}/track/op`, `app/services/tracking_ops.py`) or a roll action (see "Server-side rolls"); the tab adopts the snapshot each answers with, and operations compose, so they never 409. **`POST /characters/{id}/track` (the whole-state write) is retired: production answers 404; the clicktest server keeps it as a test-setup seam** (the bridge's `save()` / `setCount()` / `setToggle()` / `saveBankedBonuses()`, and `tests/e2e/helpers.save_tracking`, exist only for tests). `tests/test_client_endpoints.py` greps every template and script for the URLs they call and fails on one that matches no route, the wrong method, or a test-only route like this one (the group page's Unlucky chip silently posted here after the retirement). The history: a sheet tab used to hold a whole copy of the tracking state and post all of it to `/track`, so two writers used to overwrite each other silently (a void point spent from Discord, or in another tab, came back the next time the player clicked anything). `tracking_rev` is bumped by an ORM `before_update` listener (`models._bump_tracking_rev`) whenever a column in `TRACKING_COLUMNS` actually changes - **at the ORM layer on purpose, so every writer participates by existing**: `/track`, Night's Rest, the PCP void refresh, a party member spending a priest's conviction, the Discord commands, whatever comes next. `/track` requires `rev` in the body; a mismatch, or no `rev` at all, is `409 {"error": "stale", "tracking": {...}}` and nothing is written. The tab then `adoptServerState()`s (in `_tracking_js.html` - it rebuilds every counter and every value derived from `adventure_state`, including the dice roller's copies of the banked bonuses) and shows a notice that its last change was not applied; **the player never has to reload**. It adopts rather than retries because its "change" is a whole snapshot, and replaying that IS the bug. `save()` queues exactly one follow-up when a save is already in flight (it used to DROP it). Rules of thumb: **a new column a sheet tab holds a copy of goes in `TRACKING_COLUMNS` (with `active_history=True`, which is what lets the listener tell a real change from a re-sent value) and in `tracking_snapshot()` and `adoptServerState()`**; `money_ledger` is deliberately NOT in it (its routes are item-level, so a revision would only produce false "changed elsewhere" notices); an endpoint that bumps the revision on behalf of the tab that called it should return `tracking_rev` so that tab is not refused by its own action (`/spend-pcp` does; Night's Rest reloads). Unit tests get a current `rev` (and `build_rev`, for `/autosave`) filled in by `tests/conftest.py::_track_like_a_fresh_tab`. Tests about the handshake use `client.request("POST", ...)`.
- **GM XP awards (`/groups/{id}/xp`, `versions.record_gm_xp_award`) write the published snapshot too, as their own version.** Bumping only `earned_xp` would hand every player a "Draft changes" they did not make; publishing the row would apply their pending draft. So the new version is the old snapshot plus the XP, and Discard keeps it. The award moves `build_rev`, so the 409 body carries `earned_xp` and an open editor adopts it when it had not touched the field itself - otherwise "Keep my version" would take the award back.
- **The BUILD is guarded the same way, by a separate revision (`Character.build_rev`), with a different recovery.** The editor autosaves effectively the whole build, so two editor tabs (or a GM and a player who both have edit access) used to overwrite each other silently. `build_rev` is bumped by the same ORM listener (`models._bump_revisions`) whenever a column in `BUILD_COLUMNS` actually changes; `POST /autosave` requires it, and stale or missing is `409 {"error": "stale", "build_rev": N}` with nothing written. **Separate from `tracking_rev` on purpose**: a wound taken on the sheet cannot conflict with an editor tab and must not make one stale. **The editor does NOT adopt the server's state the way the sheet does** - the user may be mid-sentence - so on a 409 it stops autosaving, keeps its text and the unload warning, and asks: "Load the latest version" (reload), "Keep my version" (an ordinary save naming the revision the refusal reported - an informed overwrite, where the old one was silent), or "Decide later" (saving stays paused; a Resolve button reopens the prompt). `GET /draft-diff` names the `build_rev` it describes and `POST /discard` sends it back, so a discard cannot destroy a change that was never listed; `POST /publish` names the revision the tab last saved as. Those two check it only when one is named (they are operations on server state, not whole-object writes). Rules of thumb: **a column autosave writes goes in `BUILD_COLUMNS`** (a test reads the route's source and fails otherwise); **every build-writing request from the editor goes through `_enqueueWrite` and adopts the returned `build_rev`**, or a tab refuses itself (`/set-award-source` runs on a 600 ms timer beside the 1500 ms autosave); an endpoint that moves `build_rev` for the tab that called it returns it; the dark secret is left out of the comparison (autosave can neither read nor write it, so it cannot be lost, and the GM setting one must not throw a conflict at the player's editor). Revert (launched from the sheet) and the legacy form endpoint `POST /characters/{id}` (posted to by no template) are NOT guarded - see `discord-design/audit.md` B2/B3.
- **A handler's read-modify-write is atomic because the body is prefetched (`database.prefetch_body`).** Almost every write route is an `async def` that loads a row, then `await request.json()`, then mutates and commits - and that await used to be a suspension point in the middle of the read-modify-write. `prefetch_body` is a router-level dependency on the `characters`, `pages` and `rolls` routers; Starlette caches the body and awaiting a cached body never yields, so with one uvicorn worker (which SQLite-on-a-volume already requires) everything from a handler's first query to its commit runs uninterrupted. **Put new write routes on one of those routers**, and do not add an `await` (an outbound HTTP call) between a load and a commit on a tracking write path. Operations (append to the ledger, `+1` conviction, PCP) rely on this and must never answer a conflict with a 409 - both operations should succeed; only whole-object writes get a revision check.
- **Rules that must exist in both JS and Python are pinned to ONE table of cases in `tests/shared/*.json`**, read by `tests/js/shared_cases.test.js` and by the pytest suites (void draw order and the 10k10 cap: `void_spend_cases.json`; initiative keep-lowest and the Hiruma / Shinjo / Kakita transforms: `initiative_cases.json` - its action-value cases are Python-only now that the server makes initiative; `combat_math_cases.json`, whose JS side covers only the preview math the sheet still has). Add a case there, never to one suite only. Prefer moving a rule to the server outright and having the browser read the result (`void_limits` and `spend_consequences` are rendered into the sheet from the same call the server enforces) - a second copy is justified only where the sheet must act without a round trip.
- **"Combat roll" is decided once, by roll key, on the server (`dice.is_combat_roll`)** and stamped on every formula as `is_combat_roll`, the same way `void_blocked` is. Attacks of every kind, parry, wound check, `athletics:attack` / `athletics:parry`, feint and iaijutsu (every variant) are combat; skills, bare ring rolls, `athletics:<Ring>` feats, initiative and every other knack are not. Mirumoto 5th Dan ("+10 per void point on combat rolls") keys on it; the amount is `void_spend.combat_vp_flat_bonus`, read by both `pages.py` and `roll_engine`. The sheet's generic roller used to add the +10 to every roll, a Sincerity roll included, because it had no such notion. **A new "on combat rolls" rule should read the flag, not grow its own list.**
- **Server-side rolls (`server-rolls-design/design.md`, complete).** The server rolls every die the sheet shows and applies every state change; the browser keeps the modals, the animation and the charts. The pieces:
  - **Roll sessions** (`app/services/roll_sessions.py`, `RollSession`): `POST /characters/{id}/roll` `{roll_key, request_id, ...choices}` checks, rolls, applies the spends, records the `RollHistory` row, and answers `{session_id, mode, formula, dice, total, payload, history_id, tracking}` plus `attack` / `wc` / `duel` / `action_dice` / `notes` for those rolls. Every roll key is one: skills, knacks, rings, athletics, bless / Xk1 / freeform, initiative, parry, feint, attacks (`attack_rolls.build_attack` turns the modal's inputs into the formula), the wound check (`wound_checks.build_wound_check`), the duel and Kakita 5th Dan (`duels.py`). `request_id` makes Retry safe; on failure the modal shows an error and Retry (no browser fallback, S6).
  - **Actions** (`POST /characters/{id}/roll/{session}/act` `{action, args}`): the closed set in `act()` / `REROLLS` / `UNDOABLE` - raises, Conviction, rerolls (Lucky / PCP / business share one lock; every reroll keeps the bonuses already taken, S3), the school choices, `damage` / `duel_damage` / `kakita_5th_damage` (child sessions, recorded as `<key>:damage`), `wc_resolve`, `precepts_swap`, ... A live session changes the character; a simulated one only itself. The answer carries the rescored dice and total, which the tab adopts (`_adoptSessionAnswer`).
  - **A failed wound check waits for Accept Result while Lucky or a PCP could still change it** (`_wcRerollOpen`, every WC including an iaijutsu strike's; never for an NPC, which has no PCPs - `_isNpc` hides them and `pcp.spend_pcp` refuses). Do not bring back the auto-apply for "nothing discretionary": `wc_resolve` locks the session and every later reroll is refused ("already resolved"), which is how Lucky / PCP on a failed WC silently never worked. Each `rollWoundCheck` resets the per-roll Lucky / PCP flags (the duel strike's used to hide the WC's).
  - **Tracking operations** for everything that is not a roll (see the tracking revision item). One flag definition per area feeds both the sheet's `schoolAbilities` and the server: `parry_feint_flags`, `attack_flags`, `wound_check_flags`, `precepts_pool_flags`, `combat_math.damage_flags`.
  - **Tests:** force dice with `tests/e2e/dice_control.force_dice` (the `X-Test-Dice` header, honoured only under `TEST_AUTH_BYPASS`); a clicktest that sets up state must SAVE it (`helpers.save_tracking`, or the bridge's test-only `save()` / `saveBankedBonuses()` + `whenSaved()`) - state set only on the tab is invisible to the server that makes the roll. Unit tests: `tests/test_roll_sessions.py`, `test_attack_rolls.py`, `test_wound_check_rolls.py`, `test_duel_rolls.py`, `test_precepts_pool.py`, `test_tracking_ops.py`.
- **Character visibility (`Character.is_hidden`).** New characters created via POST /characters start with `is_hidden=True` so the creator can iterate before sharing. Hidden characters are filtered out of the index page list, return 404 from `GET /characters/{id}` for non-editors, and are stripped from party-effect data on other players' sheets - all gated by `can_view_drafts(viewer, owner, owner_grants)`. The flag is **bidirectional**: editors flip it back and forth via the visibility chip in the edit page header (POST `/characters/{id}/show` and `/hide`). Apply Changes does **not** auto-clear the flag; the modal renders an explicit "make visible" checkbox **only while the character is hidden**, and `publish_character(make_visible=True)` clears the flag if checked. The hidden-draft banner above Basics is always shipped in the markup (visibility is bidirectional, so server-side gating would be wrong) but Alpine's `isHidden` flag controls whether it actually paints. The visibility filter is asymmetric: a hidden character does not affect other party members' sheets (party-effect data is stripped for non-editor viewers), but other party members still affect the hidden character's own sheet.

- **Read-only Roll Mode design philosophy (non-editors on someone else's sheet).** Anyone with view access to a published character can interactively walk through every roll on that sheet - initiative, attacks, parries, wound checks, school abilities, posture choices, "spend VP for free raise", "use Lucky for a re-roll", consume conviction / worldliness / otherworldliness, etc. The dice roll, the modals advance through their phases, the result panels render with all the bonuses applied, the read-only banner is visible inside each result. The point is to let players test-drive a character - see what their rolls look like, feel out a school's mechanics - without having to be granted edit access first.

  The hard rule: **no action a non-editor takes can mutate the character's persisted state, AND the sheet's displayed counters must stay anchored to the persisted server values throughout the walk-through.** That means both DB persistence (via the `save()` shim) and local Alpine state are off-limits for non-editor mutations to bridge fields. A non-editor who "spends 2 VP for raises" sees the +10 reflected in the roll total but their VP counter on the sheet stays at the server value. A non-editor who "takes 1 serious wound" sees the modal accept the choice and close, but the sheet's LW/SW counts don't move. A non-editor who triggers a Mirumoto parry doesn't get the auto-granted +1 temp VP. A Lucky reroll for a non-editor doesn't flip `lucky_used`. Banked bonuses don't accumulate. Posture history doesn't extend. **Only an editor's actions update the sheet.**

  **The server makes every roll** (see "Server-side rolls" below): `POST /characters/{id}/roll` is LIVE for an editor and SIMULATE for anyone else, anonymous visitors included (rate-limited) - same code, nothing persisted, and the response's tracking snapshot is the real persisted state. So the non-editor rule holds by construction: a simulated roll's actions change the session, never the character, and the tab only adopts a live answer's snapshot. The `canEdit` gating below still matters for the few things the tab shows before the server answers (optimistic counters).

  Implementation: the bridge (`window._trackingBridge`, defined by `trackingData()` in `app/templates/character/sheet.html`) carries `canEdit` from `viewer_can_edit`. The `save()`, `setCount()`, `setToggle()`, and `saveBankedBonuses()` methods on the bridge early-return for non-editors. Direct field mutations (`t.voidPoints--`, `t.tempVoidPoints += 1`, `t.akodoBankedBonuses.push(...)`, etc.) inside roll-modal handlers must be wrapped `if (t.canEdit) { ... }`; the surrounding modal-local state (`wcRollTotal += 5`, `baseTotal -= 5`, `wcPostRollVpSpent++`, etc.) stays unconditional so the modal still computes and displays the spend's effect on the roll. Tracking-section counter buttons (LW -, SW +/-, VP +/-, Temp Void +/-) are mostly hidden via `{% if viewer_can_edit %}`; LW - stays in the DOM but disabled to keep layout stable; LW + remains clickable and dispatches an event-detail `amount` to `openWoundCheckModal()` so the WC roll runs against the entered scenario amount without ever touching `lightWounds`. New code that handles roll/modal flow must follow this pattern; if you're adding a school ability that grants a temp VP on a roll's success, gate the grant on `t.canEdit`. **When in doubt, ask: "if a non-editor clicks this five times, does the sheet's displayed state change?" If yes, gate it.**

- **Dark Secret is private metadata (`app/services/dark_secret.py`).** The Dark Secret disadvantage's description and the GM-chosen "who knows" are visible ONLY to the character's owner and admins - granted editors and account-level grantees do not qualify, on any page or JSON endpoint. Storage is still `advantage_details["dark_secret"] = {text, player}` where `player` is the discord id of the other player whose character knows (same key as before; the owning player can see the pick but only the GM can change it). Rules: (1) the general autosave path passes incoming `advantage_details` through `merge_dark_secret()`, which discards whatever the client sent for `dark_secret` and carries the persisted entry forward, so an editor can neither read nor clobber it; (2) writes go only through `POST /characters/{id}/dark-secret` (`text`: owner or admin; `player`: admin only, 403 for anyone else who sends the key, must be an existing user other than the owner, null/"" clears); `GET` on the same path is owner/admin-only; (3) `advantage_details_for_diff()` drops the whole `dark_secret` entry, `_snapshot_state()` strips it from every version / `published_state` snapshot, and `_restore_character_from_state()` preserves the live entry - so editing either value never flips the character to Draft, never appears in revision diffs, and survives Discard / Revert; (4) every render site strips it for the wrong viewer: `details_for_viewer()` in the view-sheet, group-summary, and Google Sheets callback routes, `strip_dark_secret()` for the editor's embedded `advantageDetails` (the Alpine layer never holds the secret - it lives in a separate `dark_secret` payload that is blank unless the viewer may see it). The editor shows a click-to-open modal instead of an inline input; `validate_character()` emits soft "not written yet" / "GM has not yet chosen" warnings that never block saving or publishing. **When adding any new place that renders or serializes `advantage_details`, route it through `details_for_viewer()` / `strip_dark_secret()`.**
  - **Dark Secret map** (`GET /groups/{id}/dark-secrets`, admin-only, template `dark_secret_map.html`, geometry in `app/services/dark_secret_map.py`): a single responsive SVG showing who knows whose secret - holders and knowers on a circle with curved knower -> holder arrows (a mutual pair draws as two arcs), a dashed arrow to a "ghost" player node when the knowing player has no PC in the group, and uninvolved characters haloed in a right-hand column. Hover feedback is an Alpine tooltip positioned at the mouse with no delay (the site's CSS tooltips are trigger-anchored and delayed). The GM's Dark Secret chip on the Group Summary links here; for players the chip stays a plain chip because the knower relation is private.

## Professions

A **profession** is taken *instead of* a school - a ronin. There is exactly one profession character type, **"Profession"**, and a profession character draws abilities from every *available* profession and mixes them freely: a wave man who settles in a city picks up a worker's habits, or is taught a ritual by the monks he prays with. `rules/09-professions.md` lists five profession ability sets with ten abilities each and says nothing else about how they work; everything below is a campaign ruling from the GM, recorded in `profession-design/design.md` and `profession-design/priest-and-pooling.md` (the implementation checklists) and `school-features/WaveMan.md` (the rules intent).

- **Availability is three-state**, on `Profession.availability`: `"available"` (abilities are in the pool - Wave Man, Priest, Worker, Merchant), `"preview"` (shown greyed out so players see what is coming, not takeable - none today), `"hidden"` (absent from the UI entirely - Ninja, whose abilities need a separate unlock feature). A boolean cannot say this, which is why the old `selectable` flag went away. **`ProfessionAbility.available` is the same gate one level down**, for an ability held back inside a live profession: the Worker's advanced-skills-as-basic is campaign-specific, so it renders greyed out rather than vanishing. Both gates must pass, which `ability_is_available()` is the single place to decide.
- **A profession character has no school at all** - no School Ring, no school knacks, Dan 0, all five rings 2-5. They are the only character shape like this, which makes them the thing that trips unguarded school-derived Alpine expressions; `test_sheet_js_errors.py` sweeps both a bare and a mixed profession character for exactly that reason. **Foreign school knacks stay available** - with no school of their own, every knack in the game is foreign to them, so this is how they reach counterattack / double attack / lunge / iaijutsu.
- **Abilities are free, and rationed by total XP.** One pick at 150 XP (`starting_xp + earned_xp`, spent or not), plus one more every 15. The allowance is **pooled** over available professions (`profession_ability_allowance()` in `services/xp.py`, the only place the rule lives), and capped at what the pool can supply so nobody is nagged about picks they cannot spend. Wave Man 20 + Priest 10 + Worker 18 + Merchant 20 = 68 picks at 1155 XP. Note a single profession runs out first: Wave Man's 20 are gone at 435 XP, so a character at 450 must branch out.
- **Most abilities may be taken twice; Priest rituals only once** - a ritual is something you were taught, not a knack you deepen. The limit follows the **ability's own profession**, so a twice-taken Wave Man ability sits beside a once-only Priest ritual in the same character. Hence `Character.profession_abilities` is an **id-to-count map**, the editor uses `.btn-pip` steppers, and Priest groups carry an "each may be taken once" chip (an unexplained disabled `+` on a page where everything else goes to 2 reads as a bug).
- **School and profession are mutually exclusive**, and share the editor's one `<select>`. The value is `profession`; `split_school_or_profession()` in `app/services/professions.py` is the only place that is understood and doubles as the allow-list. It **still accepts the legacy `profession:<id>` form** - an editor tab open across the deploy will POST it, and resolving that to "no profession" would wipe the character's abilities. Switching to a profession clears the school ring, school knacks and technique choices; **it deliberately keeps foreign knacks**.
- **Sanitize on write, validate on read.** `sanitize_profession_abilities()` drops unknown ids and anything from a preview/hidden profession, and clamps per-ability counts, but does NOT enforce the XP allowance - going over is a validation *error* so the player can see why, rather than picks silently vanishing. Under-spending is a soft warning that never blocks publishing.
- **The editor shows every visible ability; the View Sheet shows only what was taken**, both grouped by source profession. Thirty greyed-out rows would bury the handful that matter.

### Wave Man abilities

- **Four of the ten are reference text** (W2, W8, W10, and W1's second clause): they change what an *opponent* rolls, which this app does not model. They render as a "tell your GM" line with the numbers filled in for the copy count.
- **W1's attack scope is wider than `ATTACK_TYPE_KEYS`.** It reaches the iaijutsu strike, which that set deliberately excludes so a duel's strike keeps its own rules for every school. Hence the separate `is_wave_man_attack_key()` in `services/dice.py` - **do not "unify" the two**. W1 also spends only the raises it needs, and its raise earns no extra damage dice (they come off the *unraised* total).
- **W5 frees dice, it does not clear the suppression.** Impaired still stops the roll's other 10s; one die per copy is freed, **selected automatically** (every 10 is interchangeable, so there is no picker - unlike the Hida 3rd Dan flow). The freed die chains. It keys on `no_reroll_reason == "impaired"`, which is what keeps it off initiative, the duel strike, and unskilled rolls. **The Discord bot applies W5 too**: the die is auto-selected, so there is no interactive choice for a slash command to skip, and skipping it would make the same roll differ between the sheet and `/etiquette`.
- **W4's rounding runs last**, after every other damage bonus. 15 becomes 18, not 20 - a total already on a multiple of 5 rises by 3.
- **W3's armor clause is deferred**: there are no armor rules anywhere in `rules/`. The only occurrence of "armor" in the whole rules directory is inside that ability.
- The math takes a **copy count**, not a boolean. W1 (miss raises), W4 (damage rounding) and W5 (freed 10s) are applied by the server (`attack_rolls.attack_outcome`, `roll_engine.score_roll`, `roll_engine.roll_dice`); the damage preview's W3 / W9 stay in `roll_math.js` (`tests/js/wave_man.test.js`). The formula-layer abilities (W6, W7) ride `PROFESSION_ABILITY_BONUSES` and reach the bot for free.

### Priest rituals

The Priest *school*'s special ability is "You have all 10 rituals", but **only three of the ten have ever had mechanics** (bless a conversation topic, bless research, and the sick-or-impaired ritual); the other seven are narrative and stay that way as profession abilities, rendered with a "tell your GM" note. See `school-features/Priest.md`.

- **The three are gated on holding the ritual, not on the Priest school.** `priest_bless_topic` and `priest_bless_research` are **separate flags** so a profession character who learned only one gets only that button; each reads `school == "priest" or holds(ritual)`.
- **The sick-or-impaired ritual may target the priest themselves** as well as an ally, for school and profession characters alike. Before this it could not: the blesser list came purely from `visible_party_members`, which excludes the viewing character. **Do not add the self entry by relaxing that function** - it is shared with Priest 5th Dan conviction, Priest 3rd Dan precepts sharing and the party-effect layer generally, and a self entry leaking into those would be a subtle bug. It is built alongside the party list in the `party_priests` block in `pages.py`.
- **The fifth ritual's "commune" shares its name with the `commune` school knack on purpose** - it is the weaker version, rolled with precepts rather than the knack, and limited to detecting influence that is present or nearby. It routes through none of the knack's machinery. Do not "fix" one into the other.

### Worker and Merchant abilities

Almost all of them are **conditional free raises**, declared in `PROFESSION_ALTERNATIVE_BONUSES` and applied in `build_skill_formula` and `build_athletics_formula`. They become "Alternative totals" rows: the condition ("relating to your business", "for feats of strength") is the player's to judge, and the label is the whole gate, exactly as the Streetwise advantage's condition works. A character with many of them will have many alternative rows; that is the intended shape. See `school-features/WorkerAndMerchant.md`.

- **An alternative total is arithmetic on a roll that already happened**, so it can add a number but never dice, and states one number per row. That constraint is why the Merchant's business-experience ability emits **two** rows (plain and contested) and why its extra-dice ability is not a row at all.
- **The Merchant's open-commerce dice are a pre-roll choice.** The commerce tile offers the plain roll and the business roll as separate rows, each with its own void submenu, the way a Ring tile offers a ring roll and its athletics variant. `PROFESSION_ROLL_VARIANTS` is generic. Slash commands stay on the plain roll - `/commerce` has nobody to ask which it is.
- **The Worker's feats of strength / endurance are the second exception** to the rule that `athletics:<Ring>` keys are only emitted for athletics-knack holders. That gate exists because the roll would otherwise duplicate the bare ring roll; a Worker bonus makes it genuinely different, same as the Kitsune Warden's 4th Dan. Without the exception the ability is unreachable.
- **The Merchant's business reroll shares the one-reroll lock** with Lucky and the PCP reroll, in both directions, and is offered on all 18 skill rolls (it is the one Merchant ability naming no skill). Its void spend goes through `deductVoidPoints`, which already early-returns for a non-editor.
- **Money bonuses accumulate into one percentage that multiplies the stipend, applied LAST** (`profession_money_bonus()` in `services/professions.py`, consumed by `compute_effective_status`). Applying it before Household Wealth would multiply the wrong base. It carries its own `stipend_modifiers` entry so the Money tooltip explains it.
- **The ability text is checked against the rules file by a test.** `rules/09-professions.md` has been reworded twice mid-build (the Wave Man's third ability, then five Worker/Merchant ones), so `test_stored_ability_text_matches_the_rules_file` parses the markdown at test time. It skips when `/host-l7r-repo` is not mounted.

Clicktests for all of the above are `tests/e2e/test_professions.py` (mark: `professions`).

## GM combat tracker and generated NPCs

The design, every GM decision (D1-D47; D46-D47 are building NPCs from Obsidian Portal characters) and the phase checklist are in `combat-design/design.md`; this is the production summary.

- **One public page per group, `/groups/{id}/combat`**, linked from the group page. The GM (logged in as admin) gets the tracker; everyone else, logged in or not, gets the public view. The public view is rendered from `combat_view.public_state()`, built field by field from an allow-list: NPC name, wounds, whether it is down, its SPENT action dice with their values (spent dice are public; a die spent, unspent and spent again is one die) plus a "?" die for each action known from earlier rounds (`EncounterNpc.spent_by_round`, noted by `fight_log.note_dice_replaced` before any initiative replaces the dice; known = the most spent in any earlier round), its TN to be hit once it has been attacked (a PC picked it as a target, it has wounds, or it has parried, this fight), whether it is Impaired (an orange SW count with a tooltip, the same in both views), and its next action once a PC in the fight knows it (`next_action`, with who knows it: a Kakita 3rd Dan with a striking line to it, a Kitsuki 4th Dan; GM 2026-10-27: what a PC knows, the table sees); every visible PC's wounds, Impaired and remaining action dice. **Never** an NPC's rolls (D34: unspending a die takes its action back, a shown roll would not; the fight log is the GM's), its unspent dice (beyond that known next action), void, phases, remaining actions, stats, or how a total was reached. `tests/test_combat_actions.py` pins the key sets - a new field there must be a deliberate decision. The page polls `/combat/state` every 4s and redraws only when `rev` moves. **`?view=player`** gives the GM the public view in that one tab (the header's "Player view" opens it in a new tab, for screen sharing); the page and its poll both serve `public_state()`, and that tab keeps polling while hidden.
- **NPCs are real `Character` rows (`is_npc`), built by the combat simulator.** `npc_generator.build_npc()` calls the simulator's `generate_template` (its per-school XP progression is used as-is - never re-derive it here) and only translates ids. The GM gives earned XP (on top of 150) as an exact value or a base + 5 x an exploding d10, and a combat-share target; each NPC draws its share as target + one real character's deviation from the median (`game_data.NPC_COMBAT_SHARE_SAMPLES`, regenerated by `analysis/xp_profile_ranges.py --npc-combat-shares`, clamped to the measured min/max). The rest of the XP is left unspent, on purpose. Guard tests fail if the simulator grows a school this app cannot map, or if an offered school's knacks / ring disagree with `game_data` (the simulator's Hiruma Scout still has counterattack where the rules now have lunge; `SIM_KNACK_RENAMES` maps the ranks across, by GM ruling that its progression is still good).
- **An NPC never reaches a player.** Its `gaming_group_id` stays NULL (every group / party / Discord query excludes it by construction) and `npc_group_id` names its roster's group. `npcs.npc_guard` is a router dependency on every router with `/characters/{char_id}` routes and 404s an NPC for anyone but an admin; a test fails if a `{char_id}` route is registered without it. The home page filters `is_npc`; `/api/characters` and `/api/rolls` include NPCs flagged `is_npc` (gm-assistant counts their names as used). `tests/test_npcs.py::test_every_character_listing_site_is_classified` fails when a new character-listing query appears - decide how it treats NPCs and add it there.
- **Players drive their own PC's action dice from the combat page.** A PC the viewer can edit comes in the public state with `mine: true` and its whole dice (spent included); its dice open the same roll overlay, and "Roll initiative" opens the sheet's own initiative menu there (`?initiative=1`); a Kakita's kebab offers its phase-0 interrupt and 5th Dan contest (`?kakita=interrupt|5th`, greyed out outside phase 0; `school-features/KakitaDuelist.md`). The overlay route is `GET /groups/{id}/combat/roller/{who}`: an NPC in the fight for the GM, a visible PC for the GM or anyone who can edit it, 403 otherwise. A PC's attack modal does not get the NPC overlay's PC Target picker; it gets the fight's target step instead (next item). The GM's own Player-view tab gets `mine` on EVERY PC, so a screen share shows each player where they can click (GM, 2026-11-01). **"Set value"** in the sheet's die menu (`action_die` op `set_value`, 1-10, editors only, dice kept in order) matches physical dice, on the sheet and the combat page alike.
- **A PC's attack target and weapon** (`services/combat_targets.py`, D35-D38). During a fight a PC's attack modal opens on "who are you attacking?" (`atkPhase === 'target'`, fed by `GET /groups/{id}/combat/fight/{pc_id}`, GM or an editor of the PC): melee / athletics list only NPCs within striking distance, an arrow any NPC still fighting. A TN is sent only once players know it (`combat_view.tn_known`: `EncounterNpc.tn_revealed`, wounds, or a parry) - never an unknown TN or the Parry behind it. Choosing an unknown one POSTs `.../reveal`, which the public page then shows. **The server owns the number**: `lock_target` (called by `make_roll`) puts the NPC's real TN into the attack whatever the request said (`build_attack` picks melee / athletics / an arrow's base TN) and a live roll reveals it; the damage action ignores a TN correction on such an attack. The GM sets a PC's weapon dice for the fight from the PC kebab (`POST .../combat/weapon`, `Encounter.weapons`, seeded from the previous fight); `lock_weapon` (called by `act_on_roll`) rolls attack damage with them. Reach is list-only, not refused by the server. **Iaijutsu duels** (D39): the GM marks whom a PC duels from the PC kebab (offered only for a PC holding the iaijutsu knack, school or foreign: `has_iaijutsu`, the GM pcs' `iaijutsu`; `set_duel` refuses the rest) (`POST .../combat/duel`, `Encounter.duels`, shown on both cards in both views); the fight answer's `duel` gives the duel modal the NPC's starting TN in place of the XP input, `lock_duel` judges the strike at that TN + 5 per `opponent_focuses`, and `add_stance` (after a live `knack:iaijutsu:evaluate` roll or action) answers `stance`: exactly what that roll revealed about the NPC. **The phase** (D40-D43): the GM moves `Encounter.current_phase` (0-10, `POST .../combat/phase {"delta"}`, "New round" resets it to 0); `lock_phase` (in `make_roll`) makes a PC's attack in the fight use it (Kakita 3rd Dan, Shinjo, archery hold, Doji 4th Dan) and fills Kakita's defender phase from the target's next action when the PC may know it (`knows_next_actions`: Kakita 3rd Dan in striking range, Kitsuki 4th Dan anyone); `posture_phase_refusal` (in the track-op route) stops a Mantis declaring a posture ahead of the fight; a Priest's per-phase blessing is `Encounter.phase_choices` (`POST .../combat/fight/{pc}/blessing`); `phase_abilities` puts this phase's posture / blessing on each PC in both state payloads. A Kitsune Warden 3rd Dan performs rituals for a 3rd Dan free raise (`special_rolls.kitsune_rituals` / `ritual_costs_a_raise`, D44): its phase blessing is `optional` (shown only once made), and its bless rolls carry `ritual_raise_cost`. `lock_act_phase` makes a Shinjo parry's `shinjo_phase` action use the fight's phase (D45). Tests: `tests/test_combat_targets.py`.
- **NPC rolls use the sheet's OWN roller - one implementation.** The combat page draws an NPC's dice with the sheet's die icon (`partials/sheet/action_die_icon.html`); clicking one, or "Took damage", lays the **NPC roll overlay** (`GET /groups/{id}/combat/roller/{who}`, template `combat_npc_roller.html`) over the page in a full-window transparent iframe: the sheet's die menu (`action_die_menu.html`) at the clicked die, or its light-wounds modal (`lw_plus_modal.html`), with the sheet's whole roller (`roller.html`, `_roll_data.html`, from the same `pages.sheet_context()` as the sheet) behind it. An iframe because the roller is one character per window (`window._diceRoller` / `_trackingBridge`). It posts `l7r-npc-roller-closed` when nothing is open; the page removes it and refreshes. **Do not rebuild combat dialogs on the combat page** - a new roll feature belongs in the sheet's partials and reaches NPCs for free. The rolls go through the ordinary roll routes, and `services/fight_log.py` (hooked into `make_roll`, `act_on_roll` and `track_op`) turns an NPC-in-a-fight's attacks (any live roll with an `attack` block, plus its target from the attack modal's Target picker, which appears only where `#combat-targets` exists, and later its damage), parries (outcome from the TN the sheet now sends) and feints into `EncounterAction` rows (a die marked spent by hand is not an action: the spent die itself is what players see); a post-roll rescore moves the row's total and outcome. `combat_actions.py` keeps only rounds, initiative and the GM's corrections. **Nothing is ever written to a PC**: the player parries on their own sheet and enters their own wounds. The GM owns every NPC, so their rolls are recorded (`roll_history`), and `/groups/{id}/combat/rolls` shows every roll made during a fight.
- **Advantages and disadvantages** ride a generate row as `traits` (`npc_generator.normalize_traits`; also kept in `npc_generation["traits"]` so a rebuild keeps them). They are paid for the way the combat share was measured: disadvantages raise the budget as on the sheet, combat advantages (`xp.COMBAT_ADVANTAGE_IDS`, combat specializations) come out of the combat share, the rest out of the unspent remainder (shrinking combat only when they do not fit). **Recorded stats** (`recorded`, `match_stat_lines`: an NPC's "NPC numbers" already used in play) cost no extra XP: they lead the simulator's build order, non-combat ones come from the unspent remainder, and they come out EXACTLY as recorded (the school's later entries for them are capped; a build short of one or over it is refused). A recorded School Ring is its final value, 4th Dan raise included: it is bought one rank short, and a record of 3 on a 4th Dan build is refused (issue #3). `match_trait_lines` turns Obsidian Portal's one-trait-per-line GM info into ids and hands back the flavor lines ("squinty") untouched.
- **Standing order and the line** (D49): both sides stand in one line, shoulder to shoulder. A card's `slot` (in both state payloads) is its top in half-card steps, a card is two steps tall, so an NPC at slot 1 stands between the PCs at 0 and 2 (`npcs.line_slots`; no two cards of a side overlap, empty steps are removed; nothing saved = each side stacked from 0). On a wide screen the arena is ONE grid, the sections are `display: contents`, and each card's `grid-row` is set by inline style from its slot (`cardStyle`; a built class name would be purged); the GM drags a card by its grip (pointer events, no library) to a half step, `combat_line.js` pushes the cards below it down, and `POST /groups/{id}/combat/order` `{slots: {pcs: {id: slot}, npcs: {...}}}` saves it (`npcs.set_line` checks and compresses the same way; each side's order follows). On a phone the sides stack and the drag only reorders (`{side, ids}`, which keeps that side's places). Kept in `Encounter.standing_order`; both views follow it (`npcs.in_standing_order`; anyone who joins later goes last). No mechanical effect yet.
- **Headshots** (D48): every card's `headshot` (both views) is the character's art, memoized per S3 key for a day (`combat_view.headshot`: a presigned URL differs on every call, so the 4s poll would refetch every image). New art moves `rev`. An NPC from an Obsidian Portal row gets that record's portrait as its own art after generate commits (`npc_art.headshot_from_op`, URL from gm-assistant's `avatar_url`, never the browser), and the NPC kebab's "Headshot from Obsidian Portal" does it for older NPCs, looked up by name.
- **Striking distance:** undirected PC <-> NPC pairs in `Encounter.reach` (`POST .../combat/reach` `{pc_id, npc_id, on}`; set from "Can strike" checkboxes in either card's kebab), drawn as curves across a strip that opens between the columns (`drawReach` in `combat_page.js`, an SVG redrawn on state change, resize, card resize and drag; theme colours go in `style`, since SVG attributes do not resolve `var()`). The GM clicks a line to remove it. Marking an NPC Down or Dead (`npcs.set_status`) clears its lines; the GM can redraw one. Narrow screens stack the columns, so cards say "Can strike: ..." instead. `Encounter.show_reach` (the header's "Striking lines" switch, `POST .../reach-visible`) hides them everywhere; players get `reach: []` while it is off.
- **One fight per group** (`Encounter`); "New round" rolls initiative for the NPCs only. Ending a fight keeps its NPCs in the roster; bringing one back heals and rests it and can add gained XP (re-generated through `never_below`, since some simulator lists are not monotonic between tiers). At 2 x Earth serious wounds the GM picks unconscious or dead.
- **Backport to Obsidian Portal** (issue #4, `services/npc_backport.py`): after generate, rebuild, a rename to a new name, and bring-back with gained XP, the route sends the NPC's final stats (rings, attack, parry, every skill / knack at 1+) to gm-assistant's `POST /api/npc-numbers` (same URL and token as names), which merges them into the NPC's "NPC numbers:" block. **Only after `db.commit()`**: a slow or failing gm-assistant can never block or undo the NPC. Each route answers a `backport` list of `{name, status, message}` (`written` / `unchanged` / `no_record` / `ambiguous` / `failed`, plus `off` when unconfigured) and the combat page shows it, `no_record` / `off` quietly.
- **From Obsidian Portal** (D46-D47, `services/op_characters.py`): a builder row's "From Obsidian Portal" field takes a character link or name, asks gm-assistant's `GET /api/op-character` (same URL and token as names) through `GET /groups/{id}/combat/op-character`, and fills the row: the NPC type from the school line and tags by the GM's conventions (`npc_type_for`; a school it cannot map, or an Imperial, leaves the type blank and Generate refuses until the GM picks one), the exact earned XP with no extra roll, one NPC under its OP name, traits (`match_trait_lines`) and NPC numbers (`match_stat_lines`). **Everything OP's free text did not match is shown as "Not used"** - a few records' first GM-info paragraph is roll notes, not traits - so the GM reviews before generating. An ambiguous name lists the candidates to click.
- **Names** come from gm-assistant's `GET /api/names` (`services/npc_names.py`; male only, peasant pool for Wave Men, samurai-eligible otherwise), fetched BEFORE a generate request touches the database. Any failure - unset `GM_ASSISTANT_URL` / `GM_ASSISTANT_NAMES_TOKEN`, asleep past the 12s timeout, an error - falls back to "Wave Man 1..N".
- **Simulator dependency:** editable install locally; deploys bundle the simulator checkout's committed `HEAD` (`scripts/deploy.sh`, which also passes the commit as `SIMULATOR_COMMIT`), exactly as every other file in the image comes from this machine. Uncommitted simulator edits never ship. Each NPC records the simulator commit that built it (`npc_generation.simulator`).
- Tests: `tests/test_npc_generator.py`, `tests/test_npcs.py`, `tests/test_combat_math.py`, `tests/test_combat_actions.py`; clicktests `tests/e2e/test_combat.py` (mark `combat`).

## Archery attacks

Design, the GM's answers (Q1-Q8) and the checklist: `archery-design/design.md`. Anyone can shoot; it is the roll key `archery`, an attack type (`attack_variant: "archery"`) made in the attack modal's archery mode (`atkIsArchery()`), not a modal of its own - every post-roll block reaches it. It is reached from the Attack row's choice menu (Melee Attack / Archery Attack, plus Athletics for a Togashi; there is no separate Archery row) and from an action die's menu. Clicktests open it with `helpers.open_melee_attack` / `open_archery_attack`.

- **Every attack type's bonuses stack** (`dice.build_archery_formula`): the attack formula plus the 1st / 2nd Dan bonuses keyed to `ARCHERY_STACKED_KEYS` (double attack, counterattack, iaijutsu - **never lunge**, GM), plus the iaijutsu rank as a flat. The rules' Kakita 4th Dan example is a test. Kakita 4th Dan's +5 damage reaches arrows too.
- **The server builds the TN and the action bonuses** (`attack_rolls._archery`): TN from parts (`combat_math.archery_tn`), +1 per phase held counted from the later of the die and `adventure_state.archery_last_arrow_phase` (in `PER_ROUND_STATE_KEYS`), +5 per extra die, which a live roll spends. The modal's preview uses the `roll_math.js` twins (shared cases in `combat_math_cases.json`).
- **Damage is two rolls** (A12): `arrow_table` on the attack session rolls the d10 as a child session (`archery:table`, no history row) that takes only Lucky / a PCP reroll (`_arrow_table_guard`); then `damage` (`_arrow_damage`, refused until the table is rolled) reads that die and picks 10k2/4/6/8 from odds each 5 of excess shifts; past 45, raises. The modal keeps the attack session id (`atkArrowAttackSessionId`) for the damage and rerolls the table outside the generic reroll path, so the attack's history row is never touched. **Ability damage dice are never added to it**: each is 5 excess (Bayushi: 10 per void point). Serious wounds (1, +1 with double attack, -1 on a failed parry) ride the payload (`serious_wounds`), which a history PATCH cannot change (`rolls.ARROW_DAMAGE_KEYS`). Nothing is written to the target.
- Tests: `tests/test_archery.py`; clicktests `tests/e2e/test_archery.py` (mark `archery`).

## Night's Rest records and the GM Rest page

- **Every Night's Rest is a `RestEvent` row** (`models.RestEvent`), written by `nights_rest.perform_nights_rest` - the ONE entry point for both the sheet's button and the GM page; never call `apply_nights_rest` from a route directly or the rest goes uncounted. It is recorded for every actor, the GM included (unlike rolls, `should_record_roll`), and a rest that restores nothing still counts (the sheet's "nothing to restore" dialog has "Rest anyway").
- **Not a `roll_history` row on purpose**: a rest has no dice, so it must not reach `/api/rolls` (gm-assistant), the dice card or the statistics. The Roll History page merges rests into its list (`kind: "rest"`, keyed `rest-<id>`), with no Hide, note, or details modal - players count them.
- **The in-game night** (`RestEvent.game_month` / `game_day`, optional, both or neither): the sheet's two Night's Rest dialogs and the GM Rest page carry a picker (`partials/rest_date_picker.html` + `static/js/rest_date.js`, a nested Alpine component writing its parent's `restMonth` / `restDay`) with month / day dropdowns, a "Next night" button (the night after the latest DATED rest: the character's on the sheet, the group's on the Rest page) and a line naming the previous rest (`nights_rest.rest_calendar_state`). Rokugan's year is 12 x 30 days (`services/game_calendar.py`). **The labels come from the Festival Calendar in `/host-l7r-repo/setting/l7r.md`**, committed as `app/data/rokugan_calendar.json`; when that file changes, `test_committed_calendar_matches_the_setting_notes` fails until you rerun `scripts/generate_rokugan_calendar.py` and commit the JSON.
- **`/groups/{id}/rest`** (admin, linked "Rest" in the Group Summary nav) shows each visible PC's rests from the last `REST_RECENT_DAYS` (8: last week's session and this one) and what a rest would restore now; `POST /groups/{id}/rest/apply {"char_id": int|null}` rests one or everyone. Only rests from 2026-10-26 on exist; earlier ones were never recorded.
- Tests: `tests/test_rest_events.py`, `tests/test_game_calendar.py`, `tests/js/rest_date.test.js`; clicktests `tests/e2e/test_rest.py`.

## Roll statistics (opt-in averages and probability charts)

Design and decisions P1-P11: `probability-design/design.md`. A per-viewer setting (`User.preferences["roll_stats_enabled"]`, Profile > Roll Settings, off by default) shows an average beside every roll and opens a statistics modal (`partials/sheet/roll_stats.html`, badges from `_roll_avg.html`).

- **The server computes every number** (`app/services/roll_stats.py`, `GET /characters/{id}/roll-stats?key=` and `/roll-stats/averages`); the modal only draws. Void is applied by `roll_engine.formula_with_void`, the same function a real roll uses.
- **Tables, never simulation at request time.** Ordinary rolls come from `app/data/probabilities.py`; the three abilities that change a curve's shape (Shosuro 5th Dan, Hida 3rd Dan, Merchant 5th Dan) from `app/data/roll_shapes.json`, regenerated by `scripts/generate_roll_shapes.py` (fixed seed, about a minute). **Change a reroll rule or the sheet's Hida pre-selection, regenerate the file.** The generator uses 4 workers on purpose: one per core tripped the dev containers' shared memory cap.
- Post-roll flat bonuses are notes, not chart (P3). A new post-roll bonus field on the formula belongs in `roll_stats.notes()`.
- **`/probabilities`** is the generic page (plain XkY, no character, public). Its chart and the sheet's modal share `_roll_chart.html` and `static/js/roll_chart.js`; every roll modal's "⋮" menu links to it (`pcp_kebab`, `chart=False` only for the Void Points row).
- Tests: `tests/test_roll_stats.py`; clicktests `tests/e2e/test_roll_stats.py` (mark `roll_stats`).

## Google Sheets Export

Users with edit access can export a character to a Google Sheet from the edit page. The "Google Sheets" dropdown in the sticky bottom bar has "Export to Google Sheets" and (if previously exported) "View in Google Sheets".

### How it works

The export uses a one-shot Google OAuth2 flow - no refresh tokens are stored. Each export requires the user to sign in with Google:

1. User clicks "Export to Google Sheets" on the edit page
2. `GET /auth/google/export/{char_id}` renders an HTML page that redirects to Google's consent screen (the page also pings `/auth/google/keepalive` every 5 seconds to prevent the Fly machine from auto-stopping)
3. User authorizes on Google's consent screen (scope: `drive.file` only)
4. Google redirects to `GET /auth/google/callback` with an auth code
5. Callback exchanges the code for an access token, loads the character, builds a 5-tab formatted spreadsheet via the Sheets REST API, and redirects back to the edit page with a success banner

### Key constraints

- **No `google-api-python-client` library.** It loads the full API discovery document into memory and OOMs on the 256MB Fly machine. Instead, `app/services/sheets.py` makes direct HTTP calls to `https://sheets.googleapis.com/v4/spreadsheets` using `httpx`.
- **No stored tokens.** The Google OAuth consent screen is in "testing" mode (avoids Google's $4,500+ verification process for restricted scopes). Refresh tokens expire after 7 days in testing mode, so we don't bother storing them - each export is a fresh OAuth round-trip.
- **Test users must be added manually** in the Google Cloud Console under APIs & Services > OAuth consent screen > Test users. Only listed emails can authorize.
- **`drive.file` scope only.** This restricts the app to files it created - it cannot see or modify the user's other Drive files. Do not add the `spreadsheets` scope (it grants access to all of a user's sheets).
- **Keepalive page.** The export entry point renders an HTML page (not a server-side redirect) that pings the server while the user is on Google's consent screen. This prevents Fly's `auto_stop_machines` from killing the machine before the callback arrives.

### Spreadsheet structure (5 tabs)

Each tab has its own column widths. Formatting uses `batchUpdate` with dark red (#8b0000) section headers, alternating row colors, and frozen title rows.

1. **Character Sheet** - identity, rings, derived stats, combat skills, knacks, status, techniques
2. **Skills** - grouped by category (social/knowledge, basic/advanced), with roll formulas
3. **Advantages & Disadvantages** - with detail text, campaign items marked
4. **XP Breakdown** - itemized spending per category with totals
5. **Notes** - rich-text sections stripped to plain text

### Future: update in place

`Character.google_sheet_id` stores the spreadsheet ID of the most recent export. This enables a future feature where re-exporting updates the existing sheet instead of creating a new one. The `drive.file` scope grants access to files the app previously created, so re-authenticating gives access to the old sheet.

## Character Import

Players can import an existing character sheet into the app rather than re-entering it by hand. The importer accepts almost any document format, extracts structured fields with Gemini, and produces a Draft the user reviews before clicking Apply Changes. The full design lives in `import-design/CLAUDE.md` (with an implementation-tracking checklist in `import-design/design.md`); this section is the production summary.

### How it works

1. From any logged-in page, the "New Character" nav dropdown offers "Import a character", which routes to `GET /import`.
2. The user uploads a file or pastes a URL (public Google Doc, public Google Sheet, or arbitrary HTTP(S) URL).
3. `POST /import` validates the request, enforces the per-user rate limit, and dispatches an async job in an in-memory worker (see `app/services/import_jobs.py`). The route redirects to `/import/progress/<id>` immediately.
4. The worker runs the full pipeline:
   - **Ingest** (`import_ingest.py`): libmagic-based format detection, per-format text extraction, PDF multimodal fallback flag.
   - **Fetch** (`import_url.py`): SSRF-hardened URL fetcher with DNS-resolve-and-check, Google Docs/Sheets export rewriting, private-doc redirect detection.
   - **Extract** (`import_llm.py`): Gemini structured-output call with flash-primary / pro-fallback logic, multimodal PDF path via `pypdfium2`.
   - **Resolve** (`import_match.py`, `import_validate.py`): fuzzy-match "as written" strings to canonical IDs, clamp numeric fields, split advantages into base-vs-campaign lists, cross-check school knacks.
   - **Reconcile** (`import_reconcile.py`): recompute XP via the existing engine, compare to source-stated totals, build the Import Notes section.
5. The progress page polls `/import/status/<id>` every 1.5s. On success the browser redirects to the Draft's edit page; on failure the progress page shows the error banner plus a retry link.
6. The edit page for the imported Draft shows an amber "This character was imported" banner that disappears after Apply Changes.

### Key constraints

- **1 MB upload cap.** Enforced before any extraction work. Character sheets are small documents; anything larger is almost certainly not one.
- **Multi-character documents are rejected**, not silently picked-from. The user is told to split the document.
- **Never stored.** The importer does not save a copy of the uploaded file or the fetched URL content anywhere - not on the persistent volume and not in S3 backups.
- **Character art is never imported**, even if embedded or linked in the source. Image handling is reserved for a separate future feature.
- **Public Google Docs / Sheets only.** We do not OAuth for import; the document must be shared "Anyone with the link". Private documents surface a dedicated instructions banner rather than a generic error.
- **XP is recomputed from stats, never trusted from the source.** Source-stated totals are compared and any discrepancy is flagged in Import Notes.
- **Drafts only.** The importer always saves `is_published=False`. The user must click Apply Changes to create the first version.

### Gemini model fallback

The pipeline calls `GEMINI_MODEL_PRIMARY` (default `gemini-2.5-flash`) first. If the extraction result looks too sparse (name and school both empty, OR every ring null, AND the model did not self-report `not_a_character_sheet=true`), the pipeline retries once with `GEMINI_MODEL_FALLBACK` (default `gemini-2.5-pro`). The Import Notes section records which model produced the final result and whether the fallback fired.

Per-field re-extraction (`extract_single_field`) is available as a primitive for future use; the current orchestrator relies on the main call + model-upgrade retry only.

### Rate limit + kill switch

- **Rate limit:** per-user, 10 successful imports per 24 hours. Counted by looking for characters owned by the user whose sections include the Import Notes label and whose `created_at` falls in the last 24 hours. No extra schema.
- **Kill switch:** `IMPORT_ENABLED` gates both the `/import` route (503 "temporarily unavailable" banner when off) AND the navbar's "New Character" dropdown (collapses to a single submit button with no Import option or `/import` link when off). **The default is `false` (fail-closed)** - a missing env var keeps the feature disabled so an incomplete .env or unset Fly secret can't silently re-enable it. Set `IMPORT_ENABLED=true` explicitly to turn it on. The flag is read at request time by both the route and the template, so toggling it doesn't require a restart. Test fixtures opt in: `tests/test_import_routes.py` has an autouse fixture that sets it true, and the clicktest live server in `tests/e2e/conftest.py` also sets it true.

### Env vars and Fly secrets

The pipeline reads these env vars. Production secrets go in Fly:

```bash
fly secrets set GEMINI_API_KEY="AIza..."
# Models are optional; set only if you want to override the defaults.
fly secrets set GEMINI_MODEL_PRIMARY="gemini-2.5-flash"
fly secrets set GEMINI_MODEL_FALLBACK="gemini-2.5-pro"
```

Everything else (`IMPORT_ENABLED`, `IMPORT_RATE_LIMIT_PER_DAY`, `IMPORT_MAX_UPLOAD_MB`, timeouts, PDF caps) has production-safe defaults and does not need to be set explicitly. See `.env.example` for the full list.

For local dev, the same vars go in `.env`. For e2e tests, the harness sets `IMPORT_USE_TEST_STUB=1` in the subprocess env; that short-circuits the real Gemini call in favour of canned responses based on document content markers. Never set that in production.

### Key architectural decisions

- **No `google-generativeai` SDK.** The pipeline makes direct `httpx` calls to `https://generativelanguage.googleapis.com/v1beta` - same pattern as `app/services/sheets.py` and for the same reason (SDK startup cost on a 256MB machine).
- **LLM output is schema-constrained.** Gemini's `responseMimeType: application/json` + `responseSchema` means the model physically cannot emit free-form text, function calls, or tool calls. This is the primary defense against prompt injection in source documents; the sanitizer layer is belt-and-braces.
- **Async worker, in-memory registry.** Jobs live in a process-local dict keyed by UUID, reaped 10 minutes after completion. Good enough for the current single-machine Fly deployment; would need a Redis-backed registry if we scaled past one machine.
- **"As written" strings stay raw through the LLM call.** The LLM returns `"name_as_written"` fields like `"Crane Duelist"`; Python fuzzy-matches against `game_data.py` in Phase 5. This keeps the LLM's context small and catalog drift out of the prompt.
- **No new DB schema.** The Import Notes section stores provenance and the rate-limit counter reads from the `sections` JSON column. A copy of the uploaded document is never persisted.

### Future work

- Per-field re-extraction driver (the primitive exists; no caller yet).
- Image-file direct imports (deferred to a separate workflow).
- `.sxw` (pre-fork OpenOffice) fixture (extractor code path exists; no real sample to test against - see `tests/import_fixtures/happy_path/DEFERRED.md`).
- Cross-machine job registry if we scale beyond one Fly machine.

## GitHub issues (issue watch)

Sessions in other containers (gm-assistant) coordinate with this one through GitHub issues. "Please
implement <issue URL>" means watching the issue until it is closed; the procedure is "Working a
GitHub issue" in the shared user-level `~/.claude/CLAUDE.md`, and the tool is
`~/.claude/hooks/issue_watch.py` (source and tests: `webapp/l7r/issuewatch.py` in gm-assistant).
This repository opts in with `.claude/issue-watch.json` (agent `character-sheet`, token
`GITHUB_TOKEN` from `.env`, which needs Issues read/write); it is tracked on purpose - without it the
tool refuses to start here.

## GM read-only API and Discord integration

A token-authenticated, read-only JSON surface (`app/routes/gm_api.py`, mounted at `/api`) that
lets the GM's out-of-band tooling - the `gm-assistant` REPL,
<https://github.com/EliAndrewC/gm-assistant> - pull roll history and rank lookups across ALL
characters in one call. It changes nothing about what the app records or how players use it.

### Why it exists

Players post their rolls into Discord, usually as the dice-card PNG the "Copy roll image" button
produces. That PNG is rendered FROM a `roll_history` row (`app/services/dice_card.py` draws
`RollHistory.payload`), so it is a lossy copy of structured data this app already holds. The REPL
reads the Discord channel with a bot token (message author's discord id + message timestamp) and
joins that against `GET /api/rolls` (`actor_discord_id` + `updated_at`, within a few minutes) to
recover the exact roll, character and skill - no OCR. Crucially, an attachment's FILENAME cannot
identify a roll card (a clipboard paste is `image.png`, and so are the memes in the same channel),
so **the join is the detector**.

`GET /characters/{id}/rolls` does not fit: it needs a browser session belonging to an editor of
that one character, so a poll would cost one authenticated call per PC per tick.

### Endpoints

- `GET /api/rolls?since=<ISO-8601 with offset>&limit=<n>&group=<gaming_groups.id>` - rolls across
  every character, **ascending by `(updated_at, id)`**, with a `more` flag; page by passing the
  last row's `updated_at` back as `since` (the bound is inclusive, so the client de-duplicates by
  `id`). `limit` defaults to 200, caps at 1000. `group` is a convenience - every row already
  carries `gaming_group_id`.
- `GET /api/characters` - every character with `id`, `name`, `owner_discord_id`,
  `editor_discord_ids`, `gaming_group_id` / `gaming_group_name`, current `skills` and `knacks`,
  a `current` block of LIVE state (`void_points`, `temp_void_points`, `worldliness_void_remaining`,
  `void_max`, `void_spend_cap`, `light_wounds`, `serious_wounds`, `action_dice`, `tracking_rev`),
  plus the `gaming_groups` list. `tracking_rev` moves whenever any of that changes, so a poller can
  detect "nothing happened" with an integer compare. Needed because a hand-typed roll never touches `roll_history`, so
  the Discord message author is the only handle on it, and because contested rolls are scored
  partly on the opponent's rank. These are the ranks NOW, not as of a past roll.

### Key decisions

- **Auth is a single shared secret in `ROLL_QUERY_TOKEN`**, compared with `hmac.compare_digest`
  and accepted ONLY from `Authorization: Bearer`. It grants read access to every character's
  rolls including hidden ones, so it is GM-equivalent; a query-string token would leak into logs
  and browser history. **Unset -> `503`, never open** (fail-closed, same spirit as
  `IMPORT_ENABLED`).
- **Filtering is on `updated_at`, not `created_at`.** A player can toggle post-roll discretionary
  bonuses (the modal's `PATCH`) after the row exists and before pasting the card, so polling on
  `updated_at` guarantees the REPL eventually sees a row's final state even if it first saw it
  mid-edit.
- **`since` must carry a timezone.** `roll_history` timestamps are SQLite `func.now()` naive UTC;
  a naive input is a `400` rather than an assumed-UTC guess, because a client in the wrong zone
  would silently skip half a session.
- **Hidden rolls and the GM's own NPC characters are included.** The GM is the audience, and a
  contested roll is scored on the difference between the two sides, so the NPC's roll matters as
  much as the PC's.
- **`skill_rank` is stamped into `payload` at record time** by `skill_rank_for_roll()`
  (`app/services/rolls_history.py`), derived server-side from `roll_key` - never taken from the
  client. The dice formula sums trait + skill, so the rank is unrecoverable afterwards, and
  reading it off the character later would report today's rank. `update_roll` carries the
  create-time value forward across a `PATCH`, since the client rebuilds the payload without it.
  It covers `skill:<id>`, `knack:<id>` and its variants, the bare combat keys, and the knack rolls
  the sheet records WITHOUT a `knack:` prefix (`iaijutsu:contested`, `athletics:Water`) - but
  deliberately not `initiative:athletics`, which is an initiative roll. `null` means the roll has
  no single governing rank (rings, damage, wound checks, initiative, bless, freeform, void spends)
  or predates the stamp; for rows that predate it, historical `skill:` rolls can be recovered from
  the `formula` string's `(<skill> skill: N)` parenthetical. **This is the only part of the
  feature that touches the write path.**
- **Response shape is flattened, not the raw payload:** `kept` / `dropped` are plain ints, one per
  die, each the sum of an exploded chain (a 10 rerolled into a 7 is `17`); `bonuses` rows are
  `{label, value}` (stored as `amount`); `alternatives` pass through as stored, caps included. An arrow's damage row (`archery:damage`) also carries `serious_wounds`.
- Read-only. No write endpoints under `/api`. No webhooks - the REPL polls every 15-30s during a
  session, which costs nothing at that rate and is far simpler than a subscription.

### Deployment

```bash
fly secrets set ROLL_QUERY_TOKEN=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
```

The same value goes into gm-assistant's gitignored `webapp/development-secrets.ini` as
`[character_sheet] roll_query_token` (mounted here at `/host-l7r-repo/gm-assistant`; Claude writes
it, see "Shared secrets across the l7r repos" in the user-level CLAUDE.md), and into this repo's `.env`.
Smoke test:

```bash
curl -H "Authorization: Bearer $T" \
  'https://l7r-character-sheet.fly.dev/api/rolls?since=2026-08-01T00:00:00Z&limit=5'
```

### Roll slash commands (`/roll`, `/etiquette` ..., three knacks, `/initiative`)

The behavior spec is `discord-design/requirements.md` (written by the gm-assistant session; its
status block at the top records what was built and every deliberate deviation). gm-assistant pins
the POSTED MESSAGE FORMATS with fixtures, so a change to any line in "What gets posted" below has to
be announced, not just made.

Two separate Discord applications, split on the principle that **code goes where the WRITE
happens** - reads cross a repo boundary cheaply over HTTP, writes need the domain's invariants
close at hand:

| repo | owns | Discord application |
|---|---|---|
| `EliAndrewC/gm-assistant` | everything that writes to Obsidian Portal | "L7R GM Assistant" (`1509288141985415300`), read-only |
| this repo | everything that **makes a roll** | "L7R Character Sheet" (`1490400739934212116`) |

A single Discord application has one interactions URL and effectively one gateway owner, so the
two services cannot share one; two applications can each register slash commands in the same
channel with no conflict (Discord groups the picker by app).

Rolling belongs here because the dice math is here (`build_all_roll_formulas`, the caps and
bonuses, `RollHistory`, `dice_card.py` - **never reimplement the roll formulas outside this
repo**), the authorization model is here (`owner_discord_id`, `editor_discord_ids`,
`get_admin_ids`), and **a roll made through a slash command is born STRUCTURED**: it writes its
own `roll_history` row, so the image-matching problem `/api/rolls` exists to solve never arises
for it.

#### The command set (26 commands; Discord's cap is 100 per scope)

**Derived, never hand-maintained** - `discord_commands.command_definitions()` is what the
registration script sends:

| command | rolls | options |
|---|---|---|
| `/roll` | any skill, by autocompletion | `skill` (required, autocomplete), `void` |
| one per id in `game_data.SKILLS` | `skill:<id>` | `void` |
| `/oppose-social`, `/oppose-knowledge`, `/commune` | `knack:<id>` (`KNACK_COMMANDS`) | `void` |
| `/initiative` | `initiative`, and starts the combat round | none |
| `/discern-honor` | nothing - a private lookup, see "Discern Honor" | `npc` (optional, autocomplete) |
| `/ishi-3rd-dan-technique` and the MESSAGE command `Ishi 3rd Dan boost` | `spend_vp_xk1:isawa_ishi`, see "Isawa Ishi 3rd Dan boost" | none |

- `SKILLS` holds exactly the 18 non-combat skills (attack / parry are in `COMBAT_SKILLS`; iaijutsu
  is a knack), so combat is excluded **by construction**. The knack set is an explicit allow-list of
  exactly three: the GM held every other school knack and ability back by name. **A guard test**
  (`test_the_registered_set_is_exactly_skills_plus_three_knacks_plus_three`,
  `test_no_combat_skill_is_reachable_through_any_command`) turns red if attack moves into `SKILLS`
  or a fourth knack appears. **Do not add combat skills, other knacks, Otherworldliness, or
  post-roll bonuses to the commands without the GM asking** - each is a separate feature he will
  specify.
- Discord names are lowercase with no spaces, so `/oppose-social` rolls `knack:oppose_social`.
  The one exception is a MESSAGE command (type 3, right-click a message > Apps), whose name is a
  display name and which Discord rejects if it has a `description` or `options`.
- **`/roll` autocompletes skills only** (interaction type 4 answered with type 8; cannot be
  deferred, touches no database, never errors - any failure returns the plain list). Matching is
  case-insensitive over skill NAMES, prefix matches first, then substring. The submitted value is
  re-validated when the command runs, because a player can ignore the completions and type.

#### These commands WRITE

- **`void` really spends the character's void points**, through `void_spend.plan_void_spend` /
  `apply_void_spend` - the same limits the sheet renders and the same school consequences
  (Ide 5th Dan, Yogo Warden 3rd Dan, Matsu 3rd Dan) the sheet applies. No void rule lives in the
  command layer.
- **All-or-nothing by ordering, not by rollback**: every check that can refuse (unknown skill, knack
  not held, no edit access, Discordant, cannot afford it, over the per-roll cap, cannot pay an
  activation cost) runs BEFORE any dice are rolled or anything is changed, and each command commits
  exactly once, at the end - the spend, the round, and the `RollHistory` row together. Refusals are
  ephemeral, name the number (points held, or the cap), and say nothing was rolled.
- **The activation point comes first.** `/commune` reserves one point via the formula's
  `requires_void_point`, and an optional `void:k` is checked against what REMAINS: cap 3 holding 2
  may put exactly 1 into the roll. It does not lower the cap. Same order as the sheet's
  `computeVoidOptions(reserve)`; there are comments at both points because this is the kind of
  ordering a later edit silently inverts.
- **`/initiative`** calls `roll_engine.execute_initiative` then `tracking.start_combat_round` - the
  server-side definition of the sheet's `setActionDice`: new dice replace the old, all unspent;
  `PER_ROUND_STATE_KEYS` are cleared (Mantis round state, `kakita_5th_dan_used`); a Priest at 5th
  Dan gets conviction back; `precepts_pool`, banked bonuses and per-adventure counters survive. It
  takes **no void option** (`rules/03-combat.md`: "without spending void points") and always rolls
  the default variant (a Togashi gets the normal roll plus one athletics-only die).
- **The invoker must be able to edit the character** (`_require_edit_access`). Resolution only ever
  returns an owned or GM-pinned character, which already implies it - the explicit check is what
  stops a later change to resolution from quietly becoming a write hole.
- A GM rolling on a pinned test character **still spends that character's void** even though the
  roll leaves no history row: the no-history rule is about the record, not about the dice.
- Every write moves `tracking_rev`, so an open sheet tab becomes stale instead of overwriting it.

#### Isawa Ishi 3rd Dan boost (issue #2, gm-assistant feature 214)

Spend one void point after another character's roll to roll Precepts k1 and add it. The **message
command** `Ishi 3rd Dan boost` is run ON the roll being boosted, so Discord hands us its id
(`data.target_id`); a slash command sent "as a reply" would not - Discord drops the reply reference.
`/ishi-3rd-dan-technique` is for when nothing is pointed at (the GM aims it later in his REPL).
Both roll `special_rolls.xk1_formula`, the formula the sheet's button rolls, charge the point as an
activation cost, and refuse privately before rolling (not an Ishi at 3rd Dan, Precepts 0, no void).
**Nothing about the target is judged here** (is it a roll, whose, already boosted) - gm-assistant
owns that. The message command stores the target in the payload as `target_message_id` (a string),
which `/api/rolls` returns (`null` for every other roll); it is server-stamped, so the sheet's roll
`POST` / `PATCH` can neither set nor erase it.

#### What gets posted (gm-assistant pins these)

| roll | line |
|---|---|
| plain skill | `**Name**: **31** Sincerity@3` |
| with void | `**Name**: **38** Sincerity@3 (1 void)` |
| knack | `**Name**: **24** Oppose Social (Air)` - the formula label, no `@rank` |
| commune | `**Name**: **24** Commune (Water) (1 void to activate)`, or `(1 void to activate, 2 void)` |
| initiative | `**Name** rolls initiative - action dice: 2, 5, 7` |
| Ishi boost (slash) | `**Name**: **14** Isawa Ishi 3rd Dan` |
| Ishi boost (message) | `**Name**: **14** Isawa Ishi 3rd Dan, boosting https://discord.com/channels/<guild or @me>/<channel>/<message>` |

**Any spend annotation stays inside parentheses** - gm-assistant strips `(...)` spans before parsing,
so a bracketed void note cannot be misread as a second roll - and the initiative line deliberately
puts no bare number directly before a word. Initiative's card has `show_total: false`.

#### How a command flows

`POST /discord/interactions` (`app/routes/discord.py`) is the whole bot - **no gateway, no
always-on process**. Discord delivers commands as signed HTTPS POSTs.

1. **Verify or 401.** Every request carries `X-Signature-Ed25519` / `X-Signature-Timestamp` over
   `timestamp + body`, checked with PyNaCl against `DISCORD_PUBLIC_KEY`. Discord will not even
   save an interactions URL that fails to reject a bad signature, so the 401 path is part of
   registration, not just security. A `type: 1` PING gets a `type: 1` PONG.
2. **Resolve, roll and record inline.** These are DB queries and arithmetic, well inside the
   3-second acknowledgement deadline. Doing them in the request means an error answers
   immediately and *ephemerally* (only the invoker sees it), and the roll is recorded even if
   Discord is unreachable afterwards.
3. **Defer the slow half.** The route answers `type: 5` (deferred) and a background task
   rasterizes the dice card and edits it into the original response (Discord allows 15 minutes).
   If the render fails, the text line - which carries the total - is posted alone rather than
   leaving the invoker on "thinking...".
4. **Retry the follow-up.** The background task starts the moment uvicorn writes the
   acknowledgement to the socket, but those bytes still have to cross Fly's proxy and be
   processed by Discord before the placeholder message exists to be edited. Losing that race
   returns `404 Unknown Webhook` (10015) on a perfectly valid token - and since that placeholder
   is only ever replaced by this call, one lost race strands the invoker on "thinking..."
   permanently. `edit_original_response` therefore backs off and retries (404 / 429 / 5xx and
   transport errors; a 400 / 401 / 403 is our own bug and is not retried). This is the single
   most fragile point in the flow; **do not "simplify" the retry away.**

#### Which character rolls

`resolve_character()` in `app/services/discord_commands.py`, in order:

1. **`DISCORD_ROLL_CHARACTER_OVERRIDES`** - `discord_id:character_id` pins. The GM is why it
   exists: they own many NPCs and no single "their PC", so their rolls are pinned (currently to
   "Roll Tester", character 22). An env var rather than a code constant, so changing a pin is a
   Fly secret update, not a deploy.
2. Otherwise **the character they OWN that is assigned to a gaming group** - the one they are
   actually playing. Ties go to the most recently updated.
3. Otherwise an ephemeral message explaining what to fix. Never a guess.

#### Other decisions

- **Per-skill commands AND `/roll`.** Per-skill because Discord fuzzy-matches names, so `/eti`
  finds `/etiquette`; `/roll` for players who would rather pick from one list.
- **Nothing decided AFTER seeing the dice.** No Lucky reroll, no free raises, no Conviction, no
  Otherworldliness - the GM's instruction is that the player marks those on the sheet afterwards,
  and the row stays amendable there through the usual `PATCH /characters/{id}/rolls/{roll_id}`.
  Pre-roll void is the one choice a command takes, because it can be named up front. Everything the
  formula layer applies automatically (school techniques, advantages, Impaired suppressing the 10s
  reroll) is already in the formula. Two automatic rules lived ONLY in the browser and were added
  to `roll_engine` when the commands grew: Shosuro 5th Dan's lowest-three-dice bonus and the
  "Capped at N by ..." card bullet.
- **`app/services/roll_engine.py` is the Python mirror of the browser's roller.** It reuses
  `build_all_roll_formulas` for every rules decision and only turns a formula into dice and then
  into the existing payload shape. What it *does* duplicate is the small display layer in
  `roll_math.js` (the total cap, the "alternative totals" filtering) - a handful of `min()` calls
  Python cannot call across - plus the 10k10 dice cap and the initiative arithmetic. **Keep the two
  in step**: the total-cap cases are asserted in parallel by `tests/test_roll_engine.py` and
  `tests/js/roll_math.test.js`, and the dice cap, void draw order and initiative arithmetic share
  literal case tables in `tests/shared/`. Mirumoto 5th Dan's +10 per void point is applied by both, only where
  the formula carries `is_combat_roll` (see "Combat rolls" under Key Architectural Decisions).
- **`app/services/party.py` is shared with the sheet.** Party-wide mechanics (Priest 2nd Dan's
  free raise, Daidoji 3rd Dan) feed `build_all_roll_formulas` through a party list whose
  hidden-member visibility rule is easy to get subtly wrong. `pages.py` and the bot both call it,
  so the same roll cannot come out differently depending on where it was made.
- **Recording follows the sheet's rules exactly**, via `should_record_roll` - including the
  blanket admin exclusion. A GM rolling on a character they do not own still gets their roll and
  their card, it just leaves no `roll_history` row. That rule is about the character, not the
  interface.
- **Errors are ephemeral**, so a mistyped command or an unlinked account never clutters the
  channel the group is playing in.

#### Operating it

`scripts/register_discord_commands.py` does both registration jobs (`set -a && source .env && set
+a` first):

```bash
# Bulk-overwrite the test guild's command set (instant). Test guild FIRST.
python3 scripts/register_discord_commands.py --commands --guild "$DISCORD_TEST_GUILD_ID"
# Then globally (about an hour to propagate). This ALSO empties the test guild's copy:
# Discord lists a guild and a global command of the same name side by side, so a
# leftover guild copy shows every command twice there. --clear-guild does only that.
python3 scripts/register_discord_commands.py --commands --global
# Point Discord at this app. The app must already be DEPLOYED - Discord
# validates the URL by PINGing it and requiring a signed PONG.
python3 scripts/register_discord_commands.py --endpoint \
    --url https://l7r-character-sheet.fly.dev/discord/interactions
```

The full derived set is registered by default; `--only etiquette,roll` sends a subset, and `--list`
prints what would be sent. Bulk overwrite means the scope ends up with exactly what was sent, so
anything omitted is removed. **Deploy before registering**: a registered command the deployed app
does not know answers "I do not know how to roll".

The bot is invited with scopes `bot` AND `applications.commands` (the second is what makes the
commands visible) and `permissions=52224` (View Channel, Send Messages, Embed Links, Attach
Files). It does **not** need the Message Content privileged intent - slash commands arrive as
structured payloads - and not needing that toggle keeps this app out of Discord's verification
process. Test server: "Robot Role Call", guild `1543009570157236274`. The live game channels are
`case-of-the-mondays` (`832075590726844436`) and `a-team` (`832075722516201492`) in guild
`745421621829042297`.

### Discern Honor (`/discern-honor` and `/api/conversation`)

The spec is `discord-design/discern-honor-requirements.md` (from gm-assistant, feature 212; its
status block records what was built and the deviations). Discern Honor has no dice roll: the GM
tells the player a number. The true Honor lives on Obsidian Portal, which only gm-assistant can
read, and only the GM's REPL knows which NPC is being talked to. So **the REPL computes what each
PC with the knack would be told and gives this app ONLY those told values; `/discern-honor` is a
lookup.** The command computes nothing, so asking twice in one conversation cannot give two
answers - the GM's explicit requirement. The REPL polls back which PCs asked and records only those.

- **No true Honor value is ever sent here, and nothing does arithmetic on `told`.** If a change
  needs either, the design has gone wrong - stop and say so. `told` is stored as its JSON literal
  in a TEXT column (`ConversationDiscernHonor.told_json`) because a column declared JSON has NUMERIC
  affinity in SQLite and quietly turns a bare `3.0` into `3`.
- **`/api/conversation` is the GM API's one WRITE surface and has its own secret, `GM_WRITE_TOKEN`.**
  `ROLL_QUERY_TOKEN` stays exactly as read-only as it was: presented to `PUT` / `DELETE` it is a
  401, and with `GM_WRITE_TOKEN` unset those routes 503 even though the read token is configured.
  `GET` accepts either. The write token is not accepted by `/api/rolls` or `/api/characters`.
  **Do not add another write route under the read token.**
- **A conversation has several NPCs** (character-sheet#6; the GM ruled Discern Honor works on every
  NPC in it): `ConversationNpc` rows `{npc_ref, name, present, position}`, each with its own told
  entries; the first is the primary.
- `PUT /api/conversation` (`conversation_id`, `group` = a `gaming_groups.id` as on `/api/rolls`,
  `opened_at` with an offset, `npcs: [{npc_ref, name, present, discern_honor: [{character_id,
  told}]}]`). **The id that is already open PRESERVES every existing entry's `told` and
  `asked_at`**: NPCs match by `npc_ref`, only characters an NPC lacks are added, a new NPC is
  appended, one left out is kept; `name` / `present` take the request's values. A retried or
  crash-resumed open can never change a number a player has already been shown. Two PRESENT NPCs
  may not share a name (ignoring case) - the command picks by name. A new id replaces the group's
  conversation outright. One conversation per group (`conversations.gaming_group_id` is unique).
  Everything is validated before any row is touched. The old one-NPC body (top-level `npc_ref` +
  `discern_honor`) was retired on 2026-10-26 and is a 400 that says so.
- `GET /api/conversation?group=<id>` -> `{"conversation": {...}}` with `asked_at` per entry, or
  `{"conversation": null}`. `DELETE /api/conversation/{id}` closes; 404 for an unknown id.
- **`npc_ref` is opaque and is never shown to a player.** The NPC's `name` IS shown: it is the
  personal name the players are already using, and the `npc` option's autocomplete offers only the
  PRESENT NPCs of the asker's own group's conversation - never the roster. A departed NPC
  (`present: false`) is neither offered nor answered, but keeps its entries and `asked_at`.
- **Every reply is ephemeral, success included, and nothing is written to `roll_history`.** It is
  answered inline as a type-4 message (no deferral, no card) through
  `discord_commands.run_private_command`, never `run_command`. The character is resolved exactly as
  the roll commands do, edit check included. Replies, in order: no knack (school or foreign, rank
  0 / absent); no open conversation; then with `npc:` that NPC's value (or "no one called X ...
  Present: ..."), and without it every present NPC (one line each; with exactly one present, the
  original "this character's Honor" sentence). **The success reply is a function of the told values
  and the NPCs' names alone** - it says nothing about accuracy, how many conversations there have
  been, or finality - and only the FIRST successful ask of each NPC sets that entry's `asked_at`.
  No "you already asked" scolding.
- **Expiry is lazy, 12 hours from `opened_at`** (`CONVERSATION_TTL`): the REPL can die without
  closing anything, and the failure to avoid is answering about an NPC who left the scene
  yesterday. An expired conversation is neither served nor returned; the row stays until replaced.

```bash
fly secrets set GM_WRITE_TOKEN=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
```

The same value goes into `.env` and into gm-assistant's `development-secrets.ini`. Tests:
`tests/test_conversations.py`.

## Style & Design Preferences

- **No em-dashes or en-dashes.** Use hyphens (`-`) everywhere - in templates, user-facing text, tooltips, and banners. Never use `&mdash;`, `&ndash;`, or the literal Unicode em/en-dash characters.
- **No external CDN dependencies.** All JavaScript and CSS libraries (Tailwind, Alpine, HTMX, Quill) are self-hosted in `/static/`. Do not add `<script>` or `<link>` tags pointing to CDN URLs. This avoids tracker warnings from browser privacy extensions.
- **Responsive design is required.** The site must look good and function correctly on both desktop and mobile. Use Tailwind's responsive prefixes (`sm:`, `md:`, `lg:`) for layout breakpoints. Tooltips use `@media (hover: none)` to show tap-friendly `?` indicators on touch devices. Navigation collapses to a hamburger on narrow screens. Labels use `truncate` to prevent overflow. Add responsive sanity-check tests (no horizontal overflow, no zero-width labels) when making layout changes.
- **JS error tests for both editor and sheet.** The sheet page has a parametrized JS error test across multiple schools (`test_sheet_js_errors.py`). The editor has its own (`test_editor_controls.py`). When adding Alpine expressions, use optional chaining (`?.`) for any property access that could be null during initial render. Use single-quote delimiters on Alpine attributes that contain Jinja `tojson` output (which produces double-quoted strings).
- **Low-effort automated sanity checks.** When making UI changes, look for cheap structural assertions: no horizontal overflow at phone width, no zero-width truncated elements, critical controls visible/hidden at expected breakpoints. Add these to `test_responsive.py`.

## School Features Inventory

The `school-features/` directory contains one .md file per school documenting:
- Implementation status of each ability (special ability, 1st-5th Dan techniques)
- How each ability is implemented in the codebase (which files, which functions)
- Which unit tests and clicktests cover each ability
- What's missing (unimplemented features, untested behaviors)
- Open questions about ambiguous rules

This inventory is the basis for future school-by-school implementation work. When implementing a school feature, update the corresponding .md file to reflect the new status.

## Deployment

**Pre-deploy gate:** `node --test tests/js/` (pure roll-math, ~0.2s) and the unit suite must pass, plus the relevant clicktests for anything you changed.

The Fly CLI is not pre-installed in the sandbox container. Install it and authenticate before deploying:

```bash
curl -L https://fly.io/install.sh | sh
export PATH="$HOME/.fly/bin:$PATH"
fly auth login                          # interactive login (requires browser or token)
scripts/deploy.sh                       # NOT a bare `fly deploy` - see below
```

**Deploy with `scripts/deploy.sh`.** It exports the combat simulator's committed `HEAD` (`/host-l7r-repo/simulator`, or `SIMULATOR_DIR`) into the gitignored `build-simulator/`, loads `.env` (for `FLY_API_TOKEN`), and runs `fly deploy --build-arg SIMULATOR_COMMIT=<commit>`; extra arguments pass through. A bare `fly deploy` fails at the Dockerfile's `COPY build-simulator`, on purpose - an image without the simulator cannot generate NPCs.

Requires a persistent volume named `l7r_data` mounted at `/data`. The `DATABASE_URL` env var is set to `/data/l7r.db` in fly.toml. The VM is configured for 512MB RAM (shared CPU) to accommodate boto3 imports for the backup system.

The deploy builds the multi-stage `Dockerfile` on Fly's remote builder from this machine's files (the build context is uploaded; nothing is cloned from GitHub): the `cssbuild` stage compiles the purged Tailwind stylesheet (see "Styling / CSS build") and the runtime stage copies it in, so each deploy ships a stylesheet matching that deploy's templates - no manual CSS step. `.dockerignore` keeps `.env`, `.git`, `bin/`, and dev DBs out of the image.

## Fly Keep-alive Pinger

Fly's `auto_stop_machines` reclaims the machine after a quiet spell, so the first request of a session pays a cold-boot delay. To avoid that during actual play without keeping the machine (and bill) running all week, every page loads `app/static/js/keepalive.js` (included from `base.html`), which once a minute decides whether to send `GET /keepalive` - a public no-op endpoint in `app/routes/pages.py` that returns `ok` with `Cache-Control: no-store`. Fly does not document the exact idle timeout, but it is on the order of minutes, so a 60s ping is comfortably inside it.

There are **two independent windows**, and a ping goes out if either is open:

1. **The session window, for everyone.** The wall clock in **America/New_York** falls on **Mon/Tue between 7:00pm and 11:00pm** (the campaign's session window). Lives in `DEFAULTS` at the top of `keepalive.js`; change it there if the schedule changes.
2. **The activity window, per account.** For discord ids listed in **`EXTENDED_KEEPALIVE_DISCORD_IDS`**, pings continue for **an hour after that viewer's last interaction with the page**. Loading a page counts as an interaction, so following a link restarts the hour; a tab left open and forgotten goes quiet an hour after it was last touched instead of pinging forever, and touching it again starts the hour over. Interactions are `click` / `keydown` / `submit`, listened for in the capture phase (so a modal that stops propagation can't hide one) and passively. Deliberately narrow: mouse movement or tab focus would let a forgotten tab renew itself indefinitely, which is the whole point of the limit.

The opt-in is server-rendered as `data-extended-keepalive="1"` on `<html>` by `extended_keepalive_enabled()` (a Jinja global in `app/main.py`), read at request time so changing the Fly secret takes effect - and revoking it takes effect - without a deploy. Anonymous visitors never qualify. The list is **separate from `ADMIN_DISCORD_IDS` on purpose**: "may keep the machine warm" is about who is doing hands-on work right now, not who has GM privileges, and the two should be able to diverge.

Pure decision logic (`shouldKeepAlive` and the `inSessionWindow` / `inActivityWindow` predicates, DST handling) is unit-tested in `tests/js/keepalive.test.js` and takes everything it needs as arguments; the mutable activity state lives in the impure layer and reaches the predicates through `currentOptions()`. The server half is covered by `tests/test_keepalive.py` and the browser wiring by `tests/e2e/test_keepalive.py` (mark `keepalive`).

## Diagnostics: logs and client telemetry

Built after a player's tab crashed mid-session (2026-09-21) and the logs could not say whose tab it was or whether the app was to blame. Everything lands in the ordinary app log - no third-party service, no S3.

- **Where the logs are:** `/data/logs/app.log` on the Fly volume, rotated at UTC midnight, **60 days** kept (`app/log_config.py`). Read them with `fly ssh console -a l7r-character-sheet -C "cat /data/logs/app.log.2026-09-22"` (the file is named for the UTC day it covers - an evening session in New York spills into the next UTC date). A normal day is 30-300 KB.
- **The access line is ours, not uvicorn's** (`app/access_log.py`, a pure ASGI middleware outside `AuthMiddleware`; uvicorn's is muted in `log_config`): `<Fly-Client-IP> "GET /characters/14" 200 12ms user=<discord_id>(<display name>)`. Behind Fly every peer address is the proxy (`172.16.7.106`), which is why the real one comes from `Fly-Client-IP`. Magic-login UUIDs and OAuth `code`/`state` are redacted (`redact_path`). `ACCESS_LOG=off` silences it (the clicktest server sets it).
- **Build id:** `services/telemetry.build_id()` - the tag of `FLY_IMAGE_REF` (new per `fly deploy`, unchanged by `fly secrets set`), `APP_BUILD_ID` to override, `dev` locally. Logged at startup, sent as `X-App-Build` on every response, rendered as `data-build` on `<html>`.
- **`static/js/telemetry.js`** (the first script in `base.html`, not deferred, so it is listening before anything can throw):
  - uncaught errors / unhandled rejections -> `POST /client-log` via `sendBeacon` (cookie included, so the line names the user); at most 5 per page load, each message once; Alpine expression errors carry `expression`.
  - **dead tabs:** each page keeps `l7r.tab.<id>` in localStorage (heartbeat every 30s, removed on `pagehide`). The next page load asks the others over a `BroadcastChannel` who is alive; an entry nobody answers for is reported as `unclean_exit` with uptime, time since last seen, visibility and heap first/last/peak. A tab the browser had frozen can be misreported; if it wakes and finds its entry gone it sends `resumed`, which marks the earlier report a false alarm. `document.wasDiscarded` is reported as `discarded`.
  - **memory:** keepalive.js's ping carries `?tab=&up=&build=&heap=&vis=` (heap in MB, Chromium only), so the access log shows a leak as a number climbing through a game night. The ping only runs in the keepalive windows, which is when it matters.
  - **new versions:** a response (the keepalive ping, or any HTMX request) whose `X-App-Build` differs from the page's `data-build` shows `#update-banner` ("Reload" / "Later"). It never reloads by itself - the viewer may be mid-roll or mid-sentence. Stale tabs cannot clobber data anyway (`tracking_rev` / `build_rev`); the banner just makes staleness visible.
- **Chrome crash reports:** pages carry `Reporting-Endpoints: default="/client-reports"`; Chrome POSTs `crash` reports there (with `reason: "oom"` / `"unresponsive"` when known) even if the tab is never reopened. They are sent WITHOUT cookies, so they name the URL, not the user. Other report types are dropped.
- **Grep for:** `client-error`, `client-rejection`, `client-unclean_exit`, `client-discarded`, `client-resumed`, `browser-crash`, `/keepalive?`, `Starting build`.
- Both report endpoints are public, touch no DB, cap the body (16 KB / 64 KB), share a process-wide throttle (60/min), and write free text as JSON so a message cannot forge a log line. The privacy page describes all of this; **keep it in step if what is logged changes.**
- Tests: `tests/test_telemetry.py`, `tests/js/telemetry.test.js`, `tests/e2e/test_telemetry.py` (mark `telemetry`; includes a real renderer crash via CDP `Page.crash`).

## Database Backups

Automated S3 backups run on app startup via a background thread. The system:

- **Triggers on startup** if >= 20 hours since the last backup (checked via S3 listing)
- **Delays 30 seconds** after startup before importing boto3 to avoid memory pressure during Fly.io health checks
- **Uses SQLite backup API** (`connection.backup()`) for a consistent snapshot even during writes
- **Rolling retention**: 7 most recent (daily), 4 weekly, 12 monthly, yearly forever
- **Graceful failure**: if S3 is unreachable, the app starts normally and shows an admin-only banner

Key files:
- `app/services/backup.py` - S3 upload, retention logic, snapshot creation
- `app/main.py` - `_check_and_backup()` background thread, `backup_status` global, `get_backup_error()` template global
- `app/templates/base.html` - admin-only "backups offline" banner

S3 key format: `backups/l7r-YYYY-MM-DDTHH-MM-SSZ.db`. If `S3_BACKUP_BUCKET` is not set, backups are silently skipped (safe for local dev).

## Magic-Login URLs

Some pre-seeded users have a magic-login URL that bypasses Discord OAuth - the two non-admin test users ("Test User 1" and "Test User 2") and any campaign player who needs a backup login (e.g. someone whose Discord access is broken). Log in via:

```
https://l7r-character-sheet.fly.dev/auth/magic-login/<uuid>
```

(The legacy path `https://l7r-character-sheet.fly.dev/auth/test-login/<uuid>` still works as an alias.) The UUIDs are stored in the `MAGIC_LOGIN_TOKENS` Fly secret and in `.env` (one `<uuid>:<discord_id>` entry per user, comma-separated). The route pattern is public; only the UUID tokens are secret. Magic-login users keep whatever permission level their Discord ID has - test users are NOT admins, but a magic-login UUID for an admin's discord_id signs in WITH admin privileges, so treat the secret accordingly.

To add a new entry: generate a UUID (`python3 -c "import uuid; print(uuid.uuid4())"`), append `<uuid>:<discord_id>` to `MAGIC_LOGIN_TOKENS` in `.env`, and update the Fly secret (`fly secrets set MAGIC_LOGIN_TOKENS="..."`). The discord_id must already exist in the `users` table; pre-seeded campaign players (`CAMPAIGN_PLAYERS` in `app/game_data.py`) qualify automatically.
