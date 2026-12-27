import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, UserPlus } from "lucide-react";
import type { SupportedLanguage } from "../../../../shared/api-contracts/auth";
import { registerUser } from "../lib/authApi";

export function RegisterPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [language, setLanguage] = useState<SupportedLanguage>("en");
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccessMsg(null);
    setDevToken(null);
    setSubmitting(true);
    try {
      const res = await registerUser({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        preferred_language: language,
      });
      setSuccessMsg(res.message);
      setDevToken(res.dev_verification_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-14 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-700">
          <UserPlus className="h-4 w-4" />
          Citizen Registration
        </div>
        <h1 className="mt-2 text-2xl font-bold text-[#0F2942]">Create your account</h1>
        <p className="mt-1 text-sm text-slate-600">
          Free citizen access for Maharashtra & Central government assistance. We never ask
          for Aadhaar or PAN numbers.
        </p>

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
          >
            {error}
          </div>
        )}

        {successMsg && (
          <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
            <div className="flex items-center gap-2 font-semibold">
              <CheckCircle2 className="h-4 w-4 text-emerald-700" />
              {successMsg}
            </div>
            {devToken && (
              <p className="mt-2 text-xs text-emerald-800">
                Dev verification link:{" "}
                <Link
                  to={`/verify-email?token=${encodeURIComponent(devToken)}`}
                  className="font-semibold underline"
                >
                  Verify Email Now
                </Link>
              </p>
            )}
            <p className="mt-2 text-xs">
              <Link to="/login" className="font-semibold text-[#0F2942] underline">
                Proceed to Sign In →
              </Link>
            </p>
          </div>
        )}

        <form onSubmit={(e) => void handleSubmit(e)} className="mt-6 space-y-4">
          <div>
            <label htmlFor="fullName" className="block text-sm font-medium text-slate-700">
              Full Name
            </label>
            <input
              id="fullName"
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-[#0F2942] focus:outline-none"
              placeholder="e.g., Aarav Patil"
            />
          </div>

          <div>
            <label htmlFor="regEmail" className="block text-sm font-medium text-slate-700">
              Email Address
            </label>
            <input
              id="regEmail"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-[#0F2942] focus:outline-none"
              placeholder="you@example.com"
            />
          </div>

          <div>
            <label htmlFor="regPassword" className="block text-sm font-medium text-slate-700">
              Password
            </label>
            <input
              id="regPassword"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-[#0F2942] focus:outline-none"
              placeholder="Min 8 chars, upper, lower & number"
            />
          </div>

          <div>
            <label htmlFor="language" className="block text-sm font-medium text-slate-700">
              Preferred Language
            </label>
            <select
              id="language"
              value={language}
              onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-[#0F2942] focus:outline-none"
            >
              <option value="en">English</option>
              <option value="mr">मराठी (Marathi)</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-[#0F2942] px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#173b5e] disabled:opacity-60"
          >
            {submitting ? "Creating account..." : "Create Citizen Account"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-[#0F2942] hover:underline">
            Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}
