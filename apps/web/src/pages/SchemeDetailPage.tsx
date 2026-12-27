import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  Bookmark,
  BookmarkCheck,
  Calendar,
  CheckCircle2,
  ExternalLink,
  FileText,
  Scale,
  XCircle,
} from "lucide-react";
import type {
  EligibilityCheckResponse,
  SchemeItem,
} from "../../../../shared/api-contracts/schemes";
import { useAuth } from "../context/AuthContext";
import {
  checkSchemeEligibility,
  fetchSavedSchemes,
  fetchSchemeDetail,
  removeSavedScheme,
  saveSchemeBookmark,
  trackSchemeView,
} from "../lib/schemesApi";

export function SchemeDetailPage() {
  const { slugOrId } = useParams<{ slugOrId: string }>();
  const { accessToken, user } = useAuth();

  const [scheme, setScheme] = useState<SchemeItem | null>(null);
  const [lang, setLang] = useState<"en" | "mr">(
    user?.preferred_language === "mr" ? "mr" : "en"
  );
  const [isSaved, setIsSaved] = useState(false);
  const [eligResult, setEligResult] = useState<EligibilityCheckResponse | null>(null);
  const [checkingElig, setCheckingElig] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!slugOrId) return;
    let active = true;
    fetchSchemeDetail(slugOrId)
      .then((data) => {
        if (!active) return;
        setScheme(data);
        if (accessToken) {
          void trackSchemeView(accessToken, data.id);
          fetchSavedSchemes(accessToken)
            .then((saved) => {
              if (active) setIsSaved(saved.items.some((i) => i.scheme_id === data.id));
            })
            .catch(() => {});
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load scheme.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [slugOrId, accessToken]);

  const handleToggleSave = async () => {
    if (!accessToken || !scheme) return;
    if (isSaved) {
      await removeSavedScheme(accessToken, scheme.id);
      setIsSaved(false);
    } else {
      await saveSchemeBookmark(accessToken, scheme.id);
      setIsSaved(true);
    }
  };

  const handleCheckEligibility = async () => {
    if (!scheme) return;
    setCheckingElig(true);
    try {
      const res = await checkSchemeEligibility(scheme.id, accessToken);
      setEligResult(res);
    } finally {
      setCheckingElig(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-12 text-sm text-slate-600">
        Loading scheme details...
      </div>
    );
  }

  if (error || !scheme) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-12">
        <p className="text-sm text-red-700">{error || "Scheme not found."}</p>
        <Link to="/scholarships" className="mt-3 inline-block text-sm font-semibold text-[#0F2942] underline">
          Back to directory
        </Link>
      </div>
    );
  }

  const title = lang === "mr" ? scheme.title.mr : scheme.title.en;
  const summary = lang === "mr" ? scheme.summary.mr : scheme.summary.en;
  const dept = lang === "mr" ? scheme.department.mr : scheme.department.en;
  const benefits = lang === "mr" ? scheme.benefits.mr : scheme.benefits.en;
  const steps = lang === "mr" ? scheme.application_process.mr : scheme.application_process.en;
  const customConds =
    lang === "mr"
      ? scheme.eligibility_rules.custom_conditions.mr
      : scheme.eligibility_rules.custom_conditions.en;

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
      {scheme.is_sample_record && (
        <div className="mb-5 flex items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <div>
            <strong>Sample Development Record:</strong> This entry is provided for local
            platform testing and is not an official government circular. Always verify live
            eligibility, amounts, and deadlines on the official portal link below.
          </div>
        </div>
      )}

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold uppercase text-[#0F2942]">
              {scheme.domain} • {scheme.state_code} • {scheme.sub_category.replace(/_/g, " ")}
            </span>
            {scheme.is_expired && (
              <span className="rounded-full bg-red-100 px-2.5 py-1 text-xs font-bold text-red-800">
                Expired Deadline
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-lg border border-slate-300 p-0.5 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setLang("en")}
                className={`rounded-md px-2.5 py-1 ${
                  lang === "en" ? "bg-[#0F2942] text-white" : "text-slate-600"
                }`}
              >
                EN
              </button>
              <button
                type="button"
                onClick={() => setLang("mr")}
                className={`rounded-md px-2.5 py-1 ${
                  lang === "mr" ? "bg-[#0F2942] text-white" : "text-slate-600"
                }`}
              >
                मराठी
              </button>
            </div>

            {accessToken && (
              <button
                type="button"
                onClick={() => void handleToggleSave()}
                className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold ${
                  isSaved
                    ? "border-[#0F2942] bg-[#0F2942] text-white"
                    : "border-slate-300 text-slate-700 hover:bg-slate-50"
                }`}
              >
                {isSaved ? <BookmarkCheck className="h-4 w-4" /> : <Bookmark className="h-4 w-4" />}
                {isSaved ? "Saved" : "Bookmark"}
              </button>
            )}
          </div>
        </div>

        <h1 className="mt-4 text-2xl font-extrabold text-[#0F2942] sm:text-3xl">{title}</h1>
        <p className="mt-1 text-xs font-medium text-slate-500">
          {dept} •{" "}
          {scheme.last_verified_at
            ? `Last verified: ${new Date(scheme.last_verified_at).toLocaleDateString()}`
            : lang === "mr"
              ? "अधिकृत पडताळणी: माहिती उपलब्ध नाही (नमुना नोंद)"
              : "Official verification: Information not available (Sample Record)"}
        </p>
        <p className="mt-4 text-sm leading-relaxed text-slate-700">{summary}</p>

        {/* Official Application Link & Dates */}
        <div className="mt-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
          <div className="text-xs text-slate-700">
            <div className="flex items-center gap-1.5 font-semibold text-[#0F2942]">
              <Calendar className="h-4 w-4" />
              Important Dates
            </div>
            <p className="mt-1">
              {scheme.important_dates
                ? lang === "mr"
                  ? scheme.important_dates.mr
                  : scheme.important_dates.en
                : "Check official portal for current schedule."}
            </p>
          </div>

          <a
            href={scheme.official_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 rounded-xl bg-[#0F2942] px-4 py-2.5 text-xs font-semibold text-white hover:bg-[#173b5e]"
          >
            Official Application Portal
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>

        {/* Deterministic Eligibility Checker */}
        <div className="mt-6 rounded-xl border border-blue-200 bg-blue-50/50 p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-[#0F2942]">
                <Scale className="h-4 w-4 text-blue-700" />
                Preliminary Rule-Based Eligibility Check
              </h2>
              <p className="mt-0.5 text-xs text-slate-600">
                Uses deterministic rules against your saved profile (not an official
                government approval).
              </p>
            </div>
            <button
              type="button"
              onClick={() => void handleCheckEligibility()}
              disabled={checkingElig}
              className="rounded-xl bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800 disabled:opacity-60"
            >
              {checkingElig ? "Checking..." : "Check Preliminary Eligibility"}
            </button>
          </div>

          {eligResult && (
            <div className="mt-4 space-y-2 border-t border-blue-200 pt-4">
              <div className="flex items-center gap-2 text-sm font-bold text-[#0F2942]">
                {eligResult.preliminary_eligible ? (
                  <CheckCircle2 className="h-5 w-5 text-emerald-700" />
                ) : (
                  <AlertTriangle className="h-5 w-5 text-amber-700" />
                )}
                {eligResult.preliminary_eligible
                  ? "Preliminary rules matched (verify officially on portal)"
                  : `Rule Match Score: ${eligResult.match_score}% — review items below`}
              </div>

              <ul className="space-y-1.5 text-xs">
                {eligResult.checks.map((c) => (
                  <li key={c.rule} className="flex items-center gap-2 text-slate-700">
                    {c.passed === true ? (
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" />
                    ) : c.passed === false ? (
                      <XCircle className="h-3.5 w-3.5 text-red-600" />
                    ) : (
                      <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                    )}
                    <span>{c.message}</span>
                  </li>
                ))}
              </ul>
              <p className="pt-2 text-[11px] font-medium text-slate-600">
                {eligResult.disclaimer}
              </p>
            </div>
          )}
        </div>

        {/* Details Sections */}
        <div className="mt-8 space-y-6">
          <section>
            <h2 className="text-base font-bold text-[#0F2942]">Benefits & Assistance</h2>
            {benefits.length > 0 ? (
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
                {benefits.map((b) => (
                  <li key={b}>{b}</li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-sm text-slate-500">
                {lang === "mr" ? "माहिती उपलब्ध नाही." : "Information not available."}
              </p>
            )}
          </section>

          {scheme.crop_categories.length > 0 && (
            <section>
              <h2 className="text-base font-bold text-[#0F2942]">Relevant Crops</h2>
              <div className="mt-2 flex flex-wrap gap-2">
                {scheme.crop_categories.map((crop) => (
                  <span
                    key={crop}
                    className="rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-800"
                  >
                    {crop}
                  </span>
                ))}
              </div>
            </section>
          )}

          <section>
            <h2 className="text-base font-bold text-[#0F2942]">Eligibility Requirements</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
              <li>Jurisdiction: {scheme.eligibility_rules.state_codes.join(", ")}</li>
              {scheme.eligibility_rules.max_annual_income !== null && (
                <li>
                  Annual Family Income Limit: Rs.{" "}
                  {scheme.eligibility_rules.max_annual_income.toLocaleString("en-IN")}
                </li>
              )}
              {scheme.eligibility_rules.categories.length > 0 && (
                <li>Categories: {scheme.eligibility_rules.categories.join(", ")}</li>
              )}
              {scheme.eligibility_rules.education_levels.length > 0 && (
                <li>
                  Education Levels: {scheme.eligibility_rules.education_levels.join(", ")}
                </li>
              )}
              {customConds.map((c) => (
                <li key={c}>{c}</li>
              ))}
            </ul>
          </section>

          {scheme.required_documents.length > 0 && (
            <section>
              <h2 className="flex items-center gap-2 text-base font-bold text-[#0F2942]">
                <FileText className="h-4 w-4" />
                Required Documents
              </h2>
              <ul className="mt-2 space-y-1.5 text-sm text-slate-700">
                {scheme.required_documents.map((doc) => (
                  <li key={doc.name.en} className="flex items-center gap-2">
                    <span className="h-1.5 w-1.5 rounded-full bg-[#0F2942]" />
                    {lang === "mr" ? doc.name.mr : doc.name.en}
                    {doc.mandatory && (
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-600">
                        Required
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {steps.length > 0 && (
            <section>
              <h2 className="text-base font-bold text-[#0F2942]">Application Procedure</h2>
              <ol className="mt-2 list-decimal space-y-1.5 pl-5 text-sm text-slate-700">
                {steps.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ol>
            </section>
          )}
        </div>
      </div>
    </div>
  );
}
