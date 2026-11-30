"""An NPC's headshot from its Obsidian Portal portrait (combat page, 2026-11-29).

The combat page shows a headshot on every card. PCs have art of their own;
an NPC built from an Obsidian Portal record has a portrait THERE, which
gm-assistant's ``GET /api/op-character`` reports as ``avatar_url``
(gm-assistant#5). This module fetches that image on the server, crops it
the way the art page would (``art_face_detect`` + ``art_image``) and stores
it as the NPC's own art, so ``headshot_url`` works for it everywhere and no
Obsidian Portal URL ever reaches a player's browser.

The URL is never taken from the browser: the route hands this module only a
ref (the record's slug, or the NPC's name), and the URL comes from
gm-assistant. The fetch still goes through the importer's SSRF-checked,
size-capped fetcher. Called only AFTER the route has committed the NPC, so
a slow or failing lookup can never block or undo it; every failure is a
``{name, status, message}`` line for the GM, the same shape as
``npc_backport``.
"""

from __future__ import annotations

import asyncio
import io
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict

import magic
from PIL import Image, ImageOps, UnidentifiedImageError

from app.services import art_face_detect, art_image, art_storage, import_url
from app.services import op_characters

log = logging.getLogger(__name__)

STATUSES = ("saved", "no_portrait", "failed")
_MIN_EDGE = 32          # an Obsidian Portal avatar can be small; a headshot is 180 x 240
_MAX_ASPECT = 4.0
_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def _outcome(name: str, status: str, message: str) -> Dict[str, str]:
    return {"name": name, "status": status, "message": message}


def _decode(data: bytes) -> Image.Image:
    """The portrait as an RGB image; ValueError says why it is not one."""
    if magic.from_buffer(data, mime=True) not in _IMAGE_TYPES:
        raise ValueError("the portrait is not an image")
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise ValueError("the portrait could not be read")
    img = ImageOps.exif_transpose(img).convert("RGB")
    w, h = img.size
    if min(w, h) < _MIN_EDGE or max(w, h) / min(w, h) > _MAX_ASPECT:
        raise ValueError("the portrait is too small or too narrow")
    return img


def _store(npc: Any, img: Image.Image, bucket: str, region: str) -> None:
    """Crop, upload, and point the NPC at the new art (the old is archived)."""
    headshot = art_image.build_headshot(img, art_face_detect.detect_face(img))
    full = art_image.encode_for_storage(img, "full")
    full_key, head_key = art_storage.upload_art(npc.id, full, headshot, bucket=bucket, region=region)
    # Keys are per second: a replacement within the same second has the old
    # keys, and archiving those would move the new art away.
    old = [k for k in (npc.art_s3_key, npc.headshot_s3_key) if k not in (full_key, head_key)]
    try:
        art_storage.archive_art(bucket, region, *old)
    except Exception:  # pragma: no cover - the new art is already saved; archival is best-effort
        log.exception("Old art archival failed for NPC %s", npc.id)
    npc.art_s3_key = full_key
    npc.headshot_s3_key = head_key
    npc.art_updated_at = datetime.now(timezone.utc)
    npc.art_source = "obsidian_portal"
    npc.art_prompt = None


async def headshot_from_op(npc: Any, ref: str) -> Dict[str, str]:
    """Give ``npc`` the portrait of the Obsidian Portal record ``ref`` names.
    Changes the NPC's art columns (the caller commits) only on ``saved``.
    Never raises."""
    name = npc.name
    bucket = os.environ.get("S3_BACKUP_BUCKET")
    region = os.environ.get("S3_BACKUP_REGION", "us-east-1")
    if not bucket:
        return _outcome(name, "failed", f"{name}: no headshot (art storage is not configured)")
    try:
        facts = await op_characters.fetch_op_character(ref)
    except op_characters.OpLookupError as exc:
        return _outcome(name, "failed", f"{name}: no headshot ({exc})")
    url = facts.get("avatar_url")
    if not isinstance(url, str) or not url.startswith(("https://", "http://")):
        return _outcome(name, "no_portrait", f"{name}: Obsidian Portal has no portrait for {facts['name']}")
    try:
        fetched = await asyncio.to_thread(import_url._fetch_bytes, url)
        img = _decode(fetched.data)
        _store(npc, img, bucket, region)
    except (import_url.ImportUrlError, ValueError) as exc:
        return _outcome(name, "failed", f"{name}: no headshot ({exc})")
    except Exception:
        log.exception("Headshot for NPC %s failed", npc.id)
        return _outcome(name, "failed", f"{name}: no headshot (saving it failed)")
    return _outcome(name, "saved", f"{name}: headshot from Obsidian Portal")
