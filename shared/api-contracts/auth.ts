/**
 * Shared Phase 1 TypeScript contracts for Authentication, User Roles, and Citizen Profiles.
 * Synchronized with backend/app/schemas/{auth,profile,admin}.py.
 */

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

export interface ConsentRecord {
  policy_version: string;
  profile_storage_consent: boolean;
  profile_storage_consented_at: string | null;
  ai_context_consent: boolean;
  ai_context_consented_at: string | null;
}

export interface ProfileResponse {
  user_id: string;
  full_name: string;
  email: string;
  mobile_number: string | null;
  state_code: string;
  district: string | null;
  taluka: string | null;
  area_type: "rural" | "urban" | "semi_urban" | null;
  preferred_language: SupportedLanguage;
  age: number | null;
  gender: "male" | "female" | "other" | "prefer_not_to_say" | null;
  education_level:
    | "primary"
    | "secondary"
    | "higher_secondary"
    | "diploma"
    | "undergraduate"
    | "postgraduate"
    | "doctorate"
    | "other"
    | null;
  occupation: string | null;
  is_farmer: boolean | null;
  land_holding_acres: number | null;
  is_domicile_maharashtra: boolean | null;
  category: "General" | "OBC" | "SC" | "ST" | "VJNT" | "SBC" | "EWS" | "SEBC" | null;
  annual_family_income: number | null;
  has_disability: boolean | null;
  is_bpl: boolean | null;
  consent: ConsentRecord;
  updated_at: string | null;
}

export interface AdminUserItem extends UserPublic {
  last_login_at: string | null;
}

export interface AdminUserListResponse {
  items: AdminUserItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface AuditLogItem {
  id: string;
  actor_id: string;
  actor_role: string;
  action: string;
  target_collection: string;
  target_id: string;
  reason: string;
  changes_summary: string;
  created_at: string;
}

export interface AuditLogListResponse {
  items: AuditLogItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}
