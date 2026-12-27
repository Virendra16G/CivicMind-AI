import { FileCheck2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export function CmsPlaceholderPage() {
  const { user } = useAuth();
  return (
    <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <FileCheck2 className="h-8 w-8 text-[#0F2942]" />
        <h1 className="mt-3 text-2xl font-bold text-[#0F2942]">
          Content Manager Studio
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          Signed in as <strong>{user?.full_name}</strong> ({user?.role}). Role-based access
          control is active. Scheme curation, document uploads, and source verification
          workflows will be added in Phase 5.
        </p>
      </div>
    </div>
  );
}
