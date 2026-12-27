import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  CheckCircle2,
  Database,
  RefreshCw,
  Server,
  XCircle,
} from "lucide-react";
import type {
  DatabaseCheckResponse,
  HealthResponse,
} from "../../../../shared/api-contracts/health";
import { API_BASE_URL, fetchApiHealth, fetchDatabaseCheck } from "../lib/api";

export function ApiConnectivityPanel() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [dbCheck, setDbCheck] = useState<DatabaseCheckResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runChecks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthData, dbData] = await Promise.all([
        fetchApiHealth(),
        fetchDatabaseCheck(),
      ]);
      setHealth(healthData);
      setDbCheck(dbData);
    } catch (err) {
      setHealth(null);
      setDbCheck(null);
      setError(
        err instanceof Error
          ? err.message
          : "Unable to reach the FastAPI backend. Ensure uvicorn is running on port 8000."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void runChecks();
  }, [runChecks]);

  return (
    <section
      id="connectivity"
      className="mx-auto max-w-6xl px-4 py-14 sm:px-6"
      aria-labelledby="connectivity-heading"
    >
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-col gap-4 border-b border-slate-100 pb-6 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
              <Activity className="h-3.5 w-3.5 text-[#0F2942]" />
              Phase 0 Development Diagnostics
            </div>
            <h2
              id="connectivity-heading"
              className="mt-2 text-2xl font-bold tracking-tight text-[#0F2942]"
            >
              Backend & MongoDB Connectivity Test
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Target API:{" "}
              <code className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-800">
                {API_BASE_URL}/api/v1
              </code>
            </p>
          </div>

          <button
            type="button"
            onClick={() => void runChecks()}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#0F2942] px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#173b5e] disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            {loading ? "Checking..." : "Re-test Connection"}
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="mt-6 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800"
          >
            <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
            <div>
              <p className="font-semibold">Backend Connection Failed</p>
              <p className="mt-0.5 text-red-700">{error}</p>
            </div>
          </div>
        )}

        <div className="mt-6 grid gap-4 md:grid-cols-2">
          {/* FastAPI Health Card */}
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                <Server className="h-4 w-4 text-[#0F2942]" />
                FastAPI Health (<code>/api/v1/health</code>)
              </div>
              {health ? (
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                    health.status === "ok"
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-amber-100 text-amber-800"
                  }`}
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {health.status.toUpperCase()}
                </span>
              ) : (
                <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                  {loading ? "CHECKING" : "OFFLINE"}
                </span>
              )}
            </div>

            {health && (
              <dl className="mt-4 space-y-2 text-xs text-slate-600">
                <div className="flex justify-between">
                  <dt>Service</dt>
                  <dd className="font-medium text-slate-900">{health.service}</dd>
                </div>
                <div className="flex justify-between">
                  <dt>Environment</dt>
                  <dd className="font-medium text-slate-900">{health.environment}</dd>
                </div>
                <div className="flex justify-between">
                  <dt>API Version</dt>
                  <dd className="font-medium text-slate-900">{health.api_version}</dd>
                </div>
                <div className="flex justify-between">
                  <dt>DB Ping Latency</dt>
                  <dd className="font-medium text-slate-900">
                    {health.database.latency_ms !== null
                      ? `${health.database.latency_ms} ms`
                      : "N/A"}
                  </dd>
                </div>
              </dl>
            )}
          </div>

          {/* MongoDB Connectivity Card */}
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                <Database className="h-4 w-4 text-[#0F2942]" />
                MongoDB Async (<code>/api/v1/health/db</code>)
              </div>
              {dbCheck ? (
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                    dbCheck.status === "ok"
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-red-100 text-red-800"
                  }`}
                >
                  {dbCheck.status === "ok" ? (
                    <CheckCircle2 className="h-3.5 w-3.5" />
                  ) : (
                    <XCircle className="h-3.5 w-3.5" />
                  )}
                  {dbCheck.status === "ok" ? "CONNECTED" : "ERROR"}
                </span>
              ) : (
                <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                  {loading ? "CHECKING" : "OFFLINE"}
                </span>
              )}
            </div>

            {dbCheck && (
              <dl className="mt-4 space-y-2 text-xs text-slate-600">
                <div className="flex justify-between">
                  <dt>Database</dt>
                  <dd className="font-medium text-slate-900">{dbCheck.database_name}</dd>
                </div>
                <div className="flex justify-between">
                  <dt>Test Collection</dt>
                  <dd className="font-mono text-slate-900">{dbCheck.collection}</dd>
                </div>
                <div className="flex justify-between">
                  <dt>Read / Write Verified</dt>
                  <dd className="font-medium text-slate-900">
                    {dbCheck.read_write_verified ? "Yes (PyMongo Async)" : "No"}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt>Round-Trip Latency</dt>
                  <dd className="font-medium text-slate-900">
                    {dbCheck.latency_ms !== null ? `${dbCheck.latency_ms} ms` : "N/A"}
                  </dd>
                </div>
              </dl>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
