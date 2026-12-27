import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bookmark, ExternalLink, Trash2 } from "lucide-react";
import type { SavedSchemeItem, SavedStatus } from "../../../../shared/api-contracts/schemes";
import { useAuth } from "../context/AuthContext";
import {
  fetchSavedSchemes,
  removeSavedScheme,
  updateSavedSchemeStatus,
} from "../lib/schemesApi";

export function SavedSchemesPage() {
  const { accessToken } = useAuth();
  const [items, setItems] = useState<SavedSchemeItem[]>([]);
  const [loading, setLoading] = useState(true);

  const loadSaved = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    try {
      const res = await fetchSavedSchemes(accessToken);
      setItems(res.items);
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    void loadSaved();
  }, [loadSaved]);

  const handleStatusChange = async (schemeId: string, status: SavedStatus) => {
    if (!accessToken) return;
    await updateSavedSchemeStatus(accessToken, schemeId, status);
    await loadSaved();
  };

  const handleRemove = async (schemeId: string) => {
    if (!accessToken) return;
    await removeSavedScheme(accessToken, schemeId);
    setItems((prev) => prev.filter((i) => i.scheme_id !== schemeId));
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-700">
        <Bookmark className="h-4 w-4" />
        Citizen Bookmarks
      </div>
      <h1 className="mt-1 text-2xl font-bold text-[#0F2942]">Saved Schemes</h1>
      <p className="mt-1 text-sm text-slate-600">
        Track schemes you are exploring or applying for across Scholarships, Agriculture,
        and Citizen Welfare.
      </p>

      {loading ? (
        <p className="mt-8 text-sm text-slate-500">Loading saved schemes...</p>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-8 text-center">
          <p className="text-sm text-slate-600">You have not bookmarked any schemes yet.</p>
          <Link
            to="/scholarships"
            className="mt-4 inline-block rounded-xl bg-[#0F2942] px-4 py-2 text-xs font-semibold text-white"
          >
            Browse Schemes
          </Link>
        </div>
      ) : (
        <div className="mt-6 space-y-4">
          {items.map((item) => (
            <div
              key={item.id}
              className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center"
            >
              <div>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-bold uppercase text-[#0F2942]">
                  {item.scheme.domain} • {item.scheme.state_code}
                </span>
                <Link
                  to={`/schemes/${item.scheme.slug}`}
                  className="mt-2 block text-base font-bold text-[#0F2942] hover:underline"
                >
                  {item.scheme.title.en}
                </Link>
                <a
                  href={item.scheme.official_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-1 inline-flex items-center gap-1 text-xs text-slate-500 hover:text-[#0F2942]"
                >
                  Official Portal <ExternalLink className="h-3 w-3" />
                </a>
              </div>

              <div className="flex items-center gap-2.5">
                <select
                  value={item.status}
                  onChange={(e) =>
                    void handleStatusChange(item.scheme_id, e.target.value as SavedStatus)
                  }
                  className="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold"
                >
                  <option value="saved">Saved</option>
                  <option value="in_progress">In Progress</option>
                  <option value="applied">Applied</option>
                </select>
                <button
                  type="button"
                  onClick={() => void handleRemove(item.scheme_id)}
                  aria-label="Remove saved scheme"
                  className="rounded-xl border border-red-200 p-2 text-red-700 hover:bg-red-50"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
