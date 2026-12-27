import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import type { RootStackParamList } from "../navigation/types";
import { mobileFetchSchemes, type SchemeDomain, type SchemeItem } from "../services/schemesApi";

type Props = NativeStackScreenProps<RootStackParamList, "SchemeList">;

const SUB_CATS: Record<SchemeDomain, { id: string; label: string }[]> = {
  scholarship: [
    { id: "", label: "All" },
    { id: "post_matric", label: "Post-Matric" },
    { id: "merit", label: "Merit" },
    { id: "tuition_reimbursement", label: "Tuition" },
  ],
  agriculture: [
    { id: "", label: "All" },
    { id: "income_support", label: "Income" },
    { id: "irrigation_subsidy", label: "Irrigation" },
    { id: "crop_insurance", label: "Crop Insurance" },
  ],
  welfare: [
    { id: "", label: "All" },
    { id: "women_child", label: "Women & Child" },
    { id: "youth", label: "Youth" },
    { id: "housing", label: "Housing" },
    { id: "health", label: "Health" },
    { id: "social_welfare", label: "Social" },
    { id: "citizen_services", label: "Services" },
  ],
};

export function SchemeListScreen({ route, navigation }: Props) {
  const { domain, initialQuery = "" } = route.params;
  const [q, setQ] = useState(initialQuery);
  const [subCategory, setSubCategory] = useState("");
  const [items, setItems] = useState<SchemeItem[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await mobileFetchSchemes({
        domain,
        sub_category: subCategory || undefined,
        q: q.trim() || undefined,
      });
      setItems(res.items);
    } finally {
      setLoading(false);
    }
  }, [domain, subCategory, q]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        <TextInput
          style={styles.search}
          value={q}
          onChangeText={setQ}
          placeholder={`Search ${domain} schemes...`}
        />

        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.chipRow}>
          {SUB_CATS[domain].map((c) => (
            <Pressable
              key={c.id}
              onPress={() => setSubCategory(c.id)}
              style={[styles.chip, subCategory === c.id && styles.chipActive]}
            >
              <Text style={[styles.chipText, subCategory === c.id && styles.chipTextActive]}>
                {c.label}
              </Text>
            </Pressable>
          ))}
        </ScrollView>

        {loading ? (
          <ActivityIndicator style={{ marginTop: 24 }} color="#0F2942" />
        ) : items.length === 0 ? (
          <Text style={styles.empty}>No matching schemes found.</Text>
        ) : (
          items.map((scheme) => (
            <Pressable
              key={scheme.id}
              style={styles.card}
              onPress={() =>
                navigation.navigate("SchemeDetail", {
                  slugOrId: scheme.slug,
                  title: scheme.title.en,
                })
              }
            >
              <Text style={styles.badge}>
                {scheme.state_code} • {scheme.is_sample_record ? "SAMPLE RECORD" : "VERIFIED"}
              </Text>
              <Text style={styles.cardTitle}>{scheme.title.en}</Text>
              <Text style={styles.cardSummary} numberOfLines={3}>
                {scheme.summary.en}
              </Text>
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
  search: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#CBD5E1",
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
  },
  chipRow: { marginVertical: 12 },
  chip: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#CBD5E1",
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 7,
    marginRight: 8,
  },
  chipActive: { backgroundColor: "#0F2942", borderColor: "#0F2942" },
  chipText: { fontSize: 12, fontWeight: "600", color: "#334155" },
  chipTextActive: { color: "#FFFFFF" },
  card: {
    backgroundColor: "#FFFFFF",
    borderColor: "#E2E8F0",
    borderWidth: 1,
    borderRadius: 14,
    padding: 16,
    marginBottom: 10,
  },
  badge: { fontSize: 10, fontWeight: "700", color: "#B45309" },
  cardTitle: { fontSize: 16, fontWeight: "700", color: "#0F2942", marginTop: 4 },
  cardSummary: { fontSize: 13, color: "#475569", marginTop: 6, lineHeight: 19 },
  empty: { textAlign: "center", color: "#64748B", marginTop: 24 },
});
