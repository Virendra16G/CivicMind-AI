import React, { useEffect, useState } from "react";
import {
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import { useAuth } from "../context/AuthContext";
import type { RootStackParamList } from "../navigation/types";
import {
  mobileFetchRecentlyViewed,
  mobileFetchRecommendations,
  mobileFetchSaved,
  type SchemeItem,
} from "../services/schemesApi";

type Props = NativeStackScreenProps<RootStackParamList, "Dashboard">;

export function DashboardScreen({ navigation }: Props) {
  const { user, accessToken } = useAuth();
  const [query, setQuery] = useState("");
  const [recommended, setRecommended] = useState<
    { scheme: SchemeItem; match_score: number }[]
  >([]);
  const [recent, setRecent] = useState<SchemeItem[]>([]);
  const [savedCount, setSavedCount] = useState(0);

  useEffect(() => {
    if (!accessToken) return;
    Promise.all([
      mobileFetchRecommendations(accessToken).catch(() => ({ items: [], disclaimer: "" })),
      mobileFetchRecentlyViewed(accessToken).catch(() => ({ items: [] })),
      mobileFetchSaved(accessToken).catch(() => ({ items: [], total: 0 })),
    ]).then(([rec, rv, saved]) => {
      setRecommended(rec.items);
      setRecent(rv.items.map((i) => i.scheme));
      setSavedCount(saved.total);
    });
  }, [accessToken]);

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        <View style={styles.hero}>
          <Text style={styles.eyebrow}>CITIZEN DASHBOARD • {user?.role?.toUpperCase()}</Text>
          <Text style={styles.title}>Welcome, {user?.full_name || "Citizen"}</Text>
          <TextInput
            style={styles.searchInput}
            value={query}
            onChangeText={setQuery}
            placeholder="Search schemes or crops..."
            placeholderTextColor="#64748B"
            onSubmitEditing={() =>
              navigation.navigate("SchemeList", {
                domain: "scholarship",
                title: "Scholarships",
                initialQuery: query.trim(),
              })
            }
          />
          <View style={styles.quickRow}>
            <Pressable
              style={[styles.quickBtn, { backgroundColor: "#F59E0B" }]}
              onPress={() => navigation.navigate("Assistant")}
            >
              <Text style={[styles.quickBtnText, { color: "#0F172A" }]}>Ask AI</Text>
            </Pressable>
            <Pressable
              style={styles.quickBtn}
              onPress={() => navigation.navigate("Metasearch")}
            >
              <Text style={styles.quickBtnText}>Metasearch</Text>
            </Pressable>
            <Pressable
              style={styles.quickBtn}
              onPress={() => navigation.navigate("SavedSchemes")}
            >
              <Text style={styles.quickBtnText}>Saved ({savedCount})</Text>
            </Pressable>
            <Pressable
              style={styles.quickBtn}
              onPress={() => navigation.navigate("Profile")}
            >
              <Text style={styles.quickBtnText}>Profile</Text>
            </Pressable>
          </View>
        </View>

        <Text style={styles.section}>Core Citizen Domains</Text>
        <View style={styles.domainRow}>
          {[
            { domain: "scholarship" as const, title: "Scholarships" },
            { domain: "agriculture" as const, title: "Agriculture" },
            { domain: "welfare" as const, title: "Welfare" },
          ].map((d) => (
            <Pressable
              key={d.domain}
              style={styles.domainChip}
              onPress={() =>
                navigation.navigate("SchemeList", { domain: d.domain, title: d.title })
              }
            >
              <Text style={styles.domainChipText}>{d.title}</Text>
            </Pressable>
          ))}
        </View>

        <Text style={styles.section}>Recommended (Non-AI Rule Filter)</Text>
        {recommended.length === 0 ? (
          <Text style={styles.muted}>Update your profile to see matched schemes.</Text>
        ) : (
          recommended.map((item) => (
            <Pressable
              key={item.scheme.id}
              style={styles.card}
              onPress={() =>
                navigation.navigate("SchemeDetail", {
                  slugOrId: item.scheme.slug,
                  title: item.scheme.title.en,
                })
              }
            >
              <Text style={styles.cardMeta}>
                {item.scheme.domain.toUpperCase()} • Match {item.match_score}%
              </Text>
              <Text style={styles.cardTitle}>{item.scheme.title.en}</Text>
            </Pressable>
          ))
        )}

        <Text style={styles.section}>Recently Viewed</Text>
        {recent.length === 0 ? (
          <Text style={styles.muted}>Schemes you view will appear here.</Text>
        ) : (
          recent.map((s) => (
            <Pressable
              key={s.id}
              style={styles.card}
              onPress={() =>
                navigation.navigate("SchemeDetail", {
                  slugOrId: s.slug,
                  title: s.title.en,
                })
              }
            >
              <Text style={styles.cardTitle}>{s.title.en}</Text>
            </Pressable>
          ))
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F8FAFC" },
  container: { padding: 16, paddingBottom: 32 },
  hero: { backgroundColor: "#0F2942", borderRadius: 16, padding: 18, marginBottom: 16 },
  eyebrow: { color: "#FCD34D", fontSize: 10, fontWeight: "700" },
  title: { color: "#FFFFFF", fontSize: 22, fontWeight: "800", marginTop: 4 },
  searchInput: {
    backgroundColor: "#FFFFFF",
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    marginTop: 12,
    fontSize: 14,
  },
  quickRow: { flexDirection: "row", gap: 10, marginTop: 12 },
  quickBtn: {
    flex: 1,
    backgroundColor: "rgba(255,255,255,0.16)",
    borderRadius: 10,
    paddingVertical: 10,
    alignItems: "center",
  },
  quickBtnText: { color: "#FFFFFF", fontWeight: "700", fontSize: 12 },
  section: { fontSize: 16, fontWeight: "700", color: "#0F2942", marginTop: 14, marginBottom: 8 },
  domainRow: { flexDirection: "row", gap: 8 },
  domainChip: {
    flex: 1,
    backgroundColor: "#FFFFFF",
    borderColor: "#CBD5E1",
    borderWidth: 1,
    borderRadius: 12,
    paddingVertical: 12,
    alignItems: "center",
  },
  domainChipText: { color: "#0F2942", fontWeight: "700", fontSize: 12 },
  card: {
    backgroundColor: "#FFFFFF",
    borderColor: "#E2E8F0",
    borderWidth: 1,
    borderRadius: 12,
    padding: 14,
    marginBottom: 8,
  },
  cardMeta: { fontSize: 11, fontWeight: "700", color: "#047857" },
  cardTitle: { fontSize: 14, fontWeight: "700", color: "#0F2942", marginTop: 4 },
  muted: { fontSize: 13, color: "#64748B", marginBottom: 8 },
});
