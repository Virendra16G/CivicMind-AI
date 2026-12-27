import { useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Download, ShieldCheck, Trash2 } from "lucide-react";
import type { ProfileResponse, SupportedLanguage } from "../../../../shared/api-contracts/auth";
import { useAuth } from "../context/AuthContext";
import { deleteMyAccount, exportMyData, getProfile, updateProfile } from "../lib/authApi";

export function ProfilePage() {
  const { accessToken, user, setUser, clearSession } = useAuth();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [fullName, setFullName] = useState("");
  const [mobileNumber, setMobileNumber] = useState("");
  const [stateCode, setStateCode] = useState("MH");
  const [district, setDistrict] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState<SupportedLanguage>("en");
  const [age, setAge] = useState("");
  const [educationLevel, setEducationLevel] = useState("");
  const [isFarmer, setIsFarmer] = useState(false);

  // Sensitive fields + explicit consent
  const [storageConsent, setStorageConsent] = useState(false);
  const [aiConsent, setAiConsent] = useState(false);
  const [category, setCategory] = useState("");
  const [annualIncome, setAnnualIncome] = useState("");
  const [hasDisability, setHasDisability] = useState(false);
  const [isBpl, setIsBpl] = useState(false);

  const [deletePassword, setDeletePassword] = useState("");

  useEffect(() => {
    if (!accessToken) return;
    let active = true;
    getProfile(accessToken)
      .then((p: ProfileResponse) => {
        if (!active) return;
        setFullName(p.full_name);
        setMobileNumber(p.mobile_number || "");
        setStateCode(p.state_code || "MH");
        setDistrict(p.district || "");
        setPreferredLanguage(p.preferred_language);
        setAge(p.age !== null ? String(p.age) : "");
        setEducationLevel(p.education_level || "");
        setIsFarmer(Boolean(p.is_farmer));
        setStorageConsent(p.consent.profile_storage_consent);
        setAiConsent(p.consent.ai_context_consent);
        setCategory(p.category || "");
        setAnnualIncome(
          p.annual_family_income !== null ? String(p.annual_family_income) : ""
        );
        setHasDisability(Boolean(p.has_disability));
        setIsBpl(Boolean(p.is_bpl));
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load profile.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [accessToken]);

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    if (!accessToken) return;
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        full_name: fullName.trim(),
        mobile_number: mobileNumber.trim() || null,
        state_code: stateCode.trim() || "MH",
        district: district.trim() || null,
        preferred_language: preferredLanguage,
        age: age ? Number(age) : null,
        education_level: educationLevel || null,
        is_farmer: isFarmer,
        profile_storage_consent: storageConsent,
        ai_context_consent: aiConsent,
      };
      if (storageConsent) {
        payload.category = category || null;
        payload.annual_family_income = annualIncome ? Number(annualIncome) : null;
        payload.has_disability = hasDisability;
        payload.is_bpl = isBpl;
      }
      const updated = await updateProfile(accessToken, payload);
      if (user) {
        setUser({
          ...user,
          full_name: updated.full_name,
          preferred_language: updated.preferred_language,
        });
      }
      setMessage("Profile and privacy preferences saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleExport = async () => {
    if (!accessToken) return;
    try {
      const data = await exportMyData(accessToken);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "civicmind-my-data.json";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed.");
    }
  };

  const handleDelete = async (e: FormEvent) => {
    e.preventDefault();
    if (!accessToken || !deletePassword) return;
    setError(null);
    try {
      await deleteMyAccount(accessToken, deletePassword);
      clearSession();
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Account deletion failed.");
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-sm text-slate-600">
        Loading your profile...
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-bold text-[#0F2942]">Citizen Profile & Privacy</h1>
      <p className="mt-1 text-sm text-slate-600">
        CivicMind AI never asks for Aadhaar, PAN, or bank details. Optional eligibility
        fields are only saved with your explicit consent.
      </p>

      {error && (
        <div
          role="alert"
          className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          {error}
        </div>
      )}
      {message && (
        <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          {message}
        </div>
      )}

      <form
        onSubmit={(e) => void handleSave(e)}
        className="mt-6 space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-slate-700">Full Name</label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">
              Mobile Number (Optional)
            </label>
            <input
              type="tel"
              value={mobileNumber}
              onChange={(e) => setMobileNumber(e.target.value)}
              placeholder="10-digit Indian mobile"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">State</label>
            <select
              value={stateCode}
              onChange={(e) => setStateCode(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="MH">Maharashtra (MH)</option>
              <option value="KA">Karnataka (KA)</option>
              <option value="GJ">Gujarat (GJ)</option>
              <option value="DL">Delhi (DL)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">District</label>
            <input
              type="text"
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              placeholder="e.g., Pune, Nagpur, Nashik"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">
              Preferred Language
            </label>
            <select
              value={preferredLanguage}
              onChange={(e) => setPreferredLanguage(e.target.value as SupportedLanguage)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="en">English</option>
              <option value="mr">मराठी (Marathi)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">Age (Optional)</label>
            <input
              type="number"
              min={1}
              max={120}
              value={age}
              onChange={(e) => setAge(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">
              Education Level (Optional)
            </label>
            <select
              value={educationLevel}
              onChange={(e) => setEducationLevel(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">Prefer not to specify</option>
              <option value="secondary">Secondary (10th)</option>
              <option value="higher_secondary">Higher Secondary (12th)</option>
              <option value="diploma">Diploma</option>
              <option value="undergraduate">Undergraduate</option>
              <option value="postgraduate">Postgraduate</option>
              <option value="doctorate">Doctorate</option>
            </select>
          </div>
          <label className="mt-6 flex items-center gap-2 text-sm font-medium text-slate-700">
            <input
              type="checkbox"
              checked={isFarmer}
              onChange={(e) => setIsFarmer(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300"
            />
            I am a farmer / agricultural household
          </label>
        </div>

        {/* Explicit DPDP-Aligned Consent Box */}
        <div className="rounded-xl border border-blue-200 bg-blue-50/70 p-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#0F2942]">
            <ShieldCheck className="h-4 w-4 text-blue-700" />
            Consent for Optional Eligibility Information
          </div>
          <p className="mt-1 text-xs leading-relaxed text-slate-700">
            Many Maharashtra scholarships and welfare schemes depend on social category,
            annual family income, disability, or BPL status. Sharing these fields is{" "}
            <strong>100% optional</strong>. If you withdraw consent later, these fields are
            immediately erased.
          </p>

          <label className="mt-3 flex items-start gap-2.5 text-xs font-semibold text-slate-800">
            <input
              type="checkbox"
              checked={storageConsent}
              onChange={(e) => setStorageConsent(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-slate-300"
            />
            I consent to CivicMind AI storing my optional socio-economic eligibility
            attributes for deterministic scheme eligibility checks.
          </label>

          <label className="mt-2 flex items-start gap-2.5 text-xs text-slate-700">
            <input
              type="checkbox"
              checked={aiConsent}
              onChange={(e) => setAiConsent(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-slate-300"
            />
            (Optional) Allow future AI Assistant sessions to use non-identifying eligibility
            attributes for tailored explanations.
          </label>
        </div>

        {storageConsent && (
          <div className="grid gap-4 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-slate-700">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">Not specified</option>
                {["General", "OBC", "SC", "ST", "VJNT", "SBC", "EWS", "SEBC"].map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Annual Family Income (INR)
              </label>
              <input
                type="number"
                min={0}
                value={annualIncome}
                onChange={(e) => setAnnualIncome(e.target.value)}
                placeholder="e.g., 250000"
                className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={hasDisability}
                onChange={(e) => setHasDisability(e.target.checked)}
              />
              Person with Disability (PwD)
            </label>
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={isBpl}
                onChange={(e) => setIsBpl(e.target.checked)}
              />
              Below Poverty Line (BPL)
            </label>
          </div>
        )}

        <button
          type="submit"
          disabled={saving}
          className="rounded-xl bg-[#0F2942] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#173b5e] disabled:opacity-60"
        >
          {saving ? "Saving..." : "Save Profile"}
        </button>
      </form>

      {/* Data Rights: Export & Account Deletion */}
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-bold text-[#0F2942]">Export Personal Data</h2>
          <p className="mt-1 text-xs text-slate-600">
            Download a JSON copy of your account and profile records at any time.
          </p>
          <button
            type="button"
            onClick={() => void handleExport()}
            className="mt-3 inline-flex items-center gap-2 rounded-xl border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" />
            Download My Data (JSON)
          </button>
        </div>

        <form
          onSubmit={(e) => void handleDelete(e)}
          className="rounded-2xl border border-red-200 bg-red-50/40 p-5 shadow-sm"
        >
          <h2 className="text-sm font-bold text-red-900">Delete Account Permanently</h2>
          <p className="mt-1 text-xs text-red-800">
            Removes your account, profile, and active sessions immediately.
          </p>
          <div className="mt-3 flex gap-2">
            <input
              type="password"
              required
              value={deletePassword}
              onChange={(e) => setDeletePassword(e.target.value)}
              placeholder="Confirm password"
              className="w-full rounded-xl border border-red-200 bg-white px-3 py-1.5 text-xs"
            />
            <button
              type="submit"
              className="inline-flex shrink-0 items-center gap-1 rounded-xl bg-red-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-red-800"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Delete
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
