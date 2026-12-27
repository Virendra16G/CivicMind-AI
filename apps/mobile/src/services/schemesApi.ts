import { API_BASE_URL } from "./api";

export type SchemeDomain = "scholarship" | "agriculture" | "welfare";
export type SavedStatus = "saved" | "in_progress" | "applied";

export interface SchemeItem {
  id: string;
  slug: string;
  domain: SchemeDomain;
  sub_category: string;
  level: "state" | "central";
  state_code: string;
  is_sample_record: boolean;
  department: { en: string; mr: string };
  title: { en: string; mr: string };
  summary: { en: string; mr: string };
  benefits: { en: string[]; mr: string[] };
  eligibility_rules: {
    state_codes: string[];
    max_annual_income: number | null;
    categories: string[];
    education_levels: string[];
    custom_conditions: { en: string[]; mr: string[] };
  };
  required_documents: { name: { en: string; mr: string }; mandatory: boolean }[];
  application_process: { en: string[]; mr: string[] };
  important_dates: { en: string; mr: string } | null;
  official_url: string;
  deadline: string | null;
  is_rolling_deadline: boolean;
  crop_categories: string[];
}

export interface SchemeListResponse {
  items: SchemeItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface EligibilityCheckResponse {
  scheme_id: string;
  preliminary_eligible: boolean;
  match_score: number;
  checks: { rule: string; passed: boolean | null; message: string }[];
  disclaimer: string;
}

export interface SavedSchemeItem {
  id: string;
  scheme_id: string;
  status: SavedStatus;
  scheme: SchemeItem;
}

async function parseJson<T>(res: Response): Promise<T> {
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(data?.error?.message || data?.detail || `HTTP ${res.status}`);
  }
  return data as T;
}

export async function mobileFetchSchemes(params: {
  domain?: SchemeDomain;
  sub_category?: string;
  q?: string;
  page?: number;
}): Promise<SchemeListResponse> {
  const qs = new URLSearchParams();
  if (params.domain) qs.set("domain", params.domain);
  if (params.sub_category) qs.set("sub_category", params.sub_category);
  if (params.q) qs.set("q", params.q);
  if (params.page) qs.set("page", String(params.page));
  const res = await fetch(`${API_BASE_URL}/api/v1/schemes?${qs.toString()}`);
  return parseJson<SchemeListResponse>(res);
}

export async function mobileFetchSchemeDetail(slugOrId: string): Promise<SchemeItem> {
  const res = await fetch(`${API_BASE_URL}/api/v1/schemes/${encodeURIComponent(slugOrId)}`);
  return parseJson<SchemeItem>(res);
}

export async function mobileCheckEligibility(
  schemeId: string,
  accessToken: string | null
): Promise<EligibilityCheckResponse> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  const res = await fetch(
    `${API_BASE_URL}/api/v1/schemes/${encodeURIComponent(schemeId)}/check-eligibility`,
    { method: "POST", headers }
  );
  return parseJson<EligibilityCheckResponse>(res);
}

export async function mobileFetchRecommendations(accessToken: string) {
  const res = await fetch(`${API_BASE_URL}/api/v1/schemes/recommendations?limit=4`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<{
    items: { scheme: SchemeItem; match_score: number; match_reasons: string[] }[];
    disclaimer: string;
  }>(res);
}

export async function mobileFetchSaved(accessToken: string) {
  const res = await fetch(`${API_BASE_URL}/api/v1/saved-schemes`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<{ items: SavedSchemeItem[]; total: number }>(res);
}

export async function mobileSaveScheme(accessToken: string, schemeId: string) {
  const res = await fetch(`${API_BASE_URL}/api/v1/saved-schemes`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ scheme_id: schemeId, status: "saved" }),
  });
  return parseJson<SavedSchemeItem>(res);
}

export async function mobileRemoveSaved(accessToken: string, schemeId: string) {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/saved-schemes/${encodeURIComponent(schemeId)}`,
    { method: "DELETE", headers: { Authorization: `Bearer ${accessToken}` } }
  );
  await parseJson(res);
}

export async function mobileFetchRecentlyViewed(accessToken: string) {
  const res = await fetch(`${API_BASE_URL}/api/v1/recently-viewed?limit=4`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<{ items: { viewed_at: string; scheme: SchemeItem }[] }>(res);
}

export async function mobileTrackView(accessToken: string, schemeId: string) {
  await fetch(`${API_BASE_URL}/api/v1/recently-viewed/${encodeURIComponent(schemeId)}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${accessToken}` },
  }).catch(() => {});
}
