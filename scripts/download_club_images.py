import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "app" / "mock_data" / "official_club_images.json"
OUTPUT_DIR = ROOT / "app" / "static" / "images" / "clubs"
MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_SUFFIXES = {".jpg", ".jpeg", ".png"}


def slugify(name):
    normalized = unicodedata.normalize("NFKD", name)
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii").casefold()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")


def valid_image(payload, suffix):
    if suffix in {".jpg", ".jpeg"}:
        return payload.startswith(b"\xff\xd8\xff")
    if suffix == ".png":
        return payload.startswith(b"\x89PNG\r\n\x1a\n")
    return False


def download_image(url):
    request = Request(url, headers={"User-Agent": "EventFlow-club-image-import/1.0"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                return response.read(MAX_IMAGE_BYTES + 1)
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(attempt + 1)


def main():
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for index, (name, url) in enumerate(entries):
        parsed_url = urlsplit(url)
        if parsed_url.scheme != "https" or parsed_url.hostname != "cdn.anadolu.edu.tr":
            raise ValueError(f"Unexpected image source for {name}: {url}")

        suffix = Path(parsed_url.path).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise ValueError(f"Unsupported image format for {name}: {suffix}")

        filename = f"{slugify(name)}{suffix}"
        output_path = OUTPUT_DIR / filename
        if output_path.is_file():
            existing = output_path.read_bytes()
            if len(existing) <= MAX_IMAGE_BYTES and valid_image(existing, suffix):
                print(f"{index + 1}/{len(entries)} {name}: already verified")
                continue

        payload = download_image(url)
        if len(payload) > MAX_IMAGE_BYTES:
            raise ValueError(f"Image exceeds size limit for {name}")
        if not valid_image(payload, suffix):
            raise ValueError(f"Invalid image content for {name}")

        temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
        temporary_path.write_bytes(payload)
        temporary_path.replace(output_path)
        print(f"{index + 1}/{len(entries)} {name}: {len(payload)} bytes")
        if index + 1 < len(entries):
            time.sleep(0.25)

    print(f"Downloaded {len(entries)} official club images to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
