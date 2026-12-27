/**
 * Shared Phase 0 API contracts for Web (apps/web) and Mobile (apps/mobile).
 * Must stay synchronized with backend/app/schemas/health.py.
 */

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

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    request_id: string;
  };
}
