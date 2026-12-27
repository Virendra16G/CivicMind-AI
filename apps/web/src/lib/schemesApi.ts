import type {
  EligibilityCheckResponse,
  RecentlyViewedListResponse,
  RecommendationListResponse,
  SavedSchemeItem,
  SavedSchemeListResponse,
  SavedStatus,
  SchemeDomain,
  SchemeItem,
  SchemeListResponse,
} from "../../../../shared/api-contracts/schemes";
import { API_BASE_URL } from "./api";

async function parseJson<T>(res: Response): Promise<T> {
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(
      data?.error?.message || data?.detail || `Request failed with HTTP ${res.status}`
    );
  }
  return data as T;
}

export interface SchemeFilterParams {
  domain?: SchemeDomain;
  sub_category?: string;
  state_code?: string;
  category?: string;
  education_level?: string;
  max_income?: number;
  farmer_only?: boolean;
  q?: string;
  sort_by?: "title" | "deadline" | "updated_at";
  sort_order?: "asc" | "desc";
  page?: number;
  page_size?: number;
}

export async function fetchSchemes(params: SchemeFilterParams = {}): Promise<SchemeListResponse> {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") {
      query.set(k, String(v));
    }
  });
  const qs = query.toString();
  const res = await fetch(`${API_BASE_URL}/api/v1/schemes${qs ? `?${qs}` : ""}`);
  return parseJson<SchemeListResponse>(res);
}

export async function fetchSchemeDetail(slugOrId: string): Promise<SchemeItem> {
  const res = await fetch(`${API_BASE_URL}/api/v1/schemes/${encodeURIComponent(slugOrId)}`);
  return parseJson<SchemeItem>(res);
}

export async function checkSchemeEligibility(
  schemeId: string,
  accessToken: string | null,
  adHoc?: Record<string, unknown>
): Promise<EligibilityCheckResponse> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  const res = await fetch(
    `${API_BASE_URL}/api/v1/schemes/${encodeURIComponent(schemeId)}/check-eligibility`,
    {
      method: "POST",
      headers,
      body: adHoc ? JSON.stringify(adHoc) : undefined,
    }
  );
  return parseJson<EligibilityCheckResponse>(res);
}

export async function fetchRecommendations(
  accessToken: string,
  limit = 6
): Promise<RecommendationListResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/schemes/recommendations?limit=${limit}`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<RecommendationListResponse>(res);
}

export async function fetchSavedSchemes(accessToken: string): Promise<SavedSchemeListResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/saved-schemes`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<SavedSchemeListResponse>(res);
}

export async function saveSchemeBookmark(
  accessToken: string,
  schemeId: string,
  status: SavedStatus = "saved"
): Promise<SavedSchemeItem> {
  const res = await fetch(`${API_BASE_URL}/api/v1/saved-schemes`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ scheme_id: schemeId, status }),
  });
  return parseJson<SavedSchemeItem>(res);
}

export async function updateSavedSchemeStatus(
  accessToken: string,
  schemeId: string,
  status: SavedStatus
): Promise<SavedSchemeItem> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/saved-schemes/${encodeURIComponent(schemeId)}`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({ status }),
    }
  );
  return parseJson<SavedSchemeItem>(res);
}

export async function removeSavedScheme(
  accessToken: string,
  schemeId: string
): Promise<void> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/saved-schemes/${encodeURIComponent(schemeId)}`,
    {
      method: "DELETE",
      headers: { Authorization: `Bearer ${accessToken}` },
    }
  );
  await parseJson(res);
}

export async function fetchRecentlyViewed(
  accessToken: string,
  limit = 6
): Promise<RecentlyViewedListResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/recently-viewed?limit=${limit}`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<RecentlyViewedListResponse>(res);
}

export async function trackSchemeView(accessToken: string, schemeId: string): Promise<void> {
  await fetch(`${API_BASE_URL}/api/v1/recently-viewed/${encodeURIComponent(schemeId)}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${accessToken}` },
  }).catch(() => {});
}
