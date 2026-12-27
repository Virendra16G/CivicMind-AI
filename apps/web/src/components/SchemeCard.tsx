import { Link } from "react-router-dom";
import { Bookmark, BookmarkCheck, Calendar, ExternalLink } from "lucide-react";
import type { SchemeItem } from "../../../../shared/api-contracts/schemes";

interface SchemeCardProps {
  scheme: SchemeItem;
  isSaved?: boolean;
  onToggleSave?: (schemeId: string) => void;
  lang?: "en" | "mr";
}

export function SchemeCard({
  scheme,
  isSaved = false,
  onToggleSave,
  lang = "en",
}: SchemeCardProps) {
  const title = lang === "mr" ? scheme.title.mr : scheme.title.en;
  const summary = lang === "mr" ? scheme.summary.mr : scheme.summary.en;
  const dept = lang === "mr" ? scheme.department.mr : scheme.department.en;

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-bold uppercase text-[#0F2942]">
              {scheme.state_code} • {scheme.sub_category.replace(/_/g, " ")}
            </span>
            {scheme.is_sample_record && (
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900">
                Sample Dev Record
              </span>
            )}
          </div>

          {onToggleSave && (
            <button
              type="button"
              onClick={() => onToggleSave(scheme.id)}
              aria-label={isSaved ? "Remove bookmark" : "Bookmark scheme"}
              className={`rounded-lg border p-1.5 transition ${
                isSaved
                  ? "border-[#0F2942] bg-[#0F2942] text-white"
                  : "border-slate-200 text-slate-600 hover:bg-slate-50"
              }`}
            >
              {isSaved ? (
                <BookmarkCheck className="h-4 w-4" />
              ) : (
                <Bookmark className="h-4 w-4" />
              )}
            </button>
          )}
        </div>

        <Link
          to={`/schemes/${scheme.slug}`}
          className="mt-3 block text-lg font-bold text-[#0F2942] hover:underline"
        >
          {title}
        </Link>
        <p className="mt-1 text-xs font-medium text-slate-500">{dept}</p>
        <p className="mt-2.5 line-clamp-3 text-sm leading-relaxed text-slate-600">
          {summary}
        </p>

        {scheme.crop_categories.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {scheme.crop_categories.slice(0, 4).map((crop) => (
              <span
                key={crop}
                className="rounded-md bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-800"
              >
                {crop}
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3.5 text-xs">
        <span className="inline-flex items-center gap-1 text-slate-500">
          <Calendar className="h-3.5 w-3.5" />
          {scheme.is_rolling_deadline
            ? "Rolling"
            : scheme.deadline
              ? `Deadline: ${new Date(scheme.deadline).toLocaleDateString()}`
              : "Check portal"}
        </span>

        <div className="flex items-center gap-3">
          <a
            href={scheme.official_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 font-medium text-slate-600 hover:text-[#0F2942]"
          >
            Portal
            <ExternalLink className="h-3 w-3" />
          </a>
          <Link
            to={`/schemes/${scheme.slug}`}
            className="font-semibold text-[#0F2942] hover:underline"
          >
            Details →
          </Link>
        </div>
      </div>
    </article>
  );
}
