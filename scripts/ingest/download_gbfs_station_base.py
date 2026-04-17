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
    feeds = payload.get("data", {}).get("en", {}).get("feeds", [])
    for feed in feeds:
        if feed.get("name") == name:
            return str(feed["url"])
    raise SystemExit(f"Feed '{name}' not found in official GBFS root.")


def main() -> None:
    root_payload = fetch_json(GBFS_ROOT)
    station_information_url = pick_feed_url(root_payload, "station_information")
    system_regions_url = pick_feed_url(root_payload, "system_regions")

    station_information_path = RAW_GBFS_DIR / "station_information.json"
    system_regions_path = RAW_GBFS_DIR / "system_regions.json"

    save_json(station_information_url, station_information_path)
    save_json(system_regions_url, system_regions_path)

    print(f"Downloaded: {station_information_path}")
    print(f"Downloaded: {system_regions_path}")


if __name__ == "__main__":
    main()
