from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "data"


@dataclass(frozen=True)
class Settings:
    app_name: str = "BikeInsight API"
    app_version: str = "0.1.0"
    data_dir: Path = DATA_DIR
    raw_dir: Path = DATA_DIR / "raw"
    duckdb_dir: Path = DATA_DIR / "duckdb"
    duckdb_path: Path = DATA_DIR / "duckdb" / "bikeinsight.duckdb"
    default_top_n: int = 10


settings = Settings()
