import { API_BASE_URL } from "./api";

export type SchemeDomain = "scholarship" | "agriculture" | "welfare";
export type TrustTier =
  | "verified_official_source"
  | "recognized_institutional_source"
  | "general_information_source"
  | "unverified_source";

export interface MetasearchResultItem {
  title: string;
  url: string;
  canonical_url: string;
  resolved_url: string | null;
  hostname: string;
  snippet: string;
  published_date: string | null;
  detected_language: string;
  trust_tier: TrustTier;
  trust_label: string;
  last_verified_at: string | null;
  relevance_score: number;
  found_by: string[];
  redirect_warning: string | null;
}

export interface MetasearchQueryResponse {
  query: string;
  classified_domain: SchemeDomain;
  classified_intent: string;
  detected_language: string;
  cached: boolean;
  providers_queried: string[];
  provider_errors: string[];
  official_and_institutional_results: MetasearchResultItem[];
  general_and_unverified_results: MetasearchResultItem[];
  disclaimer: string;
}

export interface ReviewQueueItem {
  id: string;
  title: string;
  url: string;
  canonical_url: string;
  hostname: string;
  snippet: string;
  domain: SchemeDomain;
  state_code: string;
  source_organization: string;
  published_date: string | null;
  trust_tier: TrustTier;
  is_duplicate_in_kb: boolean;
  review_status: "pending_review" | "approved_and_ingested" | "rejected";
  review_reason: string | null;
  ingested_chunk_count: number | null;
  created_at: string;
}

async function parseJson<T>(res: Response): Promise<T> {
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(data?.error?.message || data?.detail || `HTTP ${res.status}`);
  }
  return data as T;
}

export async function runMetasearchQuery(payload: {
  query: string;
  domain?: SchemeDomain | null;
  language?: "en" | "mr";
}): Promise<MetasearchQueryResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/metasearch/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJson<MetasearchQueryResponse>(res);
}

export async function submitToMetasearchQueue(
  accessToken: string,
  payload: {
    title: string;
    url: string;
    snippet: string;
    domain: SchemeDomain;
    published_date?: string | null;
  }
): Promise<ReviewQueueItem> {
  const res = await fetch(`${API_BASE_URL}/api/v1/metasearch/queue`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });
  return parseJson<ReviewQueueItem>(res);
}

export async function fetchMetasearchQueue(accessToken: string): Promise<ReviewQueueItem[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/admin/metasearch/queue`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<ReviewQueueItem[]>(res);
}

export async function approveMetasearchQueueItem(
  accessToken: string,
  itemId: string,
  payload: {
    source_organization: string;
    verified_content: string;
    reason: string;
  }
): Promise<ReviewQueueItem> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/admin/metasearch/queue/${encodeURIComponent(itemId)}/approve`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify(payload),
    }
  );
  return parseJson<ReviewQueueItem>(res);
}

export async function rejectMetasearchQueueItem(
  accessToken: string,
  itemId: string,
  reason: string
): Promise<ReviewQueueItem> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/admin/metasearch/queue/${encodeURIComponent(itemId)}/reject`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({ reason }),
    }
  );
  return parseJson<ReviewQueueItem>(res);
}
