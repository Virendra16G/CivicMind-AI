import { useCallback, useEffect, useState, type FormEvent } from "react";
import { FileUp, Globe, PlusCircle, Send } from "lucide-react";
import type { DocumentRecord, SourceRecord } from "../../../../shared/api-contracts/cms";
import type { SchemeDomain, SchemeItem } from "../../../../shared/api-contracts/schemes";
import { useAuth } from "../context/AuthContext";
import {
  createCmsScheme,
  createSource,
  fetchCmsSchemes,
  fetchDocuments,
  fetchSources,
  runSchemeWorkflowAction,
  uploadPdfDocument,
} from "../lib/cmsApi";

export function CmsStudioPage() {
  const { accessToken, user } = useAuth();
  const [tab, setTab] = useState<"schemes" | "documents" | "sources">("schemes");

  const [schemes, setSchemes] = useState<SchemeItem[]>([]);
  const [docs, setDocs] = useState<DocumentRecord[]>([]);
  const [sources, setSources] = useState<SourceRecord[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // New Draft Scheme Form
  const [slug, setSlug] = useState("");
  const [domain, setDomain] = useState<SchemeDomain>("scholarship");
  const [subCategory, setSubCategory] = useState("post_matric");
  const [titleEn, setTitleEn] = useState("");
  const [titleMr, setTitleMr] = useState("");
  const [summaryEn, setSummaryEn] = useState("");
  const [officialUrl, setOfficialUrl] = useState("https://mahadbt.maharashtra.gov.in/");

  // PDF Upload Form
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [pdfTitle, setPdfTitle] = useState("");
  const [pdfDomain, setPdfDomain] = useState<SchemeDomain>("scholarship");
  const [pdfOrg, setPdfOrg] = useState("");
  const [pdfUrl, setPdfUrl] = useState("");

  // Source Form
  const [srcUrl, setSrcUrl] = useState("");
  const [srcOrg, setSrcOrg] = useState("");
  const [srcDomain, setSrcDomain] = useState<SchemeDomain>("welfare");
  const [srcVersion, setSrcVersion] = useState("1.0");

  const loadAll = useCallback(async () => {
    if (!accessToken) return;
    try {
      const [sc, dc, sr] = await Promise.all([
        fetchCmsSchemes(accessToken),
        fetchDocuments(accessToken),
        fetchSources(accessToken),
      ]);
      setSchemes(sc.items);
      setDocs(dc.items);
      setSources(sr.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load CMS data.");
    }
  }, [accessToken]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleCreateScheme = async (e: FormEvent) => {
    e.preventDefault();
    if (!accessToken) return;
    setError(null);
    setMessage(null);
    try {
      await createCmsScheme(accessToken, {
        slug: slug.trim().toLowerCase(),
        domain,
        sub_category: subCategory.trim(),
        level: "state",
        state_code: "MH",
        is_sample_record: false,
        department: { en: "Government of Maharashtra", mr: "महाराष्ट्र शासन" },
        title: { en: titleEn.trim(), mr: titleMr.trim() || titleEn.trim() },
        summary: { en: summaryEn.trim(), mr: summaryEn.trim() },
        official_url: officialUrl.trim(),
        status: "draft",
      });
      setSlug("");
      setTitleEn("");
      setTitleMr("");
      setSummaryEn("");
      setMessage("Draft scheme created. Submit it for Admin review when ready.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Scheme creation failed.");
    }
  };

  const handleSubmitReview = async (schemeId: string) => {
    if (!accessToken) return;
    setError(null);
    try {
      await runSchemeWorkflowAction(
        accessToken,
        schemeId,
        "submit-review",
        "Submitted by Content Manager for official review"
      );
      setMessage("Scheme submitted for Admin verification.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submission failed.");
    }
  };

  const handlePdfUpload = async (e: FormEvent) => {
    e.preventDefault();
    if (!accessToken || !pdfFile) return;
    setError(null);
    setMessage(null);
    const fd = new FormData();
    fd.append("file", pdfFile);
    fd.append("title", pdfTitle.trim());
    fd.append("domain", pdfDomain);
    fd.append("state_code", "MH");
    fd.append("source_organization", pdfOrg.trim());
    if (pdfUrl.trim()) fd.append("source_url", pdfUrl.trim());
    try {
      const uploaded = await uploadPdfDocument(accessToken, fd);
      setPdfFile(null);
      setPdfTitle("");
      setPdfOrg("");
      setPdfUrl("");
      setMessage(
        `PDF uploaded (${uploaded.page_count} page(s), status: ${uploaded.processing_status}).`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "PDF upload failed.");
    }
  };

  const handleRegisterSource = async (e: FormEvent) => {
    e.preventDefault();
    if (!accessToken) return;
    setError(null);
    setMessage(null);
    try {
      const created = await createSource(accessToken, {
        source_url: srcUrl.trim(),
        source_organization: srcOrg.trim(),
        domain: srcDomain,
        document_version: srcVersion.trim(),
      });
      setSrcUrl("");
      setSrcOrg("");
      setMessage(`Source registered (allowlist status: ${created.official_domain_status}).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Source registration failed.");
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <p className="text-xs font-bold uppercase tracking-wider text-amber-700">
        Content Management Studio • Role: {user?.role}
      </p>
      <h1 className="mt-1 text-2xl font-bold text-[#0F2942] sm:text-3xl">
        Schemes, Private PDF Documents & Official Sources
      </h1>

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

      <div className="mt-6 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: "schemes" as const, label: `Schemes (${schemes.length})` },
          { id: "documents" as const, label: `PDF Documents (${docs.length})` },
          { id: "sources" as const, label: `Official Sources (${sources.length})` },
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

      {tab === "schemes" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-3">
          <form
            onSubmit={(e) => void handleCreateScheme(e)}
            className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-[#0F2942]">
              <PlusCircle className="h-4 w-4" /> Create Draft Scheme
            </h2>
            <input
              type="text"
              required
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="unique-slug-lowercase"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <div className="grid grid-cols-2 gap-2">
              <select
                value={domain}
                onChange={(e) => setDomain(e.target.value as SchemeDomain)}
                className="rounded-xl border border-slate-300 bg-white px-2.5 py-2 text-xs"
              >
                <option value="scholarship">Scholarship</option>
                <option value="agriculture">Agriculture</option>
                <option value="welfare">Citizen Welfare</option>
              </select>
              <input
                type="text"
                required
                value={subCategory}
                onChange={(e) => setSubCategory(e.target.value)}
                placeholder="sub_category"
                className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
              />
            </div>
            <input
              type="text"
              required
              value={titleEn}
              onChange={(e) => setTitleEn(e.target.value)}
              placeholder="Scheme Title (English)"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="text"
              value={titleMr}
              onChange={(e) => setTitleMr(e.target.value)}
              placeholder="योजनेचे नाव (मराठी - पर्यायी)"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <textarea
              required
              rows={3}
              value={summaryEn}
              onChange={(e) => setSummaryEn(e.target.value)}
              placeholder="Verified summary from official GR..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="url"
              required
              value={officialUrl}
              onChange={(e) => setOfficialUrl(e.target.value)}
              placeholder="https://official.gov.in/..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="w-full rounded-xl bg-[#0F2942] px-4 py-2 text-xs font-semibold text-white"
            >
              Save as Draft
            </button>
          </form>

          <div className="space-y-3 lg:col-span-2">
            {schemes.map((s) => (
              <div
                key={s.id}
                className="flex flex-col justify-between gap-2 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center"
              >
                <div>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-[#0F2942]">
                    {s.status.replace(/_/g, " ")} • {s.domain}
                  </span>
                  <p className="mt-1 font-bold text-[#0F2942]">{s.title.en}</p>
                </div>
                {(s.status === "draft" || s.status === "rejected") && (
                  <button
                    type="button"
                    onClick={() => void handleSubmitReview(s.id)}
                    className="inline-flex items-center gap-1 rounded-lg bg-amber-500 px-3 py-1.5 text-xs font-semibold text-slate-950"
                  >
                    <Send className="h-3.5 w-3.5" /> Submit for Review
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "documents" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-3">
          <form
            onSubmit={(e) => void handlePdfUpload(e)}
            className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-[#0F2942]">
              <FileUp className="h-4 w-4" /> Upload Official PDF (Private)
            </h2>
            <p className="text-[11px] text-slate-500">
              Max 10 MB, PDF only. Stored privately and text-extracted for Phase 4 RAG.
            </p>
            <input
              type="file"
              accept="application/pdf,.pdf"
              required
              onChange={(e) => setPdfFile(e.target.files?.[0] || null)}
              className="w-full text-xs"
            />
            <input
              type="text"
              required
              value={pdfTitle}
              onChange={(e) => setPdfTitle(e.target.value)}
              placeholder="Document Title (e.g., GR 2026)"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <select
              value={pdfDomain}
              onChange={(e) => setPdfDomain(e.target.value as SchemeDomain)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
            >
              <option value="scholarship">Scholarship</option>
              <option value="agriculture">Agriculture</option>
              <option value="welfare">Citizen Welfare</option>
            </select>
            <input
              type="text"
              required
              value={pdfOrg}
              onChange={(e) => setPdfOrg(e.target.value)}
              placeholder="Issuing Department / Organization"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="url"
              value={pdfUrl}
              onChange={(e) => setPdfUrl(e.target.value)}
              placeholder="Official Source URL (optional)"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="w-full rounded-xl bg-[#0F2942] px-4 py-2 text-xs font-semibold text-white"
            >
              Upload & Extract Text
            </button>
          </form>

          <div className="space-y-3 lg:col-span-2">
            {docs.length === 0 ? (
              <p className="text-sm text-slate-500">No PDF documents uploaded yet.</p>
            ) : (
              docs.map((d) => (
                <div
                  key={d.id}
                  className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-[#0F2942]">{d.title}</span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-slate-700">
                      {d.processing_status} • {d.verification_status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {d.original_filename} • {d.page_count} page(s) • {d.char_count} chars •{" "}
                    {d.official_domain_status}
                  </p>
                  {d.extracted_text_preview && (
                    <p className="mt-2 line-clamp-2 rounded-lg bg-slate-50 p-2 font-mono text-[11px] text-slate-700">
                      {d.extracted_text_preview}
                    </p>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {tab === "sources" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-3">
          <form
            onSubmit={(e) => void handleRegisterSource(e)}
            className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-[#0F2942]">
              <Globe className="h-4 w-4" /> Register Official Source URL
            </h2>
            <input
              type="url"
              required
              value={srcUrl}
              onChange={(e) => setSrcUrl(e.target.value)}
              placeholder="https://mahadbt.maharashtra.gov.in/..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="text"
              required
              value={srcOrg}
              onChange={(e) => setSrcOrg(e.target.value)}
              placeholder="Source Organization"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <div className="grid grid-cols-2 gap-2">
              <select
                value={srcDomain}
                onChange={(e) => setSrcDomain(e.target.value as SchemeDomain)}
                className="rounded-xl border border-slate-300 bg-white px-2.5 py-2 text-xs"
              >
                <option value="scholarship">Scholarship</option>
                <option value="agriculture">Agriculture</option>
                <option value="welfare">Citizen Welfare</option>
              </select>
              <input
                type="text"
                required
                value={srcVersion}
                onChange={(e) => setSrcVersion(e.target.value)}
                placeholder="Version (e.g., 1.0)"
                className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
              />
            </div>
            <button
              type="submit"
              className="w-full rounded-xl bg-[#0F2942] px-4 py-2 text-xs font-semibold text-white"
            >
              Submit Source for Review
            </button>
          </form>

          <div className="space-y-3 lg:col-span-2">
            {sources.map((src) => (
              <div
                key={src.id}
                className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-[#0F2942]">
                    {src.official_domain_status}
                  </span>
                  <span className="text-[11px] font-semibold uppercase text-slate-600">
                    {src.verification_status}
                  </span>
                </div>
                <p className="mt-1 font-bold text-[#0F2942]">{src.source_organization}</p>
                <p className="text-xs text-slate-600">{src.source_url}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
