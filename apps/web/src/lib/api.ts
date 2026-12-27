import type {
  DatabaseCheckResponse,
  HealthResponse,
} from "../../../../shared/api-contracts/health";

export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, "") ||
  "http://localhost:8000";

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
