import type {
  AdminUserItem,
  AdminUserListResponse,
  AuditLogListResponse,
  AuthTokenResponse,
  MessageResponse,
  ProfileResponse,
  RegisterResponse,
  SupportedLanguage,
  UserRole,
} from "../../../../shared/api-contracts/auth";
import { API_BASE_URL } from "./api";

export function readCsrfCookie(): string | null {
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith("csrf_token="));
  return match ? decodeURIComponent(match.split("=")[1]) : null;
}

async function parseJsonOrThrow<T>(response: Response): Promise<T> {
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const message =
      data?.error?.message ||
      data?.detail ||
      `Request failed with HTTP ${response.status}`;
    throw new Error(message);
  }
  return data as T;
}

export async function registerUser(payload: {
  full_name: string;
  email: string;
  password: string;
  preferred_language: SupportedLanguage;
}): Promise<RegisterResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<RegisterResponse>(res);
}

export async function loginUser(payload: {
  email: string;
  password: string;
}): Promise<AuthTokenResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/login`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<AuthTokenResponse>(res);
}

export async function refreshSession(): Promise<AuthTokenResponse> {
  const csrf = readCsrfCookie();
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (csrf) {
    headers["X-CSRF-Token"] = csrf;
  }
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
    method: "POST",
    credentials: "include",
    headers,
  });
  return parseJsonOrThrow<AuthTokenResponse>(res);
}

export async function logoutUser(): Promise<MessageResponse> {
  const csrf = readCsrfCookie();
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (csrf) {
    headers["X-CSRF-Token"] = csrf;
  }
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/logout`, {
    method: "POST",
    credentials: "include",
    headers,
  });
  return parseJsonOrThrow<MessageResponse>(res);
}

export async function requestPasswordReset(email: string): Promise<MessageResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/forgot-password`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
  return parseJsonOrThrow<MessageResponse>(res);
}

export async function confirmPasswordReset(payload: {
  token: string;
  new_password: string;
}): Promise<MessageResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/reset-password`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<MessageResponse>(res);
}

export async function verifyEmail(token: string): Promise<MessageResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/verify-email`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });
  return parseJsonOrThrow<MessageResponse>(res);
}

export async function resendVerification(email: string): Promise<MessageResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/resend-verification`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
  return parseJsonOrThrow<MessageResponse>(res);
}

export async function getProfile(accessToken: string): Promise<ProfileResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/profile`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJsonOrThrow<ProfileResponse>(res);
}

export async function updateProfile(
  accessToken: string,
  payload: Record<string, unknown>
): Promise<ProfileResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/profile`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<ProfileResponse>(res);
}

export async function exportMyData(accessToken: string): Promise<unknown> {
  const res = await fetch(`${API_BASE_URL}/api/v1/users/me/export`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJsonOrThrow<unknown>(res);
}

export async function deleteMyAccount(
  accessToken: string,
  password: string
): Promise<MessageResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/users/me`, {
    method: "DELETE",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ password }),
  });
  return parseJsonOrThrow<MessageResponse>(res);
}

export async function listAdminUsers(
  accessToken: string
): Promise<AdminUserListResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/admin/users`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJsonOrThrow<AdminUserListResponse>(res);
}

export async function updateAdminUserRole(
  accessToken: string,
  userId: string,
  role: UserRole,
  reason: string
): Promise<AdminUserItem> {
  const res = await fetch(`${API_BASE_URL}/api/v1/admin/users/${userId}/role`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ role, reason }),
  });
  return parseJsonOrThrow<AdminUserItem>(res);
}

export async function listAuditLogs(
  accessToken: string
): Promise<AuditLogListResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/admin/audit-logs`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJsonOrThrow<AuditLogListResponse>(res);
}
