import { API_BASE_URL } from "./api";

export type UserRole = "citizen" | "content_manager" | "admin";
export type SupportedLanguage = "en" | "mr";

export interface UserPublic {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  preferred_language: SupportedLanguage;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  refresh_token: string | null;
  user: UserPublic;
}

export interface RegisterResponse {
  message: string;
  user: UserPublic;
  dev_verification_token: string | null;
}

export interface MessageResponse {
  message: string;
  dev_token: string | null;
}

export interface ProfileResponse {
  user_id: string;
  full_name: string;
  email: string;
  mobile_number: string | null;
  state_code: string;
  district: string | null;
  preferred_language: SupportedLanguage;
  category: string | null;
  annual_family_income: number | null;
  consent: {
    policy_version: string;
    profile_storage_consent: boolean;
    ai_context_consent: boolean;
  };
}

const MOBILE_HEADERS = {
  "Content-Type": "application/json",
  "X-Client-Type": "mobile",
};

async function parseJson<T>(res: Response): Promise<T> {
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(
      data?.error?.message || data?.detail || `Request failed (${res.status})`
    );
  }
  return data as T;
}

export async function mobileRegister(payload: {
  full_name: string;
  email: string;
  password: string;
  preferred_language: SupportedLanguage;
}): Promise<RegisterResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/register`, {
    method: "POST",
    headers: MOBILE_HEADERS,
    body: JSON.stringify(payload),
  });
  return parseJson<RegisterResponse>(res);
}

export async function mobileLogin(payload: {
  email: string;
  password: string;
}): Promise<AuthTokenResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/login`, {
    method: "POST",
    headers: MOBILE_HEADERS,
    body: JSON.stringify(payload),
  });
  return parseJson<AuthTokenResponse>(res);
}

export async function mobileRefresh(
  refreshToken: string
): Promise<AuthTokenResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
    method: "POST",
    headers: MOBILE_HEADERS,
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  return parseJson<AuthTokenResponse>(res);
}

export async function mobileLogout(refreshToken: string | null): Promise<void> {
  await fetch(`${API_BASE_URL}/api/v1/auth/logout`, {
    method: "POST",
    headers: MOBILE_HEADERS,
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
}

export async function mobileVerifyEmail(token: string): Promise<MessageResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/verify-email`, {
    method: "POST",
    headers: MOBILE_HEADERS,
    body: JSON.stringify({ token }),
  });
  return parseJson<MessageResponse>(res);
}

export async function mobileResendVerification(email: string): Promise<MessageResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/resend-verification`, {
    method: "POST",
    headers: MOBILE_HEADERS,
    body: JSON.stringify({ email }),
  });
  return parseJson<MessageResponse>(res);
}

export async function mobileForgotPassword(email: string): Promise<MessageResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/forgot-password`, {
    method: "POST",
    headers: MOBILE_HEADERS,
    body: JSON.stringify({ email }),
  });
  return parseJson<MessageResponse>(res);
}

export async function mobileResetPassword(
  token: string,
  newPassword: string
): Promise<MessageResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/auth/reset-password`, {
    method: "POST",
    headers: MOBILE_HEADERS,
    body: JSON.stringify({ token, new_password: newPassword }),
  });
  return parseJson<MessageResponse>(res);
}

export async function mobileGetProfile(
  accessToken: string
): Promise<ProfileResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/profile`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<ProfileResponse>(res);
}

export async function mobileUpdateProfile(
  accessToken: string,
  payload: Record<string, unknown>
): Promise<ProfileResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/profile`, {
    method: "PUT",
    headers: {
      ...MOBILE_HEADERS,
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });
  return parseJson<ProfileResponse>(res);
}
