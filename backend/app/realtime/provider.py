from __future__ import annotations

import json
import random
import shutil
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


GBFS_ROOT = "https://gbfs.citibikenyc.com/gbfs/gbfs.json"


@dataclass
class GbfsFetchResult:
    payload: dict
    source_url: str


class MockRealtimeProvider:
    def __init__(self, snapshot_path: Path) -> None:
        self.snapshot_path = snapshot_path

    def fetch_snapshot(self) -> pd.DataFrame:
        payload = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
        return pd.DataFrame(payload["stations"])

    def refresh_snapshot(self) -> pd.DataFrame:
        payload = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
        snapshot_time = datetime.now(timezone.utc).isoformat()

        for station in payload["stations"]:
            capacity = int(station["capacity"])
            available_bikes = random.randint(0, capacity)
            station["available_bikes"] = available_bikes
            station["available_docks"] = capacity - available_bikes
            station["snapshot_time"] = snapshot_time

            roll = random.random()
            if roll < 0.12:
                station["status"] = "maintenance"
                station["is_renting"] = False
                station["is_returning"] = False
            elif roll < 0.2:
                station["status"] = "degraded"
                station["is_renting"] = True
                station["is_returning"] = bool(random.getrandbits(1))
            else:
                station["status"] = "online"
                station["is_renting"] = True
                station["is_returning"] = True

        payload["snapshot_time"] = snapshot_time
        self.snapshot_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return pd.DataFrame(payload["stations"])


class GbfsRealtimeProvider:
    def __init__(self, raw_gbfs_dir: Path) -> None:
        self.raw_gbfs_dir = raw_gbfs_dir
        self.station_status_path = self.raw_gbfs_dir / "station_status.json"

    def _fetch_json(self, url: str) -> dict:
        with urllib.request.urlopen(url) as response:
            return json.load(response)

    def _pick_feed_url(self, payload: dict, name: str) -> str:
        for locale_feeds in payload.get("data", {}).values():
            if not isinstance(locale_feeds, dict):
                continue
            for feed in locale_feeds.get("feeds", []):
                if feed.get("name") == name:
                    return str(feed["url"])
        raise ValueError(f"Feed '{name}' not found in GBFS root.")

    def _save_json(self, payload: dict, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def fetch_station_status(self) -> GbfsFetchResult:
        root_payload = self._fetch_json(GBFS_ROOT)
        station_status_url = self._pick_feed_url(root_payload, "station_status")
        payload = self._fetch_json(station_status_url)
        self._save_json(payload, self.station_status_path)
        return GbfsFetchResult(payload=payload, source_url=station_status_url)

    def load_cached_station_status(self) -> GbfsFetchResult | None:
        if not self.station_status_path.exists():
            return None
        payload = json.loads(self.station_status_path.read_text(encoding="utf-8"))
        return GbfsFetchResult(payload=payload, source_url="cache")
