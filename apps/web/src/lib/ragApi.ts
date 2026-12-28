import { API_BASE_URL } from "./api";

export type SchemeDomain = "scholarship" | "agriculture" | "welfare";

export interface CitationItem {
  index: number;
  document_id: string;
  document_title: string;
  source_url: string;
  source_organization: string;
  page_number: number;
  document_version: string;
  last_verified_at: string | null;
  snippet: string;
  is_verified_source: boolean;
}

export interface ChatResponse {
  session_id: string;
  message_id: string;
  answer: string;
  language: "en" | "mr";
  abstained: boolean;
  guidance_type: "verified_evidence" | "preliminary_eligibility_plus_evidence" | "abstained";
  matched_scheme_title: string | null;
  eligibility_disclaimer: string | null;
  citations: CitationItem[];
  top_vector_score: number;
  latency_ms: number;
}

export interface ChatSessionSummary {
  id: string;
  title: string;
  domain: string | null;
  language: "en" | "mr";
  created_at: string;
  updated_at: string;
}

export interface ChatMessageItem {
  id: string;
  role: "user" | "assistant";
  content: string;
  language: "en" | "mr";
  abstained: boolean;
  guidance_type: string | null;
  citations: CitationItem[];
  feedback: "helpful" | "not_helpful" | null;
  created_at: string;
}

export interface SuggestedQuestion {
  domain: SchemeDomain;
  en: string;
  mr: string;
}

async function parseJson<T>(res: Response): Promise<T> {
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(data?.error?.message || data?.detail || `HTTP ${res.status}`);
  }
  return data as T;
}

export async function fetchSuggestedQuestions(): Promise<SuggestedQuestion[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/ai/suggested-questions`);
  return parseJson<SuggestedQuestion[]>(res);
}

export async function sendRagChat(
  accessToken: string,
  payload: {
    query: string;
    domain?: SchemeDomain | null;
    language?: "en" | "mr";
    session_id?: string | null;
    use_profile_context?: boolean;
  }
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/ai/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });
  return parseJson<ChatResponse>(res);
}

export async function fetchChatSessions(accessToken: string): Promise<ChatSessionSummary[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/ai/sessions`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson<ChatSessionSummary[]>(res);
}

export async function fetchChatSessionDetail(
  accessToken: string,
  sessionId: string
): Promise<{ session: ChatSessionSummary; messages: ChatMessageItem[] }> {
  const res = await fetch(`${API_BASE_URL}/api/v1/ai/sessions/${encodeURIComponent(sessionId)}`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return parseJson(res);
}

export async function submitChatFeedback(
  accessToken: string,
  messageId: string,
  rating: "helpful" | "not_helpful"
): Promise<void> {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/ai/messages/${encodeURIComponent(messageId)}/feedback`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({ rating }),
    }
  );
  await parseJson(res);
}
