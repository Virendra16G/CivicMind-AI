import React from "react";
import {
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

type Props = NativeStackScreenProps<RootStackParamList, "Welcome">;

const DOMAINS = [
  {
    id: "scholarships",
    badge: "SCHOLARSHIPS",
    title: "Scholarship Intelligence",
    marathiTitle: "शिष्यवृत्ती मार्गदर्शन",
    summary:
      "MahaDBT, NSP, and verified private scholarships with deterministic eligibility checks and document checklists.",
    accent: "#1D4ED8",
    bg: "#EFF6FF",
  },
  {
    id: "agriculture",
    badge: "AGRICULTURE",
    title: "Agriculture Intelligence",
    marathiTitle: "कृषी व शेतकरी योजना",
    summary:
      "Maharashtra Krishi Vibhag subsidies, PM-KISAN, Namo Shetkari, and crop support in Marathi & English.",
    accent: "#047857",
    bg: "#ECFDF5",
  },
  {
    id: "welfare",
    badge: "CITIZEN WELFARE",
    title: "Citizen Welfare Intelligence",
    marathiTitle: "नागरिक कल्याण योजना",
    summary:
      "Women & child welfare, healthcare, housing, and social security schemes across Maharashtra and Central India.",
    accent: "#B45309",
    bg: "#FFFBEB",
  },
];

export function WelcomeScreen({ navigation }: Props) {
  const { user } = useAuth();

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        {/* Hero Brand Header */}
        <View style={styles.hero}>
          <Text style={styles.eyebrow}>MAHARASHTRA • ALL INDIA</Text>
          <Text style={styles.brandTitle}>CivicMind AI</Text>
          <Text style={styles.heroSubtitle}>
            Verified access to scholarships, agricultural subsidies, and citizen
            welfare schemes in Marathi & English.
          </Text>

          {user ? (
            <Pressable
              style={styles.primaryButton}
              onPress={() => navigation.navigate("Dashboard")}
            >
              <Text style={styles.primaryButtonText}>
                Open Dashboard ({user.full_name})
              </Text>
            </Pressable>
          ) : (
            <View style={{ flexDirection: "row", gap: 10, marginTop: 18 }}>
              <Pressable
                style={[styles.primaryButton, { flex: 1, marginTop: 0 }]}
                onPress={() => navigation.navigate("Login")}
              >
                <Text style={styles.primaryButtonText}>Sign In</Text>
              </Pressable>
              <Pressable
                style={[
                  styles.primaryButton,
                  {
                    flex: 1,
                    marginTop: 0,
                    backgroundColor: "rgba(255,255,255,0.16)",
                  },
                ]}
                onPress={() => navigation.navigate("Register")}
              >
                <Text style={[styles.primaryButtonText, { color: "#FFFFFF" }]}>
                  Register
                </Text>
              </Pressable>
            </View>
          )}

          <Pressable
            style={{ marginTop: 12, alignItems: "center" }}
            onPress={() => navigation.navigate("Connectivity")}
          >
            <Text style={{ color: "#CBD5E1", fontSize: 12, fontWeight: "600" }}>
              Test FastAPI & MongoDB Connection →
            </Text>
          </Pressable>
        </View>

        {/* Three Domain Cards */}
        <Text style={styles.sectionHeading}>Core Citizen Domains</Text>
        <Text style={styles.sectionSubheading}>
          Tap any domain to preview its upcoming Phase 2 capabilities.
        </Text>

        {DOMAINS.map((domain) => (
          <Pressable
            key={domain.id}
            style={styles.card}
            onPress={() =>
              navigation.navigate("SchemeList", {
                domain:
                  domain.id === "scholarships"
                    ? "scholarship"
                    : domain.id === "agriculture"
                      ? "agriculture"
                      : "welfare",
                title: domain.title,
              })
            }
          >
            <View style={styles.cardHeader}>
              <View style={[styles.badge, { backgroundColor: domain.bg }]}>
                <Text style={[styles.badgeText, { color: domain.accent }]}>
                  {domain.badge}
                </Text>
              </View>
              <Text style={styles.marathiLabel}>{domain.marathiTitle}</Text>
            </View>
            <Text style={styles.cardTitle}>{domain.title}</Text>
            <Text style={styles.cardSummary}>{domain.summary}</Text>
          </Pressable>
        ))}

        <Text style={styles.footer}>
          Phase 0 Foundation • Shared FastAPI Backend & MongoDB Async
        </Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: "#F8FAFC",
  },
  container: {
    padding: 18,
    paddingBottom: 32,
  },
  hero: {
    backgroundColor: "#0F2942",
    borderRadius: 18,
    padding: 22,
    marginBottom: 22,
  },
  eyebrow: {
    color: "#FCD34D",
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.1,
  },
  brandTitle: {
    color: "#FFFFFF",
    fontSize: 28,
    fontWeight: "800",
    marginTop: 6,
  },
  heroSubtitle: {
    color: "#E2E8F0",
    fontSize: 14,
    lineHeight: 21,
    marginTop: 8,
  },
  primaryButton: {
    backgroundColor: "#F59E0B",
    borderRadius: 12,
    paddingVertical: 12,
    paddingHorizontal: 16,
    marginTop: 18,
    alignItems: "center",
  },
  primaryButtonText: {
    color: "#0F172A",
    fontSize: 14,
    fontWeight: "700",
  },
  sectionHeading: {
    fontSize: 19,
    fontWeight: "700",
    color: "#0F2942",
  },
  sectionSubheading: {
    fontSize: 13,
    color: "#475569",
    marginTop: 4,
    marginBottom: 14,
  },
  card: {
    backgroundColor: "#FFFFFF",
    borderRadius: 16,
    padding: 18,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: "#E2E8F0",
  },
  cardHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 10,
  },
  badge: {
    borderRadius: 999,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  badgeText: {
    fontSize: 10,
    fontWeight: "700",
    letterSpacing: 0.6,
  },
  marathiLabel: {
    fontSize: 12,
    fontWeight: "600",
    color: "#64748B",
  },
  cardTitle: {
    fontSize: 17,
    fontWeight: "700",
    color: "#0F2942",
  },
  cardSummary: {
    fontSize: 13,
    color: "#475569",
    lineHeight: 20,
    marginTop: 6,
  },
  footer: {
    textAlign: "center",
    fontSize: 12,
    color: "#64748B",
    marginTop: 16,
  },
});
