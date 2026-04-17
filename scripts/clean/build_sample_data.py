from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"


def main() -> None:
    trips = pd.read_csv(RAW / "trips_sample.csv")
    stations = pd.read_csv(RAW / "station_dim.csv")

    trips["start_time"] = pd.to_datetime(trips["start_time"])
    trips["end_time"] = pd.to_datetime(trips["end_time"])
    trips["start_date"] = trips["start_time"].dt.date

    PROCESSED.mkdir(parents=True, exist_ok=True)
    trips.to_csv(PROCESSED / "trips_clean.csv", index=False)
    stations.to_csv(PROCESSED / "station_dim_clean.csv", index=False)
    print("Processed sample datasets written to data/processed")


if __name__ == "__main__":
    main()
