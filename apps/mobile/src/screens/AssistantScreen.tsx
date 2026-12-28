import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Linking,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { useAuth } from "../context/AuthContext";
import {
  mobileFetchSuggestedQuestions,
  mobileSendChat,
  mobileSendFeedback,
  type CitationItem,
  type SuggestedQuestion,
} from "../services/ragApi";

interface LocalMsg {
  id: string;
  role: "user" | "assistant";
  content: string;
  abstained?: boolean;
  citations?: CitationItem[];
  feedback?: "helpful" | "not_helpful";
}

export function AssistantScreen() {
  const { accessToken, user } = useAuth();
  const [lang, setLang] = useState<"en" | "mr">(
    user?.preferred_language === "mr" ? "mr" : "en"
  );
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<LocalMsg[]>([]);
  const [suggestions, setSuggestions] = useState<SuggestedQuestion[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void mobileFetchSuggestedQuestions().then(setSuggestions).catch(() => {});
  }, []);

  const handleAsk = async (preset?: string) => {
    const q = (preset ?? input).trim();
    if (!q || !accessToken) return;
    setError(null);
    setInput("");
    setMessages((prev) => [...prev, { id: `u_${Date.now()}`, role: "user", content: q }]);
    setLoading(true);
    try {
      const res = await mobileSendChat(accessToken, {
        query: q,
        language: lang,
        session_id: sessionId,
      });
      setSessionId(res.session_id);
      setMessages((prev) => [
        ...prev,
        {
          id: res.message_id,
          role: "assistant",
          content: res.answer,
          abstained: res.abstained,
          citations: res.citations,
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Assistant request failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (msgId: string, rating: "helpful" | "not_helpful") => {
    if (!accessToken) return;
    await mobileSendFeedback(accessToken, msgId, rating);
    setMessages((prev) =>
      prev.map((m) => (m.id === msgId ? { ...m, feedback: rating } : m))
    );
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <View style={styles.topBar}>
        <Text style={styles.topTitle}>Grounded Bilingual RAG</Text>
        <View style={styles.langRow}>
          <Pressable
            onPress={() => setLang("en")}
            style={[styles.langBtn, lang === "en" && styles.langBtnActive]}
          >
            <Text style={[styles.langText, lang === "en" && styles.langTextActive]}>EN</Text>
          </Pressable>
          <Pressable
            onPress={() => setLang("mr")}
            style={[styles.langBtn, lang === "mr" && styles.langBtnActive]}
          >
            <Text style={[styles.langText, lang === "mr" && styles.langTextActive]}>मराठी</Text>
          </Pressable>
        </View>
      </View>

      <ScrollView contentContainerStyle={styles.messages}>
        {messages.length === 0 ? (
          <View>
            <Text style={styles.hint}>Tap a suggested question to start:</Text>
            {suggestions.map((s, i) => {
              const text = lang === "mr" ? s.mr : s.en;
              return (
                <Pressable key={i} style={styles.suggCard} onPress={() => void handleAsk(text)}>
                  <Text style={styles.suggText}>{text}</Text>
                </Pressable>
              );
            })}
          </View>
        ) : (
          messages.map((m) => (
            <View
              key={m.id}
              style={[
                styles.bubble,
                m.role === "user"
                  ? styles.userBubble
                  : m.abstained
                    ? styles.abstainBubble
                    : styles.botBubble,
              ]}
            >
              <Text style={m.role === "user" ? styles.userText : styles.botText}>
                {m.content}
              </Text>
              {m.citations && m.citations.length > 0 && (
                <View style={styles.citBox}>
                  {m.citations.map((c) => (
                    <Pressable
                      key={c.index}
                      onPress={() => c.source_url && void Linking.openURL(c.source_url)}
                    >
                      <Text style={styles.citLink}>
                        [Source {c.index}] {c.document_title} (p.{c.page_number}) ↗
                      </Text>
                    </Pressable>
                  ))}
                </View>
              )}
              {m.role === "assistant" && (
                <View style={styles.fbRow}>
                  <Pressable onPress={() => void handleFeedback(m.id, "helpful")}>
                    <Text style={styles.fbBtn}>
                      {m.feedback === "helpful" ? "👍 Helpful" : "👍"}
                    </Text>
                  </Pressable>
                  <Pressable onPress={() => void handleFeedback(m.id, "not_helpful")}>
                    <Text style={styles.fbBtn}>
                      {m.feedback === "not_helpful" ? "👎 Noted" : "👎"}
                    </Text>
                  </Pressable>
                </View>
              )}
            </View>
          ))
        )}
        {loading && <ActivityIndicator style={{ marginTop: 12 }} color="#0F2942" />}
        {error && <Text style={styles.errorText}>{error}</Text>}
      </ScrollView>

      <View style={styles.inputRow}>
        <TextInput
          style={styles.input}
          value={input}
          onChangeText={setInput}
          placeholder="Ask about schemes or documents..."
        />
        <Pressable style={styles.sendBtn} onPress={() => void handleAsk()} disabled={loading}>
          <Text style={styles.sendText}>Ask</Text>
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F8FAFC" },
  topBar: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    padding: 12,
    borderBottomWidth: 1,
    borderColor: "#E2E8F0",
    backgroundColor: "#FFFFFF",
  },
  topTitle: { fontSize: 14, fontWeight: "700", color: "#0F2942" },
  langRow: { flexDirection: "row", gap: 6 },
  langBtn: { borderWidth: 1, borderColor: "#CBD5E1", borderRadius: 8, paddingHorizontal: 10, paddingVertical: 4 },
  langBtnActive: { backgroundColor: "#0F2942", borderColor: "#0F2942" },
  langText: { fontSize: 12, color: "#334155", fontWeight: "600" },
  langTextActive: { color: "#FFFFFF" },
  messages: { padding: 14, paddingBottom: 24 },
  hint: { fontSize: 12, fontWeight: "700", color: "#64748B", marginBottom: 8 },
  suggCard: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#E2E8F0",
    borderRadius: 12,
    padding: 12,
    marginBottom: 8,
  },
  suggText: { fontSize: 13, color: "#0F2942", fontWeight: "600" },
  bubble: { borderRadius: 14, padding: 12, marginBottom: 10, maxWidth: "92%" },
  userBubble: { alignSelf: "flex-end", backgroundColor: "#0F2942" },
  botBubble: { alignSelf: "flex-start", backgroundColor: "#FFFFFF", borderWidth: 1, borderColor: "#E2E8F0" },
  abstainBubble: { alignSelf: "flex-start", backgroundColor: "#FFFBEB", borderWidth: 1, borderColor: "#FDE68A" },
  userText: { color: "#FFFFFF", fontSize: 13 },
  botText: { color: "#0F172A", fontSize: 13, lineHeight: 19 },
  citBox: { marginTop: 8, paddingTop: 6, borderTopWidth: 1, borderColor: "#E2E8F0" },
  citLink: { fontSize: 11, color: "#1D4ED8", fontWeight: "600", marginTop: 3 },
  fbRow: { flexDirection: "row", gap: 14, marginTop: 8 },
  fbBtn: { fontSize: 12, color: "#475569" },
  errorText: { color: "#B91C1C", fontSize: 12, marginTop: 8 },
  inputRow: {
    flexDirection: "row",
    gap: 8,
    padding: 10,
    borderTopWidth: 1,
    borderColor: "#E2E8F0",
    backgroundColor: "#FFFFFF",
  },
  input: {
    flex: 1,
    borderWidth: 1,
    borderColor: "#CBD5E1",
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 14,
  },
  sendBtn: {
    backgroundColor: "#0F2942",
    borderRadius: 10,
    paddingHorizontal: 16,
    justifyContent: "center",
  },
  sendText: { color: "#FFFFFF", fontWeight: "700", fontSize: 13 },
});
