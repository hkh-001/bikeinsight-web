from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW_GBFS_DIR = ROOT / "data" / "raw" / "gbfs"
STAGING_DIR = ROOT / "data" / "staging" / "citibike"
PROCESSED_DIR = ROOT / "data" / "processed" / "citibike"


FIELD_MAPPING = [
    ("ride_id", "trip_id"),
    ("rideable_type", "bike_type"),
    ("started_at", "start_time"),
    ("ended_at", "end_time"),
    ("start_station_name", "start_station_name"),
    ("start_station_id", "start_station_id"),
    ("end_station_name", "end_station_name"),
    ("end_station_id", "end_station_id"),
    ("start_lat", "start_lat"),
    ("start_lng", "start_lng"),
    ("end_lat", "end_lat"),
    ("end_lng", "end_lng"),
    ("member_casual", "user_type"),
]


def main() -> None:
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    with (STAGING_DIR / "field_mapping_202409.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["raw_field", "canonical_field"])
        writer.writerows(FIELD_MAPPING)

    station_information_payload = json.loads((RAW_GBFS_DIR / "station_information.json").read_text(encoding="utf-8"))
    system_regions_payload = json.loads((RAW_GBFS_DIR / "system_regions.json").read_text(encoding="utf-8"))

    station_info = pd.DataFrame(station_information_payload["data"]["stations"])
    station_info["station_id"] = station_info["short_name"].astype(str)
    station_info["gbfs_station_id"] = station_info["station_id"]
    station_info["station_name"] = station_info["name"]
    station_info["lat"] = station_info["lat"]
    station_info["lng"] = station_info["lon"]
    station_info["region_id"] = station_info["region_id"].astype("string")
    station_info["capacity"] = station_info["capacity"].fillna(0).astype(int)

    regions = pd.DataFrame(system_regions_payload["data"]["regions"]).rename(columns={"name": "region_name"})
    regions["region_id"] = regions["region_id"].astype(str)

    station_dim_seed = station_info.merge(regions[["region_id", "region_name"]], on="region_id", how="left")
    station_dim_seed["is_active"] = 1
    station_dim_seed[
        ["station_id", "gbfs_station_id", "station_name", "lat", "lng", "capacity", "region_id", "region_name", "is_active"]
    ].to_csv(PROCESSED_DIR / "station_dim_seed.csv", index=False)

    print(f"Wrote field mapping: {STAGING_DIR / 'field_mapping_202409.csv'}")
    print(f"Wrote station dimension seed: {PROCESSED_DIR / 'station_dim_seed.csv'}")


if __name__ == "__main__":
    main()
