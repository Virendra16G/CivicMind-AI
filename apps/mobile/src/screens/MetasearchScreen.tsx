import React, { useState } from "react";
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
import { API_BASE_URL } from "../services/api";

interface MetaResult {
  title: string;
  url: string;
  hostname: string;
  snippet: string;
  trust_label: string;
  published_date: string | null;
}

export function MetasearchScreen() {
  const [query, setQuery] = useState("");
  const [official, setOfficial] = useState<MetaResult[]>([]);
  const [general, setGeneral] = useState<MetaResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/metasearch/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: query.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.error?.message || "Metasearch failed.");
      setOfficial(data.official_and_institutional_results || []);
      setGeneral(data.general_and_unverified_results || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Metasearch error.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Government-First Metasearch</Text>
        <TextInput
          style={styles.input}
          value={query}
          onChangeText={setQuery}
          placeholder="Search Maharashtra schemes & notifications..."
        />
        <Pressable style={styles.btn} onPress={() => void handleSearch()} disabled={loading}>
          {loading ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.btnText}>Search</Text>
          )}
        </Pressable>

        {error && <Text style={styles.error}>{error}</Text>}

        <Text style={styles.section}>
          Official & Institutional ({official.length})
        </Text>
        {official.map((item) => (
          <Pressable
            key={item.url}
            style={styles.officialCard}
            onPress={() => void Linking.openURL(item.url)}
          >
            <Text style={styles.badge}>{item.trust_label}</Text>
            <Text style={styles.cardTitle}>{item.title}</Text>
            <Text style={styles.host}>{item.hostname}</Text>
            <Text style={styles.snippet}>{item.snippet}</Text>
          </Pressable>
        ))}

        <Text style={styles.section}>
          General Web — Unverified ({general.length})
        </Text>
        {general.map((item) => (
          <Pressable
            key={item.url}
            style={styles.generalCard}
            onPress={() => void Linking.openURL(item.url)}
          >
            <Text style={styles.cardTitle}>{item.title}</Text>
            <Text style={styles.host}>{item.hostname}</Text>
            <Text style={styles.snippet}>{item.snippet}</Text>
          </Pressable>
        ))}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F8FAFC" },
  container: { padding: 16, paddingBottom: 32 },
  title: { fontSize: 19, fontWeight: "800", color: "#0F2942", marginBottom: 10 },
  input: {
    backgroundColor: "#FFFFFF",
    borderColor: "#CBD5E1",
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
  },
  btn: {
    backgroundColor: "#0F2942",
    borderRadius: 10,
    paddingVertical: 12,
    alignItems: "center",
    marginTop: 10,
  },
  btnText: { color: "#FFFFFF", fontWeight: "700", fontSize: 14 },
  error: { color: "#B91C1C", fontSize: 12, marginTop: 8 },
  section: { fontSize: 15, fontWeight: "700", color: "#0F2942", marginTop: 18, marginBottom: 8 },
  officialCard: {
    backgroundColor: "#FFFFFF",
    borderColor: "#A7F3D0",
    borderWidth: 1,
    borderRadius: 12,
    padding: 14,
    marginBottom: 8,
  },
  generalCard: {
    backgroundColor: "#FFFFFF",
    borderColor: "#E2E8F0",
    borderWidth: 1,
    borderRadius: 12,
    padding: 14,
    marginBottom: 8,
  },
  badge: { fontSize: 10, fontWeight: "700", color: "#047857" },
  cardTitle: { fontSize: 14, fontWeight: "700", color: "#0F2942", marginTop: 4 },
  host: { fontSize: 11, color: "#64748B", marginTop: 2 },
  snippet: { fontSize: 12, color: "#334155", marginTop: 4 },
});
