import React, { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, View } from "react-native";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import { useAuth } from "../context/AuthContext";
import type { RootStackParamList } from "../navigation/types";
import {
  mobileFetchSaved,
  mobileRemoveSaved,
  type SavedSchemeItem,
} from "../services/schemesApi";

type Props = NativeStackScreenProps<RootStackParamList, "SavedSchemes">;

export function SavedSchemesScreen({ navigation }: Props) {
  const { accessToken } = useAuth();
  const [items, setItems] = useState<SavedSchemeItem[]>([]);

  const load = useCallback(async () => {
    if (!accessToken) return;
    const res = await mobileFetchSaved(accessToken);
    setItems(res.items);
  }, [accessToken]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRemove = async (schemeId: string) => {
    if (!accessToken) return;
    await mobileRemoveSaved(accessToken, schemeId);
    setItems((prev) => prev.filter((i) => i.scheme_id !== schemeId));
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        {items.length === 0 ? (
          <Text style={styles.empty}>No bookmarked schemes yet.</Text>
        ) : (
          items.map((item) => (
            <View key={item.id} style={styles.card}>
              <Pressable
                onPress={() =>
                  navigation.navigate("SchemeDetail", {
                    slugOrId: item.scheme.slug,
                    title: item.scheme.title.en,
                  })
                }
              >
                <Text style={styles.title}>{item.scheme.title.en}</Text>
                <Text style={styles.meta}>
                  {item.scheme.domain.toUpperCase()} • {item.status}
                </Text>
              </Pressable>
              <Pressable
                style={styles.removeBtn}
                onPress={() => void handleRemove(item.scheme_id)}
              >
                <Text style={styles.removeText}>Remove</Text>
              </Pressable>
            </View>
          ))
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F8FAFC" },
  container: { padding: 16 },
  empty: { textAlign: "center", color: "#64748B", marginTop: 32 },
  card: {
    backgroundColor: "#FFFFFF",
    borderColor: "#E2E8F0",
    borderWidth: 1,
    borderRadius: 12,
    padding: 14,
    marginBottom: 10,
  },
  title: { fontSize: 15, fontWeight: "700", color: "#0F2942" },
  meta: { fontSize: 12, color: "#64748B", marginTop: 4 },
  removeBtn: { marginTop: 8, alignSelf: "flex-start" },
  removeText: { color: "#DC2626", fontWeight: "700", fontSize: 12 },
});
