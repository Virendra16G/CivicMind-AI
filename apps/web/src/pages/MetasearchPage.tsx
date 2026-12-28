import { useState, type FormEvent } from "react";
import {
  AlertTriangle,
  ExternalLink,
  Globe,
  PlusCircle,
  Search,
  ShieldCheck,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import {
  runMetasearchQuery,
  submitToMetasearchQueue,
  type MetasearchQueryResponse,
  type MetasearchResultItem,
  type SchemeDomain,
} from "../lib/metasearchApi";

export function MetasearchPage() {
  const { accessToken } = useAuth();
  const [query, setQuery] = useState("");
  const [domain, setDomain] = useState<SchemeDomain | "">("");
  const [result, setResult] = useState<MetasearchQueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [queueMsg, setQueueMsg] = useState<string | null>(null);

  const handleSearch = async (e: FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setQueueMsg(null);
    try {
      const res = await runMetasearchQuery({
        query: query.trim(),
        domain: domain || null,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Metasearch query failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleQueue = async (item: MetasearchResultItem) => {
    if (!accessToken || !result) return;
    setQueueMsg(null);
    try {
      await submitToMetasearchQueue(accessToken, {
        title: item.title,
        url: item.url,
        snippet: item.snippet || item.title,
        domain: result.classified_domain,
        published_date: item.published_date,
      });
      setQueueMsg(`Submitted '${item.hostname}' to the Admin Review Queue for verification.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not queue result.");
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-700">
        <Globe className="h-4 w-4" />
        Independent Government-First Metasearch
      </div>
      <h1 className="mt-1 text-2xl font-bold text-[#0F2942] sm:text-3xl">
        Search Official Portals & Live Web Sources
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        Strictly separates verified official & allowlisted institutional portals from general
        unverified web pages. Live results never enter AI RAG without Admin review.
      </p>

      <form
        onSubmit={(e) => void handleSearch(e)}
        className="mt-6 flex flex-col gap-2.5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
          <input
            type="search"
            required
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g., Maharashtra MahaDBT OBC scholarship notification 2026..."
            className="w-full rounded-xl border border-slate-300 py-2 pr-3 pl-9 text-sm"
          />
        </div>
        <select
          value={domain}
          onChange={(e) => setDomain(e.target.value as SchemeDomain | "")}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">Auto-Detect Domain</option>
          <option value="scholarship">Scholarships</option>
          <option value="agriculture">Agriculture</option>
          <option value="welfare">Citizen Welfare</option>
        </select>
        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-[#0F2942] px-5 py-2 text-sm font-semibold text-white hover:bg-[#173b5e] disabled:opacity-60"
        >
          {loading ? "Searching..." : "Search"}
        </button>
      </form>

      {error && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}
      {queueMsg && (
        <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          {queueMsg}
        </div>
      )}

      {result && (
        <div className="mt-6 space-y-8">
          <div className="rounded-xl border border-slate-200 bg-slate-100/70 px-4 py-3 text-xs text-slate-700">
            Domain: <strong className="uppercase">{result.classified_domain}</strong> • Intent:{" "}
            <code>{result.classified_intent}</code> • Providers:{" "}
            {result.providers_queried.join(", ")}
            {result.cached && " (Cached)"}
            {result.provider_errors.length > 0 && (
              <span className="ml-2 text-amber-800">
                • Provider notice: {result.provider_errors.join("; ")}
              </span>
            )}
          </div>

          {/* Bucket 1: Verified Official & Recognized Institutional */}
          <section>
            <h2 className="flex items-center gap-2 text-lg font-bold text-[#0F2942]">
              <ShieldCheck className="h-5 w-5 text-emerald-700" />
              Official & Recognized Institutional Sources (
              {result.official_and_institutional_results.length})
            </h2>
            {result.official_and_institutional_results.length === 0 ? (
              <p className="mt-2 text-sm text-slate-500">
                No allowlisted official portal results returned for this query (ensure SearXNG
                or a configured search provider is running).
              </p>
            ) : (
              <div className="mt-3 space-y-3">
                {result.official_and_institutional_results.map((item) => (
                  <article
                    key={item.canonical_url}
                    className="rounded-2xl border border-emerald-200 bg-white p-4 shadow-sm"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                          item.trust_tier === "verified_official_source"
                            ? "bg-emerald-100 text-emerald-900"
                            : "bg-blue-100 text-blue-900"
                        }`}
                      >
                        {item.trust_label}
                      </span>
                      {item.published_date && (
                        <span className="text-xs text-slate-500">Date: {item.published_date}</span>
                      )}
                    </div>
                    <a
                      href={item.url}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-2 inline-flex items-center gap-1 text-base font-bold text-[#0F2942] hover:underline"
                    >
                      {item.title}
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                    <p className="text-xs text-slate-500">{item.hostname}</p>
                    <p className="mt-1.5 text-sm text-slate-700">{item.snippet}</p>
                    {accessToken && (
                      <button
                        type="button"
                        onClick={() => void handleQueue(item)}
                        className="mt-3 inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1 text-xs font-semibold text-[#0F2942] hover:bg-slate-50"
                      >
                        <PlusCircle className="h-3.5 w-3.5" />
                        Submit to Admin Review Queue
                      </button>
                    )}
                  </article>
                ))}
              </div>
            )}
          </section>

          {/* Bucket 2: General & Unverified Web Results */}
          <section>
            <h2 className="flex items-center gap-2 text-lg font-bold text-slate-800">
              <AlertTriangle className="h-5 w-5 text-amber-600" />
              General Web & Unverified Results ({result.general_and_unverified_results.length})
            </h2>
            <p className="mt-1 text-xs text-slate-500">{result.disclaimer}</p>
            <div className="mt-3 space-y-3">
              {result.general_and_unverified_results.map((item) => (
                <article
                  key={item.canonical_url}
                  className="rounded-2xl border border-slate-200 bg-white p-4"
                >
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-slate-600">
                    {item.trust_label}
                  </span>
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-1.5 block text-sm font-bold text-slate-800 hover:underline"
                  >
                    {item.title}
                  </a>
                  <p className="text-xs text-slate-500">{item.hostname}</p>
                  <p className="mt-1 text-xs text-slate-600">{item.snippet}</p>
                </article>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
