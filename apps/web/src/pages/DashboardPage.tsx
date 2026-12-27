import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Bookmark,
  Clock,
  GraduationCap,
  HeartHandshake,
  Search,
  Shield,
  Sparkles,
  Sprout,
  UserCheck,
} from "lucide-react";
import type {
  RecentlyViewedItem,
  RecommendedSchemeItem,
  SavedSchemeItem,
} from "../../../../shared/api-contracts/schemes";
import { useAuth } from "../context/AuthContext";
import {
  fetchRecentlyViewed,
  fetchRecommendations,
  fetchSavedSchemes,
} from "../lib/schemesApi";

export function DashboardPage() {
  const { user, accessToken } = useAuth();
  const navigate = useNavigate();

  const [searchQuery, setSearchQuery] = useState("");
  const [recommended, setRecommended] = useState<RecommendedSchemeItem[]>([]);
  const [recDisclaimer, setRecDisclaimer] = useState("");
  const [recentlyViewed, setRecentlyViewed] = useState<RecentlyViewedItem[]>([]);
  const [savedSchemes, setSavedSchemes] = useState<SavedSchemeItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const lang = user?.preferred_language === "mr" ? "mr" : "en";

  const loadDashboard = () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    Promise.all([
      fetchRecommendations(accessToken, 4),
      fetchRecentlyViewed(accessToken, 4),
      fetchSavedSchemes(accessToken),
    ])
      .then(([recRes, rvRes, savedRes]) => {
        setRecommended(recRes.items);
        setRecDisclaimer(recRes.disclaimer);
        setRecentlyViewed(rvRes.items);
        setSavedSchemes(savedRes.items);
      })
      .catch((err) => {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load dashboard data. Please try again."
        );
      })
      .finally(() => {
        setLoading(false);
      });
  };

  useEffect(() => {
    loadDashboard();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [accessToken]);

  const handleSearch = (e: FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim();
    navigate(q ? `/scholarships?q=${encodeURIComponent(q)}` : "/scholarships");
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      {/* Welcome & Search Header */}
      <div className="rounded-2xl border border-slate-200 bg-gradient-to-r from-[#0F2942] to-[#194066] p-6 text-white shadow-sm sm:p-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-amber-300">
              Citizen Workspace • {user?.role}
            </p>
            <h1 className="mt-1 text-2xl font-extrabold sm:text-3xl">
              Welcome, {user?.full_name}
            </h1>
            <p className="mt-1 text-sm text-slate-200">
              Explore Maharashtra & Central schemes across Scholarships, Agriculture, and
              Citizen Welfare.
            </p>
          </div>

          <div className="flex flex-wrap gap-2.5">
            <Link
              to="/profile"
              className="inline-flex items-center gap-2 rounded-xl bg-white/15 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/25"
            >
              <UserCheck className="h-4 w-4" />
              Profile & Consent
            </Link>
            {user?.role === "admin" && (
              <Link
                to="/admin/users"
                className="inline-flex items-center gap-2 rounded-xl bg-amber-400 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-amber-300"
              >
                <Shield className="h-4 w-4" />
                Admin
              </Link>
            )}
          </div>
        </div>

        <form onSubmit={handleSearch} className="mt-6 flex flex-col gap-2 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute top-3 left-3.5 h-4 w-4 text-slate-400" />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search schemes by keyword, crop, category, or portal..."
              className="w-full rounded-xl bg-white py-2.5 pr-4 pl-10 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            className="rounded-xl bg-amber-500 px-5 py-2.5 text-sm font-semibold text-slate-950 hover:bg-amber-400"
          >
            Search Schemes
          </button>
        </form>
      </div>

      {error && (
        <div
          role="alert"
          className="mt-5 flex items-center justify-between gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          <span>{error}</span>
          <button
            type="button"
            onClick={loadDashboard}
            className="rounded-lg bg-red-700 px-3 py-1 text-xs font-semibold text-white"
          >
            Retry
          </button>
        </div>
      )}

      {/* Three Domain Categories */}
      <section className="mt-8" aria-label="Core Citizen Domains">
        <h2 className="text-lg font-bold text-[#0F2942]">Explore Categories</h2>
        <div className="mt-3 grid gap-4 md:grid-cols-3">
          {[
            {
              to: "/scholarships",
              title: "Scholarships",
              subtitle: "शिष्यवृत्ती योजना",
              desc: "Filter by state, category, education level, and income ceiling.",
              icon: GraduationCap,
              badge: "bg-blue-50 text-blue-700",
            },
            {
              to: "/agriculture",
              title: "Agriculture",
              subtitle: "कृषी व शेतकरी सहाय्य",
              desc: "Farmer subsidies, micro-irrigation, crop insurance, and crop info.",
              icon: Sprout,
              badge: "bg-emerald-50 text-emerald-700",
            },
            {
              to: "/welfare",
              title: "Citizen Welfare",
              subtitle: "नागरिक कल्याण योजना",
              desc: "Women & child, youth, housing, health, social welfare & services.",
              icon: HeartHandshake,
              badge: "bg-amber-50 text-amber-800",
            },
          ].map((cat) => {
            const Icon = cat.icon;
            return (
              <Link
                key={cat.to}
                to={cat.to}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
              >
                <div className="flex items-center justify-between">
                  <span className={`inline-flex rounded-xl p-2.5 ${cat.badge}`}>
                    <Icon className="h-5 w-5" />
                  </span>
                  <span className="text-xs font-medium text-slate-500">{cat.subtitle}</span>
                </div>
                <h3 className="mt-3 text-lg font-bold text-[#0F2942]">{cat.title}</h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">{cat.desc}</p>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Recommended For You (Non-AI Basic Filtering) */}
      <section className="mt-10">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-amber-600" />
            <h2 className="text-lg font-bold text-[#0F2942]">
              Recommended Based on Your Profile
            </h2>
          </div>
          <Link to="/profile" className="text-xs font-semibold text-[#0F2942] hover:underline">
            Update profile →
          </Link>
        </div>
        {recDisclaimer && (
          <p className="mt-1 text-xs text-slate-500">{recDisclaimer}</p>
        )}

        {loading ? (
          <p className="mt-4 text-sm text-slate-500">Loading recommendations...</p>
        ) : recommended.length === 0 ? (
          <div className="mt-3 rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600">
            Complete your optional eligibility profile to see tailored scheme matches.
          </div>
        ) : (
          <div className="mt-4 grid gap-4 md:grid-cols-2">
            {recommended.map((item) => (
              <Link
                key={item.scheme.id}
                to={`/schemes/${item.scheme.slug}`}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:shadow-md"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-[#0F2942]">
                    {item.scheme.domain} • {item.scheme.state_code}
                  </span>
                  <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
                    Rule Match: {item.match_score}%
                  </span>
                </div>
                <h3 className="mt-2.5 font-bold text-[#0F2942]">
                  {lang === "mr" ? item.scheme.title.mr : item.scheme.title.en}
                </h3>
                <p className="mt-1 text-xs text-slate-600">
                  {item.match_reasons.join(" • ")}
                </p>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Recently Viewed + Saved Schemes */}
      <div className="mt-10 grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-[#0F2942]" />
            <h2 className="text-base font-bold text-[#0F2942]">Recently Viewed Schemes</h2>
          </div>
          {recentlyViewed.length === 0 ? (
            <p className="mt-3 text-xs text-slate-500">
              Schemes you open will appear here for quick access.
            </p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100">
              {recentlyViewed.map((rv) => (
                <li key={rv.scheme.id} className="py-2.5">
                  <Link
                    to={`/schemes/${rv.scheme.slug}`}
                    className="block text-sm font-semibold text-[#0F2942] hover:underline"
                  >
                    {rv.scheme.title.en}
                  </Link>
                  <span className="text-[11px] text-slate-500">
                    {rv.scheme.domain} • Viewed{" "}
                    {new Date(rv.viewed_at).toLocaleDateString()}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bookmark className="h-4 w-4 text-[#0F2942]" />
              <h2 className="text-base font-bold text-[#0F2942]">
                Saved Schemes ({savedSchemes.length})
              </h2>
            </div>
            <Link to="/saved" className="text-xs font-semibold text-[#0F2942] hover:underline">
              Manage all →
            </Link>
          </div>
          {savedSchemes.length === 0 ? (
            <p className="mt-3 text-xs text-slate-500">
              Bookmark any scholarship, agriculture, or welfare scheme to track it here.
            </p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100">
              {savedSchemes.slice(0, 4).map((s) => (
                <li key={s.id} className="flex items-center justify-between gap-2 py-2.5">
                  <Link
                    to={`/schemes/${s.scheme.slug}`}
                    className="text-sm font-semibold text-[#0F2942] hover:underline"
                  >
                    {s.scheme.title.en}
                  </Link>
                  <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-slate-700">
                    {s.status.replace("_", " ")}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
