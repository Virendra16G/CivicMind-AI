import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { CheckCircle2, MailCheck, XCircle } from "lucide-react";
import { resendVerification, verifyEmail } from "../lib/authApi";

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const initialToken = searchParams.get("token") || "";

  const [token, setToken] = useState(initialToken);
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState<"idle" | "verifying" | "success" | "error">(
    initialToken ? "verifying" : "idle"
  );
  const [message, setMessage] = useState<string>("");
  const [resendMsg, setResendMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!initialToken) return;
    let active = true;
    verifyEmail(initialToken)
      .then((res) => {
        if (active) {
          setStatus("success");
          setMessage(res.message);
        }
      })
      .catch((err) => {
        if (active) {
          setStatus("error");
          setMessage(err instanceof Error ? err.message : "Verification failed.");
        }
      });
    return () => {
      active = false;
    };
  }, [initialToken]);

  const handleManualVerify = async (e: FormEvent) => {
    e.preventDefault();
    if (!token.trim()) return;
    setStatus("verifying");
    try {
      const res = await verifyEmail(token.trim());
      setStatus("success");
      setMessage(res.message);
    } catch (err) {
      setStatus("error");
      setMessage(err instanceof Error ? err.message : "Verification failed.");
    }
  };

  const handleResend = async (e: FormEvent) => {
    e.preventDefault();
    setResendMsg(null);
    try {
      const res = await resendVerification(email.trim());
      setResendMsg(res.message);
      if (res.dev_token) setToken(res.dev_token);
    } catch (err) {
      setResendMsg(err instanceof Error ? err.message : "Could not resend verification.");
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-14 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="text-center">
          <MailCheck className="mx-auto h-10 w-10 text-[#0F2942]" />
          <h1 className="mt-3 text-2xl font-bold text-[#0F2942]">Email Verification</h1>
        </div>

        {status === "verifying" && (
          <p className="mt-4 text-center text-sm text-slate-600">
            Verifying your email token...
          </p>
        )}
        {status === "success" && (
          <div className="mt-4 flex flex-col items-center gap-2 text-emerald-800">
            <CheckCircle2 className="h-6 w-6" />
            <p className="text-center text-sm font-medium">{message}</p>
            <Link
              to="/login"
              className="mt-3 inline-block rounded-xl bg-[#0F2942] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#173b5e]"
            >
              Go to Sign In
            </Link>
          </div>
        )}
        {status === "error" && (
          <div className="mt-4 flex flex-col items-center gap-2 text-red-700">
            <XCircle className="h-6 w-6" />
            <p className="text-center text-sm font-medium">{message}</p>
          </div>
        )}

        {status !== "success" && (
          <>
            <form onSubmit={(e) => void handleManualVerify(e)} className="mt-6 space-y-3">
              <label className="block text-xs font-semibold text-slate-700">
                Verification Token
              </label>
              <input
                type="text"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="Paste verification token"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs"
              />
              <button
                type="submit"
                className="w-full rounded-xl bg-[#0F2942] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#173b5e]"
              >
                Verify Email
              </button>
            </form>

            <form
              onSubmit={(e) => void handleResend(e)}
              className="mt-6 space-y-3 border-t border-slate-200 pt-5"
            >
              <p className="text-xs font-semibold text-slate-700">
                Need a fresh verification link?
              </p>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Enter your registered email"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-xl border border-[#0F2942] px-4 py-2 text-xs font-semibold text-[#0F2942] hover:bg-slate-50"
              >
                Resend Verification Link
              </button>
              {resendMsg && <p className="text-xs text-emerald-800">{resendMsg}</p>}
            </form>
          </>
        )}
      </div>
    </div>
  );
}
