from __future__ import annotations

import argparse
import shutil
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


TRIPDATA_BUCKET = "https://s3.amazonaws.com/tripdata"
ROOT = Path(__file__).resolve().parents[2]
RAW_TRIPS_DIR = ROOT / "data" / "raw" / "citibike" / "trips"


def discover_tripdata_key(month: str) -> str:
    prefix = f"{month}-citibike-tripdata"
    with urllib.request.urlopen(f"{TRIPDATA_BUCKET}?prefix={prefix}") as response:
        xml_bytes = response.read()

    root = ET.fromstring(xml_bytes)
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    keys = [elem.text for elem in root.findall("s3:Contents/s3:Key", ns) if elem.text]

    zip_candidates = [
        key for key in keys if key.startswith(prefix) and key.endswith(".zip") and "/JC" not in key and not key.startswith("JC")
    ]
    if not zip_candidates:
        raise SystemExit(f"No official Citi Bike trip data zip found for {month}.")

    return sorted(zip_candidates)[0]


def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url) as response, destination.open("wb") as output:
        shutil.copyfileobj(response, output)


def extract_zip(zip_path: Path, destination_dir: Path) -> list[Path]:
    destination_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(destination_dir)
    return sorted(destination_dir.rglob("*.csv"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Download official Citi Bike monthly trip data.")
    parser.add_argument("--month", default="202409", help="Month in YYYYMM format.")
    args = parser.parse_args()

    key = discover_tripdata_key(args.month)
    zip_url = f"{TRIPDATA_BUCKET}/{key}"
    zip_destination = RAW_TRIPS_DIR / f"{args.month}-citibike-tripdata.zip"
    extract_dir = RAW_TRIPS_DIR / args.month

    download_file(zip_url, zip_destination)
    csv_files = extract_zip(zip_destination, extract_dir)

    print(f"Downloaded: {zip_destination}")
    for csv_file in csv_files:
        print(f"Extracted: {csv_file}")


if __name__ == "__main__":
    main()
