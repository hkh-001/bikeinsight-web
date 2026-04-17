from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW_TRIPS_GLOB = str(ROOT / "data" / "raw" / "citibike" / "trips" / "202409" / "*.csv")
RAW_GBFS_DIR = ROOT / "data" / "raw" / "gbfs"
DB_DIR = ROOT / "data" / "duckdb"


def load_station_base() -> tuple[pd.DataFrame, pd.DataFrame]:
    station_information_payload = json.loads((RAW_GBFS_DIR / "station_information.json").read_text(encoding="utf-8"))
    system_regions_payload = json.loads((RAW_GBFS_DIR / "system_regions.json").read_text(encoding="utf-8"))

    stations = pd.DataFrame(station_information_payload["data"]["stations"])
    stations["station_id"] = stations["short_name"].astype(str)
    stations["gbfs_station_id"] = stations["station_id"].astype(str)
    stations["station_name"] = stations["name"]
    stations["lat"] = stations["lat"]
    stations["lng"] = stations["lon"]
    stations["region_id"] = stations["region_id"].astype("string")
    stations["capacity"] = stations["capacity"].fillna(0).astype(int)

    regions = pd.DataFrame(system_regions_payload["data"]["regions"]).rename(columns={"name": "region_name"})
    regions["region_id"] = regions["region_id"].astype(str)
    return stations, regions


def main() -> None:
    try:
        import duckdb
    except ImportError as exc:
        raise SystemExit("duckdb is not installed. Run `pip install duckdb`.") from exc

    if not list(Path(ROOT / "data" / "raw" / "citibike" / "trips" / "202409").glob("*.csv")):
        raise SystemExit("No extracted Citi Bike CSV files found. Download and extract 202409 trip data first.")

    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(DB_DIR / "bikeinsight.duckdb"))

    stations, regions = load_station_base()
    conn.register("station_info_df", stations)
    conn.register("regions_df", regions)

    conn.execute(
        f"""
        create or replace table trips_raw_202409 as
        select *
        from read_csv_auto(
            '{RAW_TRIPS_GLOB}',
            union_by_name=true,
            header=true,
            all_varchar=true,
            sample_size=-1
        )
        """
    )

    conn.execute(
        """
        create or replace table trips_clean as
        with typed as (
            select
                ride_id,
                rideable_type,
                try_strptime(started_at, '%Y-%m-%d %H:%M:%S.%f') as start_time,
                try_strptime(ended_at, '%Y-%m-%d %H:%M:%S.%f') as end_time,
                start_station_name,
                trim(start_station_id) as start_station_id,
                end_station_name,
                trim(end_station_id) as end_station_id,
                try_cast(start_lat as double) as start_lat,
                try_cast(start_lng as double) as start_lng,
                try_cast(end_lat as double) as end_lat,
                try_cast(end_lng as double) as end_lng,
                member_casual
            from trips_raw_202409
        )
        select
            ride_id as trip_id,
            case
                when rideable_type = 'electric_bike' then 'e-bike'
                when rideable_type = 'classic_bike' then 'classic'
                when rideable_type = 'docked_bike' then 'classic'
                else coalesce(rideable_type, 'other')
            end as bike_type,
            start_time,
            end_time,
            cast(start_time as date) as start_date,
            extract(hour from start_time) as start_hour,
            strftime(start_time, '%A') as weekday,
            cast(date_diff('second', start_time, end_time) as bigint) as duration_sec,
            start_station_id,
            start_station_name,
            end_station_id,
            end_station_name,
            start_lat,
            start_lng,
            end_lat,
            end_lng,
            case
                when member_casual = 'member' then 'subscriber'
                when member_casual = 'casual' then 'casual'
                else coalesce(member_casual, 'unknown')
            end as user_type
        from typed
        where ride_id is not null
          and start_time is not null
          and end_time is not null
          and start_station_id is not null
          and end_station_id is not null
          and start_lat is not null
          and start_lng is not null
          and end_lat is not null
          and end_lng is not null
          and member_casual is not null
          and rideable_type is not null
          and date_diff('second', start_time, end_time) > 0
        """
    )

    conn.execute(
        """
        create or replace temp table trip_station_candidates as
        select distinct
            start_station_id as station_id,
            start_station_name as trip_station_name,
            start_lat as trip_lat,
            start_lng as trip_lng
        from trips_clean
        union
        select distinct
            end_station_id as station_id,
            end_station_name as trip_station_name,
            end_lat as trip_lat,
            end_lng as trip_lng
        from trips_clean
        """
    )

    conn.execute(
        """
        create or replace table station_dim as
        with gbfs_station_base as (
            select
                station_id,
                gbfs_station_id,
                station_name,
                lat,
                lng,
                capacity,
                region_id
            from station_info_df
            where station_id is not null
        ),
        enriched as (
            select
                coalesce(g.station_id, t.station_id) as station_id,
                g.gbfs_station_id,
                coalesce(g.station_name, t.trip_station_name) as station_name,
                coalesce(g.lat, t.trip_lat) as lat,
                coalesce(g.lng, t.trip_lng) as lng,
                coalesce(g.capacity, 0) as capacity,
                cast(g.region_id as varchar) as region_id,
                1 as is_active,
                t.trip_station_name
            from gbfs_station_base g
            full outer join trip_station_candidates t on g.station_id = t.station_id
        )
        select
            e.station_id,
            e.gbfs_station_id,
            e.station_name,
            e.lat,
            e.lng,
            cast(e.capacity as integer) as capacity,
            e.region_id,
            r.region_name,
            e.is_active,
            e.trip_station_name
        from enriched e
        left join regions_df r on e.region_id = r.region_id
        where e.station_id is not null
        """
    )

    conn.execute(
        """
        create or replace table od_agg as
        select
            start_date as date,
            start_hour as time_bucket,
            start_station_id as origin_station_id,
            end_station_id as dest_station_id,
            so.region_id as origin_region_id,
            sd.region_id as dest_region_id,
            count(*) as flow_count,
            round(avg(duration_sec), 2) as avg_duration_sec
        from trips_clean t
        left join station_dim so on t.start_station_id = so.station_id
        left join station_dim sd on t.end_station_id = sd.station_id
        group by 1,2,3,4,5,6
        """
    )

    conn.execute(
        """
        create or replace table station_daily_profile as
        with departures as (
            select
                start_date as date,
                start_station_id as station_id,
                count(*) as depart_count,
                round(avg(duration_sec), 2) as avg_duration_sec
            from trips_clean
            group by 1,2
        ),
        arrivals as (
            select
                start_date as date,
                end_station_id as station_id,
                count(*) as arrive_count
            from trips_clean
            group by 1,2
        ),
        peak_hours as (
            select
                start_date as date,
                start_station_id as station_id,
                start_hour as peak_hour,
                row_number() over (
                    partition by start_date, start_station_id
                    order by count(*) desc, start_hour asc
                ) as rn
            from trips_clean
            group by 1,2,3
        )
        select
            coalesce(d.date, a.date) as date,
            coalesce(d.station_id, a.station_id) as station_id,
            coalesce(d.depart_count, 0) as depart_count,
            coalesce(a.arrive_count, 0) as arrive_count,
            coalesce(d.depart_count, 0) - coalesce(a.arrive_count, 0) as net_outflow,
            coalesce(d.avg_duration_sec, 0) as avg_duration_sec,
            p.peak_hour
        from departures d
        full outer join arrivals a on d.date = a.date and d.station_id = a.station_id
        left join peak_hours p
          on coalesce(d.date, a.date) = p.date
         and coalesce(d.station_id, a.station_id) = p.station_id
         and p.rn = 1
        """
    )

    conn.close()

    print("DuckDB real-data tables initialized:")
    print("- trips_raw_202409")
    print("- trips_clean")
    print("- station_dim")
    print("- od_agg")
    print("- station_daily_profile")


if __name__ == "__main__":
    main()
