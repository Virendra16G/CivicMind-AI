import React, { useEffect, useState } from "react";
import {
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Switch,
  Text,
  TextInput,
  View,
} from "react-native";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import { useAuth } from "../context/AuthContext";
import type { RootStackParamList } from "../navigation/types";
import { mobileGetProfile, mobileUpdateProfile } from "../services/authApi";

type Props = NativeStackScreenProps<RootStackParamList, "Profile">;

export function ProfileScreen({ navigation }: Props) {
  const { user, accessToken, logout } = useAuth();
  const [district, setDistrict] = useState("");
  const [mobileNumber, setMobileNumber] = useState("");
  const [storageConsent, setStorageConsent] = useState(false);
  const [category, setCategory] = useState("");
  const [annualIncome, setAnnualIncome] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    mobileGetProfile(accessToken)
      .then((p) => {
        setDistrict(p.district || "");
        setMobileNumber(p.mobile_number || "");
        setStorageConsent(p.consent.profile_storage_consent);
        setCategory(p.category || "");
        setAnnualIncome(
          p.annual_family_income !== null ? String(p.annual_family_income) : ""
        );
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load profile.")
      );
  }, [accessToken]);

  const handleSave = async () => {
    if (!accessToken) return;
    setError(null);
    setMessage(null);
    try {
      const payload: Record<string, unknown> = {
        state_code: "MH",
        district: district.trim() || null,
        mobile_number: mobileNumber.trim() || null,
        profile_storage_consent: storageConsent,
      };
      if (storageConsent) {
        payload.category = category.trim() || null;
        payload.annual_family_income = annualIncome ? Number(annualIncome) : null;
      }
      await mobileUpdateProfile(accessToken, payload);
      setMessage("Profile saved successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile.");
    }
  };

  const handleLogout = async () => {
    await logout();
    navigation.replace("Welcome");
  };

  if (!user) {
    return (
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.container}>
          <Text style={styles.title}>Sign in required</Text>
          <Pressable style={styles.btn} onPress={() => navigation.replace("Login")}>
            <Text style={styles.btnText}>Go to Sign In</Text>
          </Pressable>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>{user.full_name}</Text>
        <Text style={styles.subtitle}>
          {user.email} • Role: {user.role}
        </Text>

        {error && (
          <View style={styles.errorBox}>
            <Text style={styles.errorText}>{error}</Text>
          </View>
        )}
        {message && (
          <View style={styles.successBox}>
            <Text style={styles.successText}>{message}</Text>
          </View>
        )}

        <Text style={styles.label}>District (Maharashtra)</Text>
        <TextInput
          style={styles.input}
          value={district}
          onChangeText={setDistrict}
          placeholder="e.g., Pune, Nagpur"
        />

        <Text style={styles.label}>Mobile Number (Optional)</Text>
        <TextInput
          style={styles.input}
          keyboardType="phone-pad"
          value={mobileNumber}
          onChangeText={setMobileNumber}
          placeholder="10-digit Indian mobile"
        />

        <View style={styles.consentBox}>
          <Text style={styles.consentTitle}>
            Optional Eligibility Consent (No Aadhaar/PAN)
          </Text>
          <Text style={styles.consentBody}>
            Allow CivicMind AI to store optional category & family income for
            scheme eligibility checks.
          </Text>
          <Switch value={storageConsent} onValueChange={setStorageConsent} />
        </View>

        {storageConsent && (
          <>
            <Text style={styles.label}>Category (General/OBC/SC/ST/EWS)</Text>
            <TextInput
              style={styles.input}
              value={category}
              onChangeText={setCategory}
              placeholder="OBC"
            />
            <Text style={styles.label}>Annual Family Income (INR)</Text>
            <TextInput
              style={styles.input}
              keyboardType="numeric"
              value={annualIncome}
              onChangeText={setAnnualIncome}
              placeholder="250000"
            />
          </>
        )}

        <Pressable style={styles.btn} onPress={() => void handleSave()}>
          <Text style={styles.btnText}>Save Profile</Text>
        </Pressable>

        <Pressable style={styles.logoutBtn} onPress={() => void handleLogout()}>
          <Text style={styles.logoutText}>Sign Out</Text>
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F8FAFC" },
  container: { padding: 20 },
  title: { fontSize: 22, fontWeight: "800", color: "#0F2942" },
  subtitle: { fontSize: 13, color: "#475569", marginTop: 4, marginBottom: 14 },
  label: { fontSize: 13, fontWeight: "600", color: "#334155", marginTop: 12 },
  input: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#CBD5E1",
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    marginTop: 6,
  },
  consentBox: {
    backgroundColor: "#EFF6FF",
    borderColor: "#BFDBFE",
    borderWidth: 1,
    borderRadius: 12,
    padding: 14,
    marginTop: 16,
  },
  consentTitle: { fontSize: 13, fontWeight: "700", color: "#0F2942" },
  consentBody: { fontSize: 12, color: "#334155", marginVertical: 6 },
  btn: {
    backgroundColor: "#0F2942",
    borderRadius: 12,
    paddingVertical: 13,
    alignItems: "center",
    marginTop: 18,
  },
  btnText: { color: "#FFFFFF", fontWeight: "700", fontSize: 14 },
  logoutBtn: {
    borderColor: "#DC2626",
    borderWidth: 1,
    borderRadius: 12,
    paddingVertical: 12,
    alignItems: "center",
    marginTop: 12,
  },
  logoutText: { color: "#DC2626", fontWeight: "700", fontSize: 14 },
  errorBox: {
    backgroundColor: "#FEF2F2",
    borderRadius: 10,
    padding: 12,
    marginBottom: 8,
  },
  errorText: { color: "#B91C1C", fontSize: 13 },
  successBox: {
    backgroundColor: "#ECFDF5",
    borderRadius: 10,
    padding: 12,
    marginBottom: 8,
  },
  successText: { color: "#065F46", fontSize: 13 },
});
