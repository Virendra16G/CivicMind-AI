import { Platform } from "react-native";

export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  environment: string;
  api_version: string;
  timestamp: string;
  database: {
    connected: boolean;
    database_name: string;
    latency_ms: number | null;
    error: string | null;
  };
}

export interface DatabaseCheckResponse {
  status: "ok" | "error";
  database_name: string;
  collection: string;
  ping_ok: boolean;
  read_write_verified: boolean;
  latency_ms: number | null;
  last_heartbeat_id: string | null;
  checked_at: string;
  error: string | null;
}

const DEFAULT_BASE_URL =
  Platform.OS === "android" ? "http://10.0.2.2:8000" : "http://localhost:8000";

export const API_BASE_URL = (
  process.env.EXPO_PUBLIC_API_BASE_URL || DEFAULT_BASE_URL
).replace(/\/+$/, "");

export async function fetchApiHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/health`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Health check failed with HTTP ${response.status}`);
  }
  return (await response.json()) as HealthResponse;
}

export async function fetchDatabaseCheck(): Promise<DatabaseCheckResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/health/db`, {
    headers: { Accept: "application/json" },
  });
  const data = (await response.json()) as DatabaseCheckResponse;
  if (!response.ok && data.status !== "error") {
    throw new Error(`Database check failed with HTTP ${response.status}`);
  }
  return data;
}
