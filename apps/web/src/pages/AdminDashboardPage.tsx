import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  CheckCircle2,
  FileText,
  Globe,
  Shield,
  Users,
  XCircle,
} from "lucide-react";
import type {
  AdminOverviewStats,
  AllowlistEntry,
  SourceRecord,
} from "../../../../shared/api-contracts/cms";
import type { SchemeItem } from "../../../../shared/api-contracts/schemes";
import { useAuth } from "../context/AuthContext";
import {
  addAllowlistDomain,
  fetchAdminOverview,
  fetchAllowlist,
  fetchCmsSchemes,
  fetchSources,
  markSchemeLifecycle,
  runSchemeWorkflowAction,
  verifySource,
} from "../lib/cmsApi";

export function AdminDashboardPage() {
  const { accessToken } = useAuth();
  const [stats, setStats] = useState<AdminOverviewStats | null>(null);
  const [schemes, setSchemes] = useState<SchemeItem[]>([]);
  const [sources, setSources] = useState<SourceRecord[]>([]);
  const [allowlist, setAllowlist] = useState<AllowlistEntry[]>([]);
  const [tab, setTab] = useState<"review" | "sources" | "allowlist">("review");

  const [newHost, setNewHost] = useState("");
  const [newOrg, setNewOrg] = useState("");
  const [newJurisdiction, setNewJurisdiction] = useState("MH");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (!accessToken) return;
    setError(null);
    try {
      const [ov, sc, src, al] = await Promise.all([
        fetchAdminOverview(accessToken),
        fetchCmsSchemes(accessToken),
        fetchSources(accessToken),
        fetchAllowlist(accessToken),
      ]);
      setStats(ov);
      setSchemes(sc.items);
      setSources(src.items);
      setAllowlist(al);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin dashboard.");
    }
  }, [accessToken]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleWorkflow = async (
    schemeId: string,
    action: "verify" | "publish" | "reject" | "archive"
  ) => {
    if (!accessToken) return;
    const reason = window.prompt(`Enter audit reason for '${action}' (min 5 chars):`);
    if (!reason || reason.trim().length < 5) return;
    setError(null);
    setMessage(null);
    try {
      await runSchemeWorkflowAction(accessToken, schemeId, action, reason.trim());
      setMessage(`Scheme '${action}' completed and audited.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed.");
    }
  };

  const handleMarkStatus = async (
    schemeId: string,
    status: "expired" | "withdrawn" | "needs_reverification"
  ) => {
    if (!accessToken) return;
    const reason = window.prompt(`Enter audit reason for marking '${status}' (min 5 chars):`);
    if (!reason || reason.trim().length < 5) return;
    try {
      await markSchemeLifecycle(accessToken, schemeId, status, reason.trim());
      setMessage(`Scheme marked '${status}'.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed.");
    }
  };

  const handleVerifySource = async (sourceId: string, status: "verified" | "rejected") => {
    if (!accessToken) return;
    const reason = window.prompt(`Audit reason for source '${status}' (min 5 chars):`);
    if (!reason || reason.trim().length < 5) return;
    try {
      await verifySource(accessToken, sourceId, status, reason.trim());
      setMessage(`Source marked '${status}'.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Source verification failed.");
    }
  };

  const handleAddAllowlist = async (e: FormEvent) => {
    e.preventDefault();
    if (!accessToken) return;
    setError(null);
    try {
      await addAllowlistDomain(accessToken, {
        hostname: newHost.trim(),
        organization_name: newOrg.trim(),
        jurisdiction: newJurisdiction,
        notes: "Added via Admin Dashboard",
      });
      setNewHost("");
      setNewOrg("");
      setMessage("Approved official hostname added to allowlist.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add hostname.");
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-700">
            <Shield className="h-4 w-4" />
            Phase 3 Governance & Verification Console
          </div>
          <h1 className="mt-1 text-2xl font-bold text-[#0F2942] sm:text-3xl">
            Admin Overview Dashboard
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/cms"
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-[#0F2942] hover:bg-slate-50"
          >
            <FileText className="h-4 w-4" />
            Content Studio
          </Link>
          <Link
            to="/admin/users"
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#0F2942] px-4 py-2 text-xs font-semibold text-white hover:bg-[#173b5e]"
          >
            <Users className="h-4 w-4" />
            Manage Users & Roles
          </Link>
        </div>
      </div>

      {error && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}
      {message && (
        <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          {message}
        </div>
      )}

      {/* KPI Overview Grid */}
      {stats && (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: "Total Schemes", value: stats.total_schemes, sub: `${stats.sample_schemes} sample dev` },
            { label: "Pending Reviews", value: stats.pending_reviews, sub: `${stats.verified_schemes} verified awaiting publish` },
            { label: "Published Schemes", value: stats.published_schemes, sub: `${stats.expired_schemes} expired` },
            {
              label: "Sources & PDFs",
              value: `${stats.verified_sources}/${stats.total_sources}`,
              sub: `${stats.allowlisted_domains} allowlisted hosts • ${stats.total_documents} PDFs`,
            },
          ].map((kpi) => (
            <div key={kpi.label} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <p className="text-xs font-semibold uppercase text-slate-500">{kpi.label}</p>
              <p className="mt-2 text-3xl font-extrabold text-[#0F2942]">{kpi.value}</p>
              <p className="mt-1 text-xs text-slate-500">{kpi.sub}</p>
            </div>
          ))}
        </div>
      )}

      {/* Tabs */}
      <div className="mt-8 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: "review" as const, label: `Scheme Verification Queue (${schemes.length})` },
          { id: "sources" as const, label: `Official Sources (${sources.length})` },
          { id: "allowlist" as const, label: `Domain Allowlist (${allowlist.length})` },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`rounded-xl px-4 py-2 text-xs font-semibold ${
              tab === t.id
                ? "bg-[#0F2942] text-white"
                : "border border-slate-200 bg-white text-slate-700"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "review" && (
        <div className="mt-5 space-y-3">
          {schemes.map((s) => (
            <div
              key={s.id}
              className="flex flex-col justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm lg:flex-row lg:items-center"
            >
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-bold uppercase text-[#0F2942]">
                    {s.status.replace(/_/g, " ")}
                  </span>
                  <span className="text-xs text-slate-500">
                    {s.domain} • {s.state_code}
                  </span>
                  {s.is_sample_record && (
                    <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-900">
                      Sample
                    </span>
                  )}
                </div>
                <p className="mt-1.5 font-bold text-[#0F2942]">{s.title.en}</p>
                <p className="text-xs text-slate-500">{s.official_url}</p>
              </div>

              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  onClick={() => void handleWorkflow(s.id, "verify")}
                  className="inline-flex items-center gap-1 rounded-lg bg-blue-700 px-2.5 py-1.5 text-xs font-semibold text-white"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Verify
                </button>
                <button
                  type="button"
                  onClick={() => void handleWorkflow(s.id, "publish")}
                  className="rounded-lg bg-emerald-700 px-2.5 py-1.5 text-xs font-semibold text-white"
                >
                  Publish
                </button>
                <button
                  type="button"
                  onClick={() => void handleWorkflow(s.id, "reject")}
                  className="inline-flex items-center gap-1 rounded-lg bg-red-700 px-2.5 py-1.5 text-xs font-semibold text-white"
                >
                  <XCircle className="h-3.5 w-3.5" /> Reject
                </button>
                <button
                  type="button"
                  onClick={() => void handleMarkStatus(s.id, "needs_reverification")}
                  className="rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-amber-900"
                >
                  Reverify
                </button>
                <button
                  type="button"
                  onClick={() => void handleMarkStatus(s.id, "expired")}
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-semibold text-slate-700"
                >
                  Expired
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "sources" && (
        <div className="mt-5 space-y-3">
          {sources.length === 0 ? (
            <p className="text-sm text-slate-500">
              No source records registered yet. Add sources from Content Studio.
            </p>
          ) : (
            sources.map((src) => (
              <div
                key={src.id}
                className="flex flex-col justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                        src.official_domain_status === "allowlisted_official"
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-amber-100 text-amber-900"
                      }`}
                    >
                      {src.official_domain_status}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-slate-700">
                      {src.verification_status}
                    </span>
                  </div>
                  <p className="mt-1 font-bold text-[#0F2942]">{src.source_organization}</p>
                  <p className="text-xs text-slate-600">{src.source_url}</p>
                  <p className="text-[11px] text-slate-500">
                    v{src.document_version} • SHA-256: {src.content_hash.slice(0, 14)}...
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => void handleVerifySource(src.id, "verified")}
                    className="rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white"
                  >
                    Verify Source
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleVerifySource(src.id, "rejected")}
                    className="rounded-lg bg-red-700 px-3 py-1.5 text-xs font-semibold text-white"
                  >
                    Reject
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {tab === "allowlist" && (
        <div className="mt-5 space-y-6">
          <form
            onSubmit={(e) => void handleAddAllowlist(e)}
            className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:grid-cols-5"
          >
            <input
              type="text"
              required
              value={newHost}
              onChange={(e) => setNewHost(e.target.value)}
              placeholder="exact.hostname.gov.in"
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="text"
              required
              value={newOrg}
              onChange={(e) => setNewOrg(e.target.value)}
              placeholder="Official Department / Organization"
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs sm:col-span-2"
            />
            <select
              value={newJurisdiction}
              onChange={(e) => setNewJurisdiction(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
            >
              <option value="MH">Maharashtra (MH)</option>
              <option value="CENTRAL">Central India</option>
            </select>
            <button
              type="submit"
              className="rounded-xl bg-[#0F2942] px-4 py-2 text-xs font-semibold text-white"
            >
              Add to Allowlist
            </button>
          </form>

          <div className="grid gap-3 sm:grid-cols-2">
            {allowlist.map((entry) => (
              <div
                key={entry.id}
                className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-white p-4"
              >
                <Globe className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                <div>
                  <p className="font-mono text-xs font-bold text-[#0F2942]">
                    {entry.hostname}
                  </p>
                  <p className="text-xs text-slate-600">{entry.organization_name}</p>
                  <p className="text-[11px] text-slate-500">
                    Jurisdiction: {entry.jurisdiction} • {entry.trust_tier}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
