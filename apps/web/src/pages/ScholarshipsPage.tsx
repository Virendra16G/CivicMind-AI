import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { GraduationCap, Search } from "lucide-react";
import type { SchemeItem } from "../../../../shared/api-contracts/schemes";
import { SchemeCard } from "../components/SchemeCard";
import { useAuth } from "../context/AuthContext";
import {
  fetchSavedSchemes,
  fetchSchemes,
  removeSavedScheme,
  saveSchemeBookmark,
} from "../lib/schemesApi";

export function ScholarshipsPage() {
  const { accessToken } = useAuth();
  const [searchParams] = useSearchParams();

  const [q, setQ] = useState(searchParams.get("q") || "");
  const [stateCode, setStateCode] = useState("MH");
  const [category, setCategory] = useState("");
  const [educationLevel, setEducationLevel] = useState("");
  const [maxIncome, setMaxIncome] = useState("");
  const [sortBy, setSortBy] = useState<"updated_at" | "title" | "deadline">("deadline");
  const [page, setPage] = useState(1);

  const [items, setItems] = useState<SchemeItem[]>([]);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [savedIds, setSavedIds] = useState<Set<string>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const clearFilters = () => {
    setQ("");
    setStateCode("MH");
    setCategory("");
    setEducationLevel("");
    setMaxIncome("");
    setSortBy("deadline");
    setPage(1);
  };

  const loadSchemes = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchSchemes({
        domain: "scholarship",
        state_code: stateCode,
        category: category || undefined,
        education_level: educationLevel || undefined,
        max_income: maxIncome ? Number(maxIncome) : undefined,
        q: q.trim() || undefined,
        sort_by: sortBy,
        sort_order: sortBy === "title" ? "asc" : "desc",
        page,
        page_size: 9,
      });
      setItems(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load scholarships.");
    } finally {
      setLoading(false);
    }
  }, [stateCode, category, educationLevel, maxIncome, q, sortBy, page]);

  useEffect(() => {
    void loadSchemes();
  }, [loadSchemes]);

  useEffect(() => {
    if (!accessToken) return;
    fetchSavedSchemes(accessToken)
      .then((res) => setSavedIds(new Set(res.items.map((i) => i.scheme_id))))
      .catch(() => {});
  }, [accessToken]);

  const handleToggleSave = async (schemeId: string) => {
    if (!accessToken) return;
    if (savedIds.has(schemeId)) {
      await removeSavedScheme(accessToken, schemeId);
      setSavedIds((prev) => {
        const next = new Set(prev);
        next.delete(schemeId);
        return next;
      });
    } else {
      await saveSchemeBookmark(accessToken, schemeId);
      setSavedIds((prev) => new Set(prev).add(schemeId));
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-blue-700">
        <GraduationCap className="h-4 w-4" />
        Scholarship Intelligence • शिष्यवृत्ती मार्गदर्शन
      </div>
      <h1 className="mt-1 text-2xl font-bold text-[#0F2942] sm:text-3xl">
        Scholarships Directory
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        Filter by state, category, education level, and annual family income. Sample records
        are clearly labeled—always verify final terms on official portals.
      </p>

      {/* Filters */}
      <div className="mt-6 grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-6">
        <div className="relative lg:col-span-2">
          <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
          <input
            type="search"
            value={q}
            onChange={(e) => {
              setPage(1);
              setQ(e.target.value);
            }}
            placeholder="Search scholarships..."
            className="w-full rounded-xl border border-slate-300 py-2 pr-3 pl-9 text-sm"
          />
        </div>

        <select
          value={stateCode}
          onChange={(e) => {
            setPage(1);
            setStateCode(e.target.value);
          }}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="MH">Maharashtra + Central</option>
          <option value="ALL">All States</option>
        </select>

        <select
          value={category}
          onChange={(e) => {
            setPage(1);
            setCategory(e.target.value);
          }}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Categories</option>
          {["General", "OBC", "SC", "ST", "EWS", "SEBC", "VJNT", "SBC"].map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>

        <select
          value={educationLevel}
          onChange={(e) => {
            setPage(1);
            setEducationLevel(e.target.value);
          }}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Education Levels</option>
          <option value="higher_secondary">Higher Secondary (12th)</option>
          <option value="diploma">Diploma</option>
          <option value="undergraduate">Undergraduate</option>
          <option value="postgraduate">Postgraduate</option>
        </select>

        <input
          type="number"
          min={0}
          value={maxIncome}
          onChange={(e) => {
            setPage(1);
            setMaxIncome(e.target.value);
          }}
          placeholder="Your income (INR)"
          className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
        />
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
        <div className="flex items-center gap-3">
          <span>Showing {total} matching scholarship record(s)</span>
          <button
            type="button"
            onClick={clearFilters}
            className="font-semibold text-[#0F2942] hover:underline"
          >
            Clear Filters
          </button>
        </div>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as "updated_at" | "title" | "deadline")}
          className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs"
        >
          <option value="deadline">Sort by Deadline</option>
          <option value="title">Sort by Title (A-Z)</option>
          <option value="updated_at">Sort by Recently Updated</option>
        </select>
      </div>

      {error ? (
        <div role="alert" className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </div>
      ) : loading ? (
        <p className="mt-8 text-sm text-slate-500">Loading scholarships...</p>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          <p>No scholarships matched your current filter criteria.</p>
          <button
            type="button"
            onClick={clearFilters}
            className="mt-3 rounded-xl bg-[#0F2942] px-4 py-2 text-xs font-semibold text-white"
          >
            Reset All Filters
          </button>
        </div>
      ) : (
        <div className="mt-5 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {items.map((scheme) => (
            <SchemeCard
              key={scheme.id}
              scheme={scheme}
              isSaved={savedIds.has(scheme.id)}
              onToggleSave={accessToken ? (id) => void handleToggleSave(id) : undefined}
            />
          ))}
        </div>
      )}

      {totalPages > 1 && (
        <div className="mt-8 flex items-center justify-center gap-3 text-sm">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 disabled:opacity-40"
          >
            Previous
          </button>
          <span className="text-xs text-slate-600">
            Page {page} of {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
