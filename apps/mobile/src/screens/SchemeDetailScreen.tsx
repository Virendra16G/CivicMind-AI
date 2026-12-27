import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Linking,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import { useAuth } from "../context/AuthContext";
import type { RootStackParamList } from "../navigation/types";
import {
  mobileCheckEligibility,
  mobileFetchSchemeDetail,
  mobileSaveScheme,
  mobileTrackView,
  type EligibilityCheckResponse,
  type SchemeItem,
} from "../services/schemesApi";

type Props = NativeStackScreenProps<RootStackParamList, "SchemeDetail">;

export function SchemeDetailScreen({ route }: Props) {
  const { slugOrId } = route.params;
  const { accessToken } = useAuth();
  const [scheme, setScheme] = useState<SchemeItem | null>(null);
  const [elig, setElig] = useState<EligibilityCheckResponse | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    mobileFetchSchemeDetail(slugOrId)
      .then((data) => {
        setScheme(data);
        if (accessToken) void mobileTrackView(accessToken, data.id);
      })
      .finally(() => setLoading(false));
  }, [slugOrId, accessToken]);

  const handleCheck = async () => {
    if (!scheme) return;
    const res = await mobileCheckEligibility(scheme.id, accessToken);
    setElig(res);
  };

  const handleBookmark = async () => {
    if (!scheme || !accessToken) return;
    await mobileSaveScheme(accessToken, scheme.id);
    setSavedMsg("Bookmarked to Saved Schemes.");
  };

  if (loading) {
    return (
      <SafeAreaView style={styles.safeArea}>
        <ActivityIndicator style={{ marginTop: 32 }} color="#0F2942" />
      </SafeAreaView>
    );
  }

  if (!scheme) {
    return (
      <SafeAreaView style={styles.safeArea}>
        <Text style={{ padding: 20 }}>Scheme not found.</Text>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        {scheme.is_sample_record && (
          <View style={styles.sampleBanner}>
            <Text style={styles.sampleText}>
              Sample Development Record — verify all details on the official portal.
            </Text>
          </View>
        )}

        <Text style={styles.title}>{scheme.title.en}</Text>
        <Text style={styles.dept}>{scheme.department.en}</Text>
        <Text style={styles.body}>{scheme.summary.en}</Text>

        <View style={styles.actionRow}>
          <Pressable
            style={styles.primaryBtn}
            onPress={() => void Linking.openURL(scheme.official_url)}
          >
            <Text style={styles.primaryBtnText}>Official Portal</Text>
          </Pressable>
          {accessToken && (
            <Pressable style={styles.secondaryBtn} onPress={() => void handleBookmark()}>
              <Text style={styles.secondaryBtnText}>Bookmark</Text>
            </Pressable>
          )}
        </View>
        {savedMsg && <Text style={styles.savedMsg}>{savedMsg}</Text>}

        <View style={styles.eligCard}>
          <Text style={styles.sectionTitle}>Preliminary Eligibility Check</Text>
          <Pressable style={styles.primaryBtn} onPress={() => void handleCheck()}>
            <Text style={styles.primaryBtnText}>Run Deterministic Rule Check</Text>
          </Pressable>
          {elig && (
            <View style={{ marginTop: 10 }}>
              <Text style={styles.eligVerdict}>
                Match Score: {elig.match_score}% (
                {elig.preliminary_eligible ? "Preliminary rules matched" : "Review items"})
              </Text>
              {elig.checks.map((c) => (
                <Text key={c.rule} style={styles.bullet}>
                  • {c.message}
                </Text>
              ))}
              <Text style={styles.disclaimer}>{elig.disclaimer}</Text>
            </View>
          )}
        </View>

        <Text style={styles.sectionTitle}>Required Documents</Text>
        {scheme.required_documents.map((doc) => (
          <Text key={doc.name.en} style={styles.bullet}>
            • {doc.name.en}
          </Text>
        ))}

        <Text style={styles.sectionTitle}>Application Procedure</Text>
        {scheme.application_process.en.map((step, idx) => (
          <Text key={step} style={styles.bullet}>
            {idx + 1}. {step}
          </Text>
        ))}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F8FAFC" },
  container: { padding: 18, paddingBottom: 36 },
  sampleBanner: {
    backgroundColor: "#FEF3C7",
    borderRadius: 10,
    padding: 10,
    marginBottom: 12,
  },
  sampleText: { color: "#92400E", fontSize: 12, fontWeight: "600" },
  title: { fontSize: 20, fontWeight: "800", color: "#0F2942" },
  dept: { fontSize: 12, color: "#64748B", marginTop: 4 },
  body: { fontSize: 14, color: "#334155", lineHeight: 21, marginTop: 10 },
  actionRow: { flexDirection: "row", gap: 10, marginTop: 16 },
  primaryBtn: {
    flex: 1,
    backgroundColor: "#0F2942",
    borderRadius: 10,
    paddingVertical: 11,
    alignItems: "center",
  },
  primaryBtnText: { color: "#FFFFFF", fontWeight: "700", fontSize: 13 },
  secondaryBtn: {
    borderColor: "#0F2942",
    borderWidth: 1,
    borderRadius: 10,
    paddingVertical: 11,
    paddingHorizontal: 16,
    alignItems: "center",
  },
  secondaryBtnText: { color: "#0F2942", fontWeight: "700", fontSize: 13 },
  savedMsg: { color: "#047857", fontSize: 12, fontWeight: "600", marginTop: 8 },
  eligCard: {
    backgroundColor: "#EFF6FF",
    borderColor: "#BFDBFE",
    borderWidth: 1,
    borderRadius: 12,
    padding: 14,
    marginTop: 18,
  },
  eligVerdict: { fontSize: 13, fontWeight: "700", color: "#0F2942", marginBottom: 4 },
  disclaimer: { fontSize: 11, color: "#475569", marginTop: 6 },
  sectionTitle: { fontSize: 15, fontWeight: "700", color: "#0F2942", marginTop: 16, marginBottom: 6 },
  bullet: { fontSize: 13, color: "#334155", lineHeight: 20, marginBottom: 3 },
});
