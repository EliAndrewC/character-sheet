"""NPC headshots from Obsidian Portal portraits (app/services/npc_art.py),
the combat page's headshot route, generate bringing a row's portrait, and
the memoized headshot URL the combat state carries (combat_view.headshot)."""

import asyncio
import io
from datetime import datetime, timezone

import pytest
from PIL import Image

from app.models import Character, GamingGroup
from app.services import art_storage, import_url, npc_art, npcs
from app.services import combat_view as cv
from app.services import op_characters as op

GM = "183026066498125825"
PLAYER = {"X-Test-User": "test_user_1:player"}
AVATAR = "https://cdn.example/avatars/naoie.jpg"


def _image(size=(300, 400), fmt="PNG"):
    buf = io.BytesIO()
    Image.new("RGB", size, (120, 80, 40)).save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture
def stub_art(tmp_path, monkeypatch):
    monkeypatch.setenv("ART_STORAGE_USE_TEST_STUB", "1")
    monkeypatch.setenv(art_storage._STUB_DIR_ENV, str(tmp_path))
    monkeypatch.setenv("S3_BACKUP_BUCKET", "bucket")
    return tmp_path


@pytest.fixture
def portal(monkeypatch):
    """gm-assistant's answer and the image fetch, both faked; ``seen`` records the calls."""
    world = {"facts": {"name": "Bayushi no Daika Naoie", "slug": "naoie", "avatar_url": AVATAR},
             "image": _image(), "seen": []}

    async def fetch(ref):
        world["seen"].append(("op", ref))
        if isinstance(world["facts"], Exception):
            raise world["facts"]
        return world["facts"]

    def fetch_bytes(url):
        world["seen"].append(("get", url))
        if isinstance(world["image"], Exception):
            raise world["image"]
        return import_url.FetchedBytes(data=world["image"], final_url=url, content_type="image/png")

    monkeypatch.setattr(op, "fetch_op_character", fetch)
    monkeypatch.setattr(import_url, "_fetch_bytes", fetch_bytes)
    return world


def _npc():
    return Character(id=41, name="Naoie")


def _run(npc, ref="naoie"):
    return asyncio.run(npc_art.headshot_from_op(npc, ref))


# ---------------------------------------------------------------------------
# headshot_from_op
# ---------------------------------------------------------------------------

def test_a_portrait_becomes_the_npcs_own_art(stub_art, portal):
    npc = _npc()
    out = _run(npc)
    assert out == {"name": "Naoie", "status": "saved", "message": "Naoie: headshot from Obsidian Portal"}
    assert portal["seen"] == [("op", "naoie"), ("get", AVATAR)]
    assert npc.headshot_s3_key and npc.art_s3_key and npc.art_source == "obsidian_portal"
    assert npc.art_updated_at is not None
    head = Image.open(stub_art / npc.headshot_s3_key.replace("/", "__"))
    assert head.size == (180, 240)


def test_a_second_portrait_archives_the_first(stub_art, portal):
    npc = _npc()
    _run(npc)
    first = npc.headshot_s3_key
    portal["image"] = _image((400, 400), "JPEG")
    npc.headshot_s3_key = npc.headshot_s3_key.replace("head-", "head-old-")
    old = npc.headshot_s3_key
    (stub_art / old.replace("/", "__")).write_bytes(b"old")
    assert _run(npc)["status"] == "saved"
    assert not (stub_art / old.replace("/", "__")).exists()
    assert (stub_art / art_storage.archive_key_for(old).replace("/", "__")).exists()
    assert (stub_art / first.replace("/", "__")).exists()


def test_a_portrait_replaced_within_the_second_is_not_archived_away(stub_art, portal, monkeypatch):
    """Art keys are per second, so a replacement in the same second has the
    old keys; archiving "the old art" would move the new art away."""
    monkeypatch.setattr(art_storage, "make_art_keys", lambda cid, now=None: ("art/full-1.webp", "art/head-1.webp"))
    npc = _npc()
    _run(npc)
    assert _run(npc)["status"] == "saved"
    assert (stub_art / "art__head-1.webp").exists() and (stub_art / "art__full-1.webp").exists()


def test_no_art_storage_means_no_headshot(portal, monkeypatch):
    monkeypatch.delenv("S3_BACKUP_BUCKET", raising=False)
    out = _run(_npc())
    assert out["status"] == "failed" and "not configured" in out["message"]
    assert portal["seen"] == []


@pytest.mark.parametrize("avatar", [None, "", "data:image/png;base64,xx", 3])
def test_a_record_without_a_portrait_changes_nothing(stub_art, portal, avatar):
    portal["facts"] = {"name": "Bayushi no Daika Naoie", "avatar_url": avatar}
    npc = _npc()
    out = _run(npc)
    assert out == {"name": "Naoie", "status": "no_portrait",
                   "message": "Naoie: Obsidian Portal has no portrait for Bayushi no Daika Naoie"}
    assert npc.headshot_s3_key is None and portal["seen"] == [("op", "naoie")]


def test_a_failed_lookup_says_why(stub_art, portal):
    portal["facts"] = op.OpLookupError("gm-assistant did not answer")
    out = _run(_npc())
    assert out["status"] == "failed" and "gm-assistant did not answer" in out["message"]


@pytest.mark.parametrize("image,why", [
    (import_url.UrlFetchError(404), "HTTP 404"),
    (b"<html>not an image</html>", "not an image"),
    (_image()[:80], "could not be read"),
    (_image((20, 20)), "too small"),
    (_image((500, 100)), "too narrow"),
])
def test_a_bad_portrait_changes_nothing(stub_art, portal, image, why):
    portal["image"] = image
    npc = _npc()
    out = _run(npc)
    assert out["status"] == "failed" and why in out["message"]
    assert npc.headshot_s3_key is None


def test_a_storage_failure_is_reported_not_raised(stub_art, portal, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("s3 down")
    monkeypatch.setattr(art_storage, "upload_art", boom)
    out = _run(_npc())
    assert out == {"name": "Naoie", "status": "failed", "message": "Naoie: no headshot (saving it failed)"}


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@pytest.fixture
def fight(client):
    s = client._test_session_factory()
    g = GamingGroup(name="Tuesday")
    s.add(g)
    s.flush()
    enc = npcs.start_encounter(s, g.id, "Duel")
    (npc,) = npcs.generate(s, g, enc, GM, [{"npc_type": "wave_man", "count": 1, "earned_xp": 0,
                                            "roll_extra": False, "names": ["Bayushi no Daika Naoie"]}])
    s.commit()
    yield {"s": s, "g": g, "npc": npc}
    s.close()


def test_the_headshot_route_looks_the_npc_up_by_name(client, fight, stub_art, portal):
    gid, npc = fight["g"].id, fight["npc"]
    url = f"/groups/{gid}/combat/npcs/{npc.id}/headshot"
    assert client.post(url, json={}, headers=PLAYER).status_code == 403
    assert client.post(f"/groups/{gid}/combat/npcs/99999/headshot", json={}).status_code == 404
    rev = client.get(f"/groups/{gid}/combat/state").json()["rev"]
    r = client.post(url, json={})
    assert r.status_code == 200, r.text
    assert r.json()["headshot"]["status"] == "saved"
    assert portal["seen"][0] == ("op", "Bayushi no Daika Naoie")
    state = client.get(f"/groups/{gid}/combat/state").json()
    assert state["rev"] != rev  # new art redraws every open page
    assert state["npcs"][0]["headshot"]
    # A ref names a different record.
    assert client.post(url, json={"ref": "  other-slug "}).status_code == 200
    assert portal["seen"][-2] == ("op", "other-slug")


def test_the_headshot_route_reports_no_portrait(client, fight, stub_art, portal):
    portal["facts"] = {"name": "Naoie", "avatar_url": ""}
    r = client.post(f"/groups/{fight['g'].id}/combat/npcs/{fight['npc'].id}/headshot", json={})
    assert r.status_code == 400
    assert r.json()["error"].endswith("Obsidian Portal has no portrait for Naoie")


def test_generate_brings_an_op_rows_portrait(client, stub_art, portal, monkeypatch):
    import app.routes.combat as combat_routes
    monkeypatch.setattr(combat_routes, "fetch_names", lambda *a, **k: asyncio.sleep(0, []))
    monkeypatch.setattr(combat_routes, "backport_all", lambda created: asyncio.sleep(0, []))
    s = client._test_session_factory()
    g = GamingGroup(name="Tuesday")
    s.add(g)
    s.commit()
    gid = g.id
    s.close()
    assert client.post(f"/groups/{gid}/combat/start", json={}).status_code == 200
    base = {"npc_type": "wave_man", "earned_xp": 0, "roll_extra": False}
    r = client.post(f"/groups/{gid}/combat/generate", json={"rows": [
        {**base, "count": 2},
        {**base, "count": 1, "names": ["Naoie"], "op_slug": " naoie "},
    ]})
    assert r.status_code == 200, r.text
    assert portal["seen"] == [("op", "naoie"), ("get", AVATAR)]
    heads = {n["name"]: n["headshot"] for n in client.get(f"/groups/{gid}/combat/state").json()["npcs"]}
    assert heads["Naoie"] and sum(1 for h in heads.values() if h) == 1
    assert r.json()["backport"] == []  # a saved portrait is not news
    portal["facts"] = {"name": "Naoie", "avatar_url": ""}
    r = client.post(f"/groups/{gid}/combat/generate", json={"rows": [
        {**base, "count": 1, "names": ["Naoie 2"], "op_slug": "naoie"}]})
    assert [b["status"] for b in r.json()["backport"]] == ["no_portrait"]


# ---------------------------------------------------------------------------
# The memoized URL
# ---------------------------------------------------------------------------

def test_the_headshot_url_is_reused_for_a_day(monkeypatch):
    calls = []
    monkeypatch.setattr("app.main.headshot_url", lambda c: calls.append(c.id) or f"https://s3/{len(calls)}")
    monkeypatch.setattr(cv, "_headshots", {})
    pc = Character(id=7, headshot_s3_key="character_art/7/head-x.webp")
    assert cv.headshot(Character(id=8)) is None
    assert cv.headshot(pc, now=1000.0) == "https://s3/1"
    assert cv.headshot(pc, now=1000.0 + 3600) == "https://s3/1"   # the same URL, so no refetch
    assert cv.headshot(pc, now=1000.0 + 25 * 3600) == "https://s3/2"  # renewed well inside its 7 days
    assert calls == [7, 7]


def test_new_art_moves_the_rev():
    pc = Character(id=7, tracking_rev=3)
    before = cv._rev(None, [pc])
    pc.art_updated_at = datetime(2026, 11, 29, tzinfo=timezone.utc)
    assert cv._rev(None, [pc]) != before
