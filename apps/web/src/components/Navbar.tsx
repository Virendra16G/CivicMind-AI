import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Landmark, LogOut, Menu, Shield, User, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export function Navbar() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    setMobileMenuOpen(false);
    navigate("/login");
  };

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
        <Link to="/" className="flex items-center gap-2.5">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#0F2942] text-white shadow-sm">
            <Landmark className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <span className="block text-lg font-bold tracking-tight text-[#0F2942]">
              CivicMind AI
            </span>
            <span className="block text-[11px] font-medium uppercase tracking-wider text-slate-500">
              Maharashtra • All India
            </span>
          </div>
        </Link>

        <nav className="hidden items-center gap-5 text-sm font-medium text-slate-700 md:flex">
          <Link to="/scholarships" className="transition-colors hover:text-[#0F2942]">
            Scholarships
          </Link>
          <Link to="/agriculture" className="transition-colors hover:text-[#0F2942]">
            Agriculture
          </Link>
          <Link to="/welfare" className="transition-colors hover:text-[#0F2942]">
            Welfare
          </Link>
          <Link to="/metasearch" className="transition-colors hover:text-[#0F2942]">
            Metasearch
          </Link>
          {user ? (
            <>
              <Link to="/dashboard" className="transition-colors hover:text-[#0F2942]">
                Dashboard
              </Link>
              <Link to="/assistant" className="transition-colors hover:text-[#0F2942]">
                AI Assistant
              </Link>
              <Link to="/saved" className="transition-colors hover:text-[#0F2942]">
                Saved
              </Link>
              <Link to="/profile" className="transition-colors hover:text-[#0F2942]">
                Profile
              </Link>
              {(user.role === "content_manager" || user.role === "admin") && (
                <Link to="/cms" className="transition-colors hover:text-[#0F2942]">
                  Content Studio
                </Link>
              )}
              {user.role === "admin" && (
                <Link
                  to="/admin"
                  className="inline-flex items-center gap-1 text-amber-800 hover:text-amber-900"
                >
                  <Shield className="h-3.5 w-3.5" />
                  Admin
                </Link>
              )}
              <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-700">
                <User className="h-3.5 w-3.5 text-[#0F2942]" />
                {user.full_name} ({user.role})
              </span>
              <button
                type="button"
                onClick={() => void handleLogout()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign Out
              </button>
            </>
          ) : (
            <>
              <span className="rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
                मराठी • English
              </span>
              <Link
                to="/login"
                className="rounded-lg border border-slate-200 px-3.5 py-1.5 text-sm font-semibold text-[#0F2942] hover:bg-slate-50"
              >
                Sign In
              </Link>
              <Link
                to="/register"
                className="rounded-lg bg-[#0F2942] px-3.5 py-1.5 text-sm font-semibold text-white hover:bg-[#173b5e]"
              >
                Register
              </Link>
            </>
          )}
        </nav>

        <button
          type="button"
          onClick={() => setMobileMenuOpen((prev) => !prev)}
          className="inline-flex items-center justify-center rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-100 md:hidden"
          aria-label="Toggle navigation menu"
          aria-expanded={mobileMenuOpen}
        >
          {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileMenuOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-4 md:hidden">
          <div className="flex flex-col gap-2.5 text-sm font-medium text-slate-700">
            <Link
              to="/scholarships"
              onClick={() => setMobileMenuOpen(false)}
              className="rounded-lg px-3 py-2 hover:bg-slate-50"
            >
              Scholarships
            </Link>
            <Link
              to="/agriculture"
              onClick={() => setMobileMenuOpen(false)}
              className="rounded-lg px-3 py-2 hover:bg-slate-50"
            >
              Agriculture
            </Link>
            <Link
              to="/welfare"
              onClick={() => setMobileMenuOpen(false)}
              className="rounded-lg px-3 py-2 hover:bg-slate-50"
            >
              Citizen Welfare
            </Link>
            <Link
              to="/metasearch"
              onClick={() => setMobileMenuOpen(false)}
              className="rounded-lg px-3 py-2 hover:bg-slate-50"
            >
              Metasearch
            </Link>
            {user ? (
              <>
                <Link
                  to="/dashboard"
                  onClick={() => setMobileMenuOpen(false)}
                  className="rounded-lg px-3 py-2 hover:bg-slate-50"
                >
                  Dashboard
                </Link>
                <Link
                  to="/assistant"
                  onClick={() => setMobileMenuOpen(false)}
                  className="rounded-lg px-3 py-2 hover:bg-slate-50"
                >
                  AI Assistant
                </Link>
                <Link
                  to="/saved"
                  onClick={() => setMobileMenuOpen(false)}
                  className="rounded-lg px-3 py-2 hover:bg-slate-50"
                >
                  Saved Schemes
                </Link>
                <Link
                  to="/profile"
                  onClick={() => setMobileMenuOpen(false)}
                  className="rounded-lg px-3 py-2 hover:bg-slate-50"
                >
                  Profile & Consent
                </Link>
                {(user.role === "content_manager" || user.role === "admin") && (
                  <Link
                    to="/cms"
                    onClick={() => setMobileMenuOpen(false)}
                    className="rounded-lg px-3 py-2 hover:bg-slate-50"
                  >
                    Content Studio
                  </Link>
                )}
                {user.role === "admin" && (
                  <Link
                    to="/admin"
                    onClick={() => setMobileMenuOpen(false)}
                    className="rounded-lg px-3 py-2 text-amber-800 hover:bg-amber-50"
                  >
                    Admin Panel
                  </Link>
                )}
                <button
                  type="button"
                  onClick={() => void handleLogout()}
                  className="mt-1 rounded-lg border border-slate-200 px-3 py-2 text-left text-red-700 hover:bg-red-50"
                >
                  Sign Out ({user.full_name})
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  onClick={() => setMobileMenuOpen(false)}
                  className="rounded-lg px-3 py-2 hover:bg-slate-50"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  onClick={() => setMobileMenuOpen(false)}
                  className="rounded-lg bg-[#0F2942] px-3 py-2 text-center font-semibold text-white"
                >
                  Create Citizen Account
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
