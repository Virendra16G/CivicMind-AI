import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  AlertTriangle,
  Bot,
  ExternalLink,
  MessageSquarePlus,
  Send,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import {
  fetchChatSessionDetail,
  fetchChatSessions,
  fetchSuggestedQuestions,
  sendRagChat,
  submitChatFeedback,
  type ChatMessageItem,
  type ChatSessionSummary,
  type SchemeDomain,
  type SuggestedQuestion,
} from "../lib/ragApi";

export function AssistantPage() {
  const { accessToken, user } = useAuth();
  const [lang, setLang] = useState<"en" | "mr">(
    user?.preferred_language === "mr" ? "mr" : "en"
  );
  const [domain, setDomain] = useState<SchemeDomain | "">("");
  const [sessions, setSessions] = useState<ChatSessionSummary[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [suggestions, setSuggestions] = useState<SuggestedQuestion[]>([]);
  const [query, setQuery] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSessions = useCallback(async () => {
    if (!accessToken) return;
    try {
      const list = await fetchChatSessions(accessToken);
      setSessions(list);
    } catch {
      // ignore transient error
    }
  }, [accessToken]);

  useEffect(() => {
    void fetchSuggestedQuestions().then(setSuggestions).catch(() => {});
    void loadSessions();
  }, [loadSessions]);

  const openSession = async (sessionId: string) => {
    if (!accessToken) return;
    setError(null);
    try {
      const detail = await fetchChatSessionDetail(accessToken, sessionId);
      setActiveSessionId(sessionId);
      setMessages(detail.messages);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load conversation.");
    }
  };

  const handleSend = async (textToSend?: string) => {
    const q = (textToSend ?? query).trim();
    if (!q || !accessToken) return;
    setError(null);
    setSending(true);
    setQuery("");

    try {
      const res = await sendRagChat(accessToken, {
        query: q,
        domain: domain || null,
        language: lang,
        session_id: activeSessionId,
      });
      setActiveSessionId(res.session_id);
      const detail = await fetchChatSessionDetail(accessToken, res.session_id);
      setMessages(detail.messages);
      await loadSessions();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Assistant request failed.");
    } finally {
      setSending(false);
    }
  };

  const handleFeedback = async (messageId: string, rating: "helpful" | "not_helpful") => {
    if (!accessToken) return;
    await submitChatFeedback(accessToken, messageId, rating);
    setMessages((prev) =>
      prev.map((m) => (m.id === messageId ? { ...m, feedback: rating } : m))
    );
  };

  return (
    <div className="mx-auto grid max-w-6xl gap-6 px-4 py-8 sm:px-6 lg:grid-cols-4">
      {/* Sidebar: Conversation History */}
      <aside className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <button
          type="button"
          onClick={() => {
            setActiveSessionId(null);
            setMessages([]);
          }}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#0F2942] px-3 py-2.5 text-xs font-semibold text-white hover:bg-[#173b5e]"
        >
          <MessageSquarePlus className="h-4 w-4" />
          New Conversation
        </button>

        <h2 className="mt-5 text-xs font-bold uppercase tracking-wider text-slate-500">
          Recent Conversations
        </h2>
        <div className="mt-2 space-y-1.5">
          {sessions.length === 0 ? (
            <p className="text-xs text-slate-400">No conversations yet.</p>
          ) : (
            sessions.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => void openSession(s.id)}
                className={`block w-full truncate rounded-lg px-3 py-2 text-left text-xs font-medium ${
                  activeSessionId === s.id
                    ? "bg-slate-100 font-semibold text-[#0F2942]"
                    : "text-slate-600 hover:bg-slate-50"
                }`}
              >
                {s.title}
              </button>
            ))
          )}
        </div>
      </aside>

      {/* Main Chat Column */}
      <section className="flex flex-col rounded-2xl border border-slate-200 bg-white shadow-sm lg:col-span-3">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-4 sm:p-5">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0F2942] text-white">
              <Bot className="h-5 w-5" />
            </span>
            <div>
              <h1 className="text-base font-bold text-[#0F2942]">
                CivicMind AI Grounded Assistant
              </h1>
              <p className="text-xs text-slate-500">
                Answers strictly from verified official documents with source citations.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              value={domain}
              onChange={(e) => setDomain(e.target.value as SchemeDomain | "")}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            >
              <option value="">All Domains</option>
              <option value="scholarship">Scholarships</option>
              <option value="agriculture">Agriculture</option>
              <option value="welfare">Citizen Welfare</option>
            </select>
            <div className="inline-flex rounded-lg border border-slate-300 p-0.5 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setLang("en")}
                className={`rounded-md px-2.5 py-1 ${
                  lang === "en" ? "bg-[#0F2942] text-white" : "text-slate-600"
                }`}
              >
                EN
              </button>
              <button
                type="button"
                onClick={() => setLang("mr")}
                className={`rounded-md px-2.5 py-1 ${
                  lang === "mr" ? "bg-[#0F2942] text-white" : "text-slate-600"
                }`}
              >
                मराठी
              </button>
            </div>
          </div>
        </div>

        {/* Messages Area */}
        <div className="min-h-[360px] flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
          {messages.length === 0 ? (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Suggested Citizen Questions
              </p>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                {suggestions.map((sq, idx) => {
                  const text = lang === "mr" ? sq.mr : sq.en;
                  return (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => void handleSend(text)}
                      className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-left text-xs font-medium text-slate-700 hover:border-[#0F2942] hover:bg-white"
                    >
                      <span className="block text-[10px] font-bold uppercase text-amber-700">
                        {sq.domain}
                      </span>
                      {text}
                    </button>
                  );
                })}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex flex-col ${
                  msg.role === "user" ? "items-end" : "items-start"
                }`}
              >
                <div
                  className={`max-w-2xl rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    msg.role === "user"
                      ? "bg-[#0F2942] text-white"
                      : msg.abstained
                        ? "border border-amber-200 bg-amber-50 text-amber-950"
                        : "border border-slate-200 bg-slate-50 text-slate-900"
                  }`}
                >
                  {msg.role === "assistant" && (
                    <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-bold uppercase">
                      {msg.abstained ? (
                        <>
                          <AlertTriangle className="h-3.5 w-3.5 text-amber-700" />
                          <span className="text-amber-800">
                            Insufficient Verified Evidence (Abstained)
                          </span>
                        </>
                      ) : (
                        <>
                          <ShieldCheck className="h-3.5 w-3.5 text-emerald-700" />
                          <span className="text-emerald-800">Verified Document Evidence</span>
                        </>
                      )}
                    </div>
                  )}

                  <p className="whitespace-pre-line">{msg.content}</p>

                  {msg.citations.length > 0 && (
                    <div className="mt-3 space-y-1.5 border-t border-slate-200 pt-2.5">
                      <p className="text-[11px] font-bold uppercase text-slate-500">
                        Verified Source Citations
                      </p>
                      {msg.citations.map((cit) => (
                        <div
                          key={cit.index}
                          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-semibold text-[#0F2942]">
                              [Source {cit.index}] {cit.document_title} (p. {cit.page_number})
                            </span>
                            {cit.source_url && (
                              <a
                                href={cit.source_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 font-semibold text-blue-700 hover:underline"
                              >
                                Official Link <ExternalLink className="h-3 w-3" />
                              </a>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {msg.role === "assistant" && (
                    <div className="mt-2.5 flex items-center gap-2 text-xs text-slate-500">
                      <span>Helpful?</span>
                      <button
                        type="button"
                        onClick={() => void handleFeedback(msg.id, "helpful")}
                        className={`rounded p-1 ${
                          msg.feedback === "helpful"
                            ? "bg-emerald-100 text-emerald-800"
                            : "hover:bg-slate-200"
                        }`}
                        aria-label="Mark helpful"
                      >
                        <ThumbsUp className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleFeedback(msg.id, "not_helpful")}
                        className={`rounded p-1 ${
                          msg.feedback === "not_helpful"
                            ? "bg-red-100 text-red-800"
                            : "hover:bg-slate-200"
                        }`}
                        aria-label="Mark not helpful"
                      >
                        <ThumbsDown className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
        </div>

        {error && (
          <div className="mx-4 mb-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
            {error}
          </div>
        )}

        <form
          onSubmit={(e: FormEvent) => {
            e.preventDefault();
            void handleSend();
          }}
          className="flex gap-2 border-t border-slate-200 p-4"
        >
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={
              lang === "mr"
                ? "शिष्यवृत्ती, शेती अनुदान किंवा कल्याणकारी योजनांबद्दल विचारा..."
                : "Ask about scholarships, required documents, farmer subsidies, or eligibility..."
            }
            className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-[#0F2942] focus:outline-none"
          />
          <button
            type="submit"
            disabled={sending || !query.trim()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#0F2942] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#173b5e] disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {sending ? "..." : "Ask"}
          </button>
        </form>
      </section>
    </div>
  );
}
