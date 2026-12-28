import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Navbar } from "./components/Navbar";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import { AdminUsersPage } from "./pages/AdminUsersPage";
import { AgriculturePage } from "./pages/AgriculturePage";
import { AssistantPage } from "./pages/AssistantPage";
import { CmsStudioPage } from "./pages/CmsStudioPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { MetasearchPage } from "./pages/MetasearchPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RegisterPage } from "./pages/RegisterPage";
import { SavedSchemesPage } from "./pages/SavedSchemesPage";
import { SchemeDetailPage } from "./pages/SchemeDetailPage";
import { ScholarshipsPage } from "./pages/ScholarshipsPage";
import { VerifyEmailPage } from "./pages/VerifyEmailPage";
import { WelfarePage } from "./pages/WelfarePage";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <div id="top" className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
          <Navbar />

          <main className="flex-1">
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/verify-email" element={<VerifyEmailPage />} />
              <Route path="/scholarships" element={<ScholarshipsPage />} />
              <Route path="/agriculture" element={<AgriculturePage />} />
              <Route path="/welfare" element={<WelfarePage />} />
              <Route path="/metasearch" element={<MetasearchPage />} />
              <Route path="/schemes/:slugOrId" element={<SchemeDetailPage />} />
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <DashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/assistant"
                element={
                  <ProtectedRoute>
                    <AssistantPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/saved"
                element={
                  <ProtectedRoute>
                    <SavedSchemesPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <ProfilePage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/cms"
                element={
                  <ProtectedRoute allowedRoles={["content_manager", "admin"]}>
                    <CmsStudioPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/users"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminUsersPage />
                  </ProtectedRoute>
                }
              />
            </Routes>
          </main>

          <footer className="border-t border-slate-200 bg-white">
            <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-3 px-4 py-6 text-xs text-slate-500 sm:flex-row sm:px-6">
              <p className="font-medium text-slate-700">
                CivicMind AI — Open Citizen Assistance Platform
              </p>
              <p>Built for Maharashtra, India • Designed for Pan-India Expansion</p>
            </div>
          </footer>
        </div>
      </AuthProvider>
    </BrowserRouter>
  );
}
