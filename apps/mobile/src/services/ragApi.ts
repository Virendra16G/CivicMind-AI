import { API_BASE_URL } from "./api";

export interface CitationItem {
  index: number;
  document_title: string;
  source_url: string;
  page_number: number;
  snippet: string;
}

export interface ChatResponse {
  session_id: string;
  message_id: string;
  answer: string;
  language: "en" | "mr";
  abstained: boolean;
  citations: CitationItem[];
}

export interface SuggestedQuestion {
  domain: string;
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

export async function mobileFetchSuggestedQuestions(): Promise<SuggestedQuestion[]> {
  const res = await fetch(`${API_BASE_URL}/api/v1/ai/suggested-questions`);
  return parseJson<SuggestedQuestion[]>(res);
}

export async function mobileSendChat(
  accessToken: string,
  payload: { query: string; language?: "en" | "mr"; session_id?: string | null }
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

export async function mobileSendFeedback(
  accessToken: string,
  messageId: string,
  rating: "helpful" | "not_helpful"
): Promise<void> {
  await fetch(`${API_BASE_URL}/api/v1/ai/messages/${encodeURIComponent(messageId)}/feedback`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ rating }),
  });
}
