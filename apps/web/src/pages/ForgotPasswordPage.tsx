import { useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { KeyRound } from "lucide-react";
import { confirmPasswordReset, requestPasswordReset } from "../lib/authApi";

export function ForgotPasswordPage() {
  const [searchParams] = useSearchParams();
  const initialToken = searchParams.get("token") || "";

  const [email, setEmail] = useState("");
  const [token, setToken] = useState(initialToken);
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState<"request" | "reset">(initialToken ? "reset" : "request");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleRequest = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setSubmitting(true);
    try {
      const res = await requestPasswordReset(email.trim());
      setMessage(res.message);
      if (res.dev_token) {
        setToken(res.dev_token);
        setStep("reset");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not request password reset.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setSubmitting(true);
    try {
      const res = await confirmPasswordReset({ token: token.trim(), new_password: newPassword });
      setMessage(res.message);
      setNewPassword("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password reset failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-14 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-700">
          <KeyRound className="h-4 w-4" />
          Account Recovery
        </div>
        <h1 className="mt-2 text-2xl font-bold text-[#0F2942]">
          {step === "request" ? "Forgot your password?" : "Set a new password"}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          {step === "request"
            ? "Enter your registered email address and we will issue a one-time reset token."
            : "Enter your reset token and choose a strong new password."}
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

        {step === "request" ? (
          <form onSubmit={(e) => void handleRequest(e)} className="mt-6 space-y-4">
            <div>
              <label htmlFor="fpEmail" className="block text-sm font-medium text-slate-700">
                Email Address
              </label>
              <input
                id="fpEmail"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-[#0F2942] focus:outline-none"
                placeholder="you@example.com"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl bg-[#0F2942] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#173b5e] disabled:opacity-60"
            >
              {submitting ? "Sending..." : "Send Reset Link"}
            </button>

            <button
              type="button"
              onClick={() => setStep("reset")}
              className="w-full text-center text-xs font-semibold text-slate-600 hover:underline"
            >
              Already have a reset token? Enter it here
            </button>
          </form>
        ) : (
          <form onSubmit={(e) => void handleReset(e)} className="mt-6 space-y-4">
            <div>
              <label htmlFor="resetToken" className="block text-sm font-medium text-slate-700">
                Reset Token
              </label>
              <input
                id="resetToken"
                type="text"
                required
                value={token}
                onChange={(e) => setToken(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 font-mono text-xs focus:border-[#0F2942] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="newPass" className="block text-sm font-medium text-slate-700">
                New Password
              </label>
              <input
                id="newPass"
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-[#0F2942] focus:outline-none"
                placeholder="Min 8 chars, upper, lower & number"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl bg-[#0F2942] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#173b5e] disabled:opacity-60"
            >
              {submitting ? "Updating..." : "Reset Password"}
            </button>
          </form>
        )}

        <p className="mt-6 text-center text-sm text-slate-600">
          <Link to="/login" className="font-semibold text-[#0F2942] hover:underline">
            Back to Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}
