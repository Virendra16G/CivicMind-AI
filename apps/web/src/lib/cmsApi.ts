import type {
  AdminOverviewStats,
  AllowlistEntry,
  DocumentRecord,
  SourceRecord,
  SourceVerificationStatus,
} from "../../../../shared/api-contracts/cms";
import type { SchemeItem, SchemeListResponse } from "../../../../shared/api-contracts/schemes";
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

export async function fetchAdminOverview(accessToken: string): Promise<AdminOverviewStats> {
  const res = await fetch(`${API_BASE_URL}/api/v1/admin/overview`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<AdminOverviewStats>(res);
}

export async function fetchCmsSchemes(
  accessToken: string,
  status?: string
): Promise<SchemeListResponse> {
  const qs = status ? `?status=${encodeURIComponent(status)}&page_size=50` : "?page_size=50";
  const res = await fetch(`${API_BASE_URL}/api/v1/cms/schemes${qs}`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<SchemeListResponse>(res);
}

export async function createCmsScheme(
  accessToken: string,
  payload: Record<string, unknown>
): Promise<SchemeItem> {
  const res = await fetch(`${API_BASE_URL}/api/v1/schemes`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });
  return parseJson<SchemeItem>(res);
}

export async function runSchemeWorkflowAction(
  accessToken: string,
  schemeId: string,
  action: "submit-review" | "verify" | "publish" | "reject" | "archive",
  reason: string
): Promise<SchemeItem> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/schemes/${encodeURIComponent(schemeId)}/${action}`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({ reason }),
    }
  );
  return parseJson<SchemeItem>(res);
}

export async function markSchemeLifecycle(
  accessToken: string,
  schemeId: string,
  status: "expired" | "withdrawn" | "needs_reverification" | "archived",
  reason: string
): Promise<SchemeItem> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/schemes/${encodeURIComponent(schemeId)}/mark-status`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({ status, reason }),
    }
  );
  return parseJson<SchemeItem>(res);
}

export async function fetchAllowlist(accessToken: string): Promise<AllowlistEntry[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/cms/allowlist`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<AllowlistEntry[]>(res);
}

export async function addAllowlistDomain(
  accessToken: string,
  payload: {
    hostname: string;
    organization_name: string;
    jurisdiction: string;
    notes: string;
  }
): Promise<AllowlistEntry> {
  const res = await fetch(`${API_BASE_URL}/api/v1/admin/allowlist`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });
  return parseJson<AllowlistEntry>(res);
}

export async function fetchSources(accessToken: string): Promise<{ items: SourceRecord[] }> {
  const res = await fetch(`${API_BASE_URL}/api/v1/cms/sources?page_size=50`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<{ items: SourceRecord[] }>(res);
}

export async function createSource(
  accessToken: string,
  payload: Record<string, unknown>
): Promise<SourceRecord> {
  const res = await fetch(`${API_BASE_URL}/api/v1/cms/sources`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });
  return parseJson<SourceRecord>(res);
}

export async function verifySource(
  accessToken: string,
  sourceId: string,
  verification_status: SourceVerificationStatus,
  reason: string
): Promise<SourceRecord> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/cms/sources/${encodeURIComponent(sourceId)}/verify`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({ verification_status, reason }),
    }
  );
  return parseJson<SourceRecord>(res);
}

export async function fetchDocuments(accessToken: string): Promise<{ items: DocumentRecord[] }> {
  const res = await fetch(`${API_BASE_URL}/api/v1/cms/documents?page_size=50`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<{ items: DocumentRecord[] }>(res);
}

export async function uploadPdfDocument(
  accessToken: string,
  formData: FormData
): Promise<DocumentRecord> {
  const res = await fetch(`${API_BASE_URL}/api/v1/cms/documents/upload`, {
    method: "POST",
    headers: { Authorization: `Bearer ${accessToken}` },
    body: formData,
  });
  return parseJson<DocumentRecord>(res);
}

export async function verifyDocument(
  accessToken: string,
  docId: string,
  verification_status: SourceVerificationStatus,
  reason: string
): Promise<DocumentRecord> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/cms/documents/${encodeURIComponent(docId)}/verify`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({ verification_status, reason }),
    }
  );
  return parseJson<DocumentRecord>(res);
}
