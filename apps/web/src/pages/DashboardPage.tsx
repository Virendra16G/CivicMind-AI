import { Link } from "react-router-dom";
import { GraduationCap, HeartHandshake, Shield, Sprout, UserCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export function DashboardPage() {
  const { user } = useAuth();

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-amber-700">
              Citizen Workspace • Role: {user?.role}
            </p>
            <h1 className="mt-1 text-2xl font-bold text-[#0F2942]">
              Welcome, {user?.full_name}
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              {user?.email} • Preferred Language:{" "}
              {user?.preferred_language === "mr" ? "मराठी (Marathi)" : "English"}
            </p>
          </div>

          <div className="flex flex-wrap gap-2.5">
            <Link
              to="/profile"
              className="inline-flex items-center gap-2 rounded-xl bg-[#0F2942] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#173b5e]"
            >
              <UserCheck className="h-4 w-4" />
              Manage Profile & Consent
            </Link>
            {user?.role === "admin" && (
              <Link
                to="/admin/users"
                className="inline-flex items-center gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-sm font-semibold text-amber-900 hover:bg-amber-100"
              >
                <Shield className="h-4 w-4" />
                Admin User Management
              </Link>
            )}
          </div>
        </div>

        {!user?.is_verified && (
          <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
            Your email address is not yet verified. Check the verification link in your
            registration notice or backend dev logs.
          </div>
        )}
      </div>

      <div className="mt-8 grid gap-5 md:grid-cols-3">
        {[
          {
            title: "Scholarships",
            icon: GraduationCap,
            desc: "Scheme discovery & eligibility checks arrive in Phase 2.",
          },
          {
            title: "Agriculture",
            icon: Sprout,
            desc: "Maharashtra farmer subsidies & crop support arrive in Phase 2.",
          },
          {
            title: "Citizen Welfare",
            icon: HeartHandshake,
            desc: "State & Central welfare scheme matching arrives in Phase 2.",
          },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <div
              key={item.title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <Icon className="h-6 w-6 text-[#0F2942]" />
              <h2 className="mt-3 text-lg font-bold text-[#0F2942]">{item.title}</h2>
              <p className="mt-1 text-sm text-slate-600">{item.desc}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
