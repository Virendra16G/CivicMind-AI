/**
 * Shared Phase 2 TypeScript contracts for Schemes, Eligibility, Bookmarks & Recently Viewed.
 * Synchronized with backend/app/schemas/scheme.py.
 */

export type SchemeDomain = "scholarship" | "agriculture" | "welfare";
export type SavedStatus = "saved" | "in_progress" | "applied";

export interface BilingualText {
  en: string;
  mr: string;
}

export interface BilingualList {
  en: string[];
  mr: string[];
}

export interface RequiredDocumentItem {
  name: BilingualText;
  mandatory: boolean;
}

export interface EligibilityRules {
  state_codes: string[];
  domicile_required: boolean;
  min_age: number | null;
  max_age: number | null;
  genders: string[];
  categories: string[];
  max_annual_income: number | null;
  education_levels: string[];
  farmer_only: boolean;
  max_land_acres: number | null;
  disability_required: boolean;
  bpl_required: boolean;
  custom_conditions: BilingualList;
}

export interface SchemeItem {
  id: string;
  slug: string;
  domain: SchemeDomain;
  sub_category: string;
  level: "state" | "central";
  state_code: string;
  is_sample_record: boolean;
  department: BilingualText;
  title: BilingualText;
  summary: BilingualText;
  benefits: BilingualList;
  eligibility_rules: EligibilityRules;
  required_documents: RequiredDocumentItem[];
  application_process: BilingualList;
  important_dates: BilingualText | null;
  official_url: string;
  deadline: string | null;
  is_rolling_deadline: boolean;
  tags: string[];
  crop_categories: string[];
  status:
    | "draft"
    | "pending_review"
    | "verified"
    | "published"
    | "rejected"
    | "expired"
    | "withdrawn"
    | "needs_reverification"
    | "archived";
  data_origin: "verified_official" | "sample_development";
  is_expired: boolean;
  source_name: string | null;
  source_verification_status: string;
  last_verified_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface SchemeListResponse {
  items: SchemeItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface EligibilityRuleOutcome {
  rule: string;
  passed: boolean | null;
  message: string;
}

export interface EligibilityCheckResponse {
  scheme_id: string;
  evaluated_by: string;
  preliminary_eligible: boolean;
  match_score: number;
  checks: EligibilityRuleOutcome[];
  missing_fields: string[];
  disclaimer: string;
}

export interface RecommendedSchemeItem {
  scheme: SchemeItem;
  match_score: number;
  preliminary_eligible: boolean;
  match_reasons: string[];
}

export interface RecommendationListResponse {
  items: RecommendedSchemeItem[];
  disclaimer: string;
}

export interface SavedSchemeItem {
  id: string;
  scheme_id: string;
  status: SavedStatus;
  notes: string | null;
  created_at: string;
  updated_at: string;
  scheme: SchemeItem;
}

export interface SavedSchemeListResponse {
  items: SavedSchemeItem[];
  total: number;
}

export interface RecentlyViewedItem {
  viewed_at: string;
  scheme: SchemeItem;
}

export interface RecentlyViewedListResponse {
  items: RecentlyViewedItem[];
}
