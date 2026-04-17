from __future__ import annotations

import json
import shutil
import urllib.request
from pathlib import Path


GBFS_ROOT = "https://gbfs.citibikenyc.com/gbfs/gbfs.json"
ROOT = Path(__file__).resolve().parents[2]
RAW_GBFS_DIR = ROOT / "data" / "raw" / "gbfs"


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url) as response:
        return json.load(response)


def save_json(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url) as response, destination.open("wb") as output:
        shutil.copyfileobj(response, output)


def pick_feed_url(payload: dict, name: str) -> str:
    for locale_feeds in payload.get("data", {}).values():
        if not isinstance(locale_feeds, dict):
            continue
        for feed in locale_feeds.get("feeds", []):
            if feed.get("name") == name:
                return str(feed["url"])
    raise SystemExit(f"Feed '{name}' not found in official GBFS root.")


def main() -> None:
    root_payload = fetch_json(GBFS_ROOT)
    station_status_url = pick_feed_url(root_payload, "station_status")

    station_status_path = RAW_GBFS_DIR / "station_status.json"
    save_json(station_status_url, station_status_path)

    print(f"Downloaded: {station_status_path}")
    print(f"Source URL: {station_status_url}")


if __name__ == "__main__":
    main()
