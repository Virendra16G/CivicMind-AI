import React from "react";
import { SafeAreaView, StyleSheet, Text, View } from "react-native";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import type { RootStackParamList } from "../navigation/types";

type Props = NativeStackScreenProps<RootStackParamList, "DomainPreview">;

export function DomainPreviewScreen({ route }: Props) {
  const { title, marathiTitle, summary } = route.params;

  return (
    <SafeAreaView style={styles.safeArea}>
      <View style={styles.card}>
        <Text style={styles.marathi}>{marathiTitle}</Text>
        <Text style={styles.title}>{title}</Text>
        <Text style={styles.summary}>{summary}</Text>

        <View style={styles.notice}>
          <Text style={styles.noticeTitle}>Phase 0 Foundation Preview</Text>
          <Text style={styles.noticeBody}>
            Full scheme discovery, deterministic eligibility checks, saved
            schemes, and bilingual RAG Q&A will be enabled in Phases 2–3 using
            the shared FastAPI backend.
          </Text>
        </View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: "#F8FAFC",
    padding: 18,
  },
  card: {
    backgroundColor: "#FFFFFF",
    borderRadius: 16,
    padding: 20,
    borderWidth: 1,
    borderColor: "#E2E8F0",
  },
  marathi: {
    fontSize: 13,
    fontWeight: "600",
    color: "#B45309",
  },
  title: {
    fontSize: 22,
    fontWeight: "800",
    color: "#0F2942",
    marginTop: 6,
  },
  summary: {
    fontSize: 14,
    color: "#475569",
    lineHeight: 22,
    marginTop: 10,
  },
  notice: {
    backgroundColor: "#F1F5F9",
    borderRadius: 12,
    padding: 14,
    marginTop: 18,
  },
  noticeTitle: {
    fontSize: 13,
    fontWeight: "700",
    color: "#0F2942",
  },
  noticeBody: {
    fontSize: 13,
    color: "#475569",
    lineHeight: 19,
    marginTop: 4,
  },
});
