export interface ApiEnvelope<T> {
  meta: {
    request_id: string;
    filters: Record<string, unknown>;
    generated_at: string;
    backend_mode: string;
  };
  data: T;
}

export interface GlobalFilters {
  start_date: string;
  end_date: string;
  time_granularity: "hour" | "day" | "week" | "month";
  region_ids: string[];
  station_ids: string[];
  user_type?: string;
  bike_type?: string;
  top_n: number;
}

export interface DataCoverage {
  history_start_date: string | null;
  history_end_date: string | null;
  default_start_date: string | null;
  default_end_date: string | null;
  history_label: string | null;
}

export interface StationPoint {
  station_id: string;
  station_name: string;
  lat: number;
  lng: number;
  capacity: number;
  region_id: string;
  region_name: string;
  ride_count?: number;
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}
