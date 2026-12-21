import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from flask import url_for


_MANIFEST_PATH = Path(__file__).parent / "mock_data" / "official_club_images.json"
_STATIC_IMAGE_DIR = Path(__file__).parent / "static" / "images" / "clubs"
_OFFICIAL_IMAGE_SOURCES = {
    name.casefold(): url
    for name, url in json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
}


def _slugify(name):
    normalized = unicodedata.normalize("NFKD", name)
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii").casefold()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")


def _image_url(name, stored_path):
    if stored_path:
        return url_for("clubs.club_image_file", filename=Path(stored_path).name)

    source_url = _OFFICIAL_IMAGE_SOURCES.get(name.casefold())
    if not source_url:
        return None

    suffix = Path(urlsplit(source_url).path).suffix.lower()
    filename = f"{_slugify(name)}{suffix}"
    if not (_STATIC_IMAGE_DIR / filename).is_file():
        return None
    return url_for("static", filename=f"images/clubs/{filename}")


def club_image_urls(club):
    return {
        "logo_url": _image_url(club.name, club.logo_path),
        "banner_url": (
            url_for("clubs.club_image_file", filename=Path(club.banner_path).name)
            if club.banner_path
            else None
        ),
    }
