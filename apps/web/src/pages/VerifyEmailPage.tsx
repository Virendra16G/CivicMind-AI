import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { CheckCircle2, MailCheck, XCircle } from "lucide-react";
import { verifyEmail } from "../lib/authApi";

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const [status, setStatus] = useState<"idle" | "verifying" | "success" | "error">(
    token ? "verifying" : "idle"
  );
  const [message, setMessage] = useState<string>("");

  useEffect(() => {
    if (!token) return;
    let active = true;
    verifyEmail(token)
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
  }, [token]);

  return (
    <div className="mx-auto max-w-md px-4 py-14 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm">
        <MailCheck className="mx-auto h-10 w-10 text-[#0F2942]" />
        <h1 className="mt-3 text-2xl font-bold text-[#0F2942]">Email Verification</h1>

        {status === "verifying" && (
          <p className="mt-3 text-sm text-slate-600">Verifying your email token...</p>
        )}
        {status === "success" && (
          <div className="mt-4 flex flex-col items-center gap-2 text-emerald-800">
            <CheckCircle2 className="h-6 w-6" />
            <p className="text-sm font-medium">{message}</p>
          </div>
        )}
        {status === "error" && (
          <div className="mt-4 flex flex-col items-center gap-2 text-red-700">
            <XCircle className="h-6 w-6" />
            <p className="text-sm font-medium">{message}</p>
          </div>
        )}
        {status === "idle" && (
          <p className="mt-3 text-sm text-slate-600">
            Open the verification link sent to your email to confirm your account.
          </p>
        )}

        <Link
          to="/login"
          className="mt-6 inline-block rounded-xl bg-[#0F2942] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#173b5e]"
        >
          Go to Sign In
        </Link>
      </div>
    </div>
  );
}
