from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"


def main() -> None:
    path = RAW / "realtime_station_snapshot.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    for station in payload["stations"]:
        capacity = station["capacity"]
        bikes = random.randint(0, capacity)
        station["available_bikes"] = bikes
        station["available_docks"] = capacity - bikes
        station["snapshot_time"] = datetime.now(timezone.utc).isoformat()
        station["status"] = "online" if random.random() > 0.1 else "maintenance"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Realtime snapshot refreshed.")


if __name__ == "__main__":
    main()
