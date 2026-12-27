import { Link } from "react-router-dom";
import {
  ArrowRight,
  GraduationCap,
  HeartHandshake,
  Lock,
  Scale,
  ShieldCheck,
  Sprout,
} from "lucide-react";
import { ApiConnectivityPanel } from "../components/ApiConnectivityPanel";
import { useAuth } from "../context/AuthContext";

const DOMAINS = [
  {
    id: "scholarships",
    title: "Scholarship Intelligence",
    marathi: "शिष्यवृत्ती मार्गदर्शन",
    icon: GraduationCap,
    accent: "bg-blue-50 text-blue-700 border-blue-200",
    description:
      "Discover MahaDBT, National Scholarship Portal, and verified private scholarships filtered by education, category, income, and district.",
    highlights: [
      "Deterministic eligibility checklists",
      "Required document & deadline tracking",
      "Verified official portal links",
    ],
  },
  {
    id: "agriculture",
    title: "Agriculture Intelligence",
    marathi: "कृषी व शेतकरी योजना",
    icon: Sprout,
    accent: "bg-emerald-50 text-emerald-700 border-emerald-200",
    description:
      "Access Maharashtra Krishi Vibhag subsidies, PM-KISAN, Namo Shetkari Mahasanman Nidhi, and crop assistance in Marathi and English.",
    highlights: [
      "Landholding & farmer eligibility checks",
      "Subsidy & crop support guidance",
      "Bilingual Marathi & English support",
    ],
  },
  {
    id: "welfare",
    title: "Citizen Welfare Intelligence",
    marathi: "नागरिक कल्याण योजना",
    icon: HeartHandshake,
    accent: "bg-amber-50 text-amber-800 border-amber-200",
    description:
      "Explore Maharashtra state and Central government welfare schemes covering women & child welfare, healthcare, housing, and social security.",
    highlights: [
      "Personalized family scheme discovery",
      "Plain-language application steps",
      "Curator-verified government sources",
    ],
  },
];

export function LandingPage() {
  const { user } = useAuth();

  return (
    <>
      <section className="relative overflow-hidden border-b border-slate-200 bg-gradient-to-b from-[#0F2942] via-[#133454] to-[#173f66] text-white">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3.5 py-1 text-xs font-semibold tracking-wide text-amber-200">
              <ShieldCheck className="h-4 w-4" />
              Maharashtra First • All-India Ready
            </div>

            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-white sm:text-5xl">
              Clear, Verified Access to Government Schemes for Every Citizen.
            </h1>

            <p className="mt-5 text-base leading-relaxed text-slate-200 sm:text-lg">
              CivicMind AI helps Indian citizens discover scholarships, agricultural
              subsidies, and public welfare programs with deterministic eligibility
              checks, transparent document checklists, and bilingual Marathi & English
              guidance.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              {user ? (
                <Link
                  to="/dashboard"
                  className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-5 py-3 text-sm font-semibold text-slate-950 shadow-sm transition hover:bg-amber-400"
                >
                  Open Citizen Dashboard
                  <ArrowRight className="h-4 w-4" />
                </Link>
              ) : (
                <>
                  <Link
                    to="/register"
                    className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-5 py-3 text-sm font-semibold text-slate-950 shadow-sm transition hover:bg-amber-400"
                  >
                    Create Citizen Account
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                  <Link
                    to="/login"
                    className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-5 py-3 text-sm font-semibold text-white transition hover:bg-white/20"
                  >
                    Sign In
                  </Link>
                </>
              )}
              <a
                href="#connectivity"
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 px-4 py-3 text-sm font-medium text-slate-200 transition hover:bg-white/10"
              >
                System Status
              </a>
            </div>
          </div>
        </div>
      </section>

      <section
        id="domains"
        className="mx-auto max-w-6xl px-4 py-16 sm:px-6"
        aria-labelledby="domains-heading"
      >
        <div className="max-w-2xl">
          <p className="text-xs font-bold uppercase tracking-wider text-amber-700">
            Integrated Citizen Services
          </p>
          <h2
            id="domains-heading"
            className="mt-2 text-3xl font-bold tracking-tight text-[#0F2942]"
          >
            Three Intelligence Domains, One Unified Platform
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-slate-600 sm:text-base">
            Starting with Maharashtra state and Central government programs, built on a
            shared FastAPI and MongoDB architecture for Web and Android.
          </p>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {DOMAINS.map((domain) => {
            const Icon = domain.icon;
            return (
              <article
                key={domain.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span
                      className={`inline-flex h-12 w-12 items-center justify-center rounded-xl border ${domain.accent}`}
                    >
                      <Icon className="h-6 w-6" aria-hidden="true" />
                    </span>
                    <span className="text-xs font-semibold text-slate-500">
                      {domain.marathi}
                    </span>
                  </div>

                  <h3 className="mt-5 text-xl font-bold text-[#0F2942]">
                    {domain.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {domain.description}
                  </p>

                  <ul className="mt-5 space-y-2 border-t border-slate-100 pt-4 text-xs font-medium text-slate-700">
                    {domain.highlights.map((item) => (
                      <li key={item} className="flex items-center gap-2">
                        <span className="h-1.5 w-1.5 rounded-full bg-[#0F2942]" />
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-6 pt-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                    Scheme Catalog & Eligibility launching in Phase 2
                  </span>
                </div>
              </article>
            );
          })}
        </div>
      </section>

      <section
        id="principles"
        className="border-y border-slate-200 bg-white"
        aria-label="Platform Trust Principles"
      >
        <div className="mx-auto grid max-w-6xl gap-6 px-4 py-12 sm:px-6 md:grid-cols-3">
          <div className="flex gap-3.5">
            <Scale className="mt-0.5 h-5 w-5 shrink-0 text-[#0F2942]" />
            <div>
              <h3 className="text-sm font-bold text-[#0F2942]">
                Deterministic Eligibility
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Income, age, category, and landholding checks run on structured rules—never
                guessed by an AI model.
              </p>
            </div>
          </div>

          <div className="flex gap-3.5">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-emerald-700" />
            <div>
              <h3 className="text-sm font-bold text-[#0F2942]">
                Curator-Verified Sources
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Official domain allowlists, redirect checks, and human verification dates
                keep guidance trustworthy.
              </p>
            </div>
          </div>

          <div className="flex gap-3.5">
            <Lock className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
            <div>
              <h3 className="text-sm font-bold text-[#0F2942]">
                Privacy & Consent First
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                Minimal eligibility attributes only—never Aadhaar or PAN—with explicit
                consent and account deletion rights.
              </p>
            </div>
          </div>
        </div>
      </section>

      <ApiConnectivityPanel />
    </>
  );
}
