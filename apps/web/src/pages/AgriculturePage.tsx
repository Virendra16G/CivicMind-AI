import { useCallback, useEffect, useState } from "react";
import { Search, Sprout } from "lucide-react";
import type { SchemeItem } from "../../../../shared/api-contracts/schemes";
import { SchemeCard } from "../components/SchemeCard";
import { useAuth } from "../context/AuthContext";
import {
  fetchSavedSchemes,
  fetchSchemes,
  removeSavedScheme,
  saveSchemeBookmark,
} from "../lib/schemesApi";

const AGRI_CATEGORIES = [
  { id: "", label: "All Farmer Support" },
  { id: "income_support", label: "Income Support" },
  { id: "irrigation_subsidy", label: "Irrigation Subsidies" },
  { id: "crop_insurance", label: "Crop Insurance" },
];

export function AgriculturePage() {
  const { accessToken } = useAuth();
  const [subCategory, setSubCategory] = useState("");
  const [q, setQ] = useState("");
  const [lang, setLang] = useState<"en" | "mr">("en");
  const [items, setItems] = useState<SchemeItem[]>([]);
  const [savedIds, setSavedIds] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);

  const loadSchemes = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetchSchemes({
        domain: "agriculture",
        sub_category: subCategory || undefined,
        q: q.trim() || undefined,
        page_size: 12,
      });
      setItems(res.items);
    } finally {
      setLoading(false);
    }
  }, [subCategory, q]);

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
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-700">
            <Sprout className="h-4 w-4" />
            Agriculture Intelligence • कृषी व शेतकरी सहाय्य
          </div>
          <h1 className="mt-1 text-2xl font-bold text-[#0F2942] sm:text-3xl">
            Farmer Schemes, Subsidies & Crop Support
          </h1>
        </div>

        <div className="inline-flex rounded-xl border border-slate-300 bg-white p-1 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setLang("en")}
            className={`rounded-lg px-3 py-1.5 ${
              lang === "en" ? "bg-[#0F2942] text-white" : "text-slate-600"
            }`}
          >
            English
          </button>
          <button
            type="button"
            onClick={() => setLang("mr")}
            className={`rounded-lg px-3 py-1.5 ${
              lang === "mr" ? "bg-[#0F2942] text-white" : "text-slate-600"
            }`}
          >
            मराठी
          </button>
        </div>
      </div>

      {/* Category Chips + Search */}
      <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-2">
          {AGRI_CATEGORIES.map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => setSubCategory(cat.id)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                subCategory === cat.id
                  ? "bg-emerald-700 text-white"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search by crop (e.g., Sugarcane, Cotton)..."
            className="w-full rounded-xl border border-slate-300 bg-white py-2 pr-3 pl-9 text-sm"
          />
        </div>
      </div>

      {loading ? (
        <p className="mt-8 text-sm text-slate-500">Loading agriculture schemes...</p>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          No agriculture schemes matched your search.
        </div>
      ) : (
        <div className="mt-6 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {items.map((scheme) => (
            <SchemeCard
              key={scheme.id}
              scheme={scheme}
              lang={lang}
              isSaved={savedIds.has(scheme.id)}
              onToggleSave={accessToken ? (id) => void handleToggleSave(id) : undefined}
            />
          ))}
        </div>
      )}
    </div>
  );
}
