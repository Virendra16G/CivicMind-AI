import React, { useState } from "react";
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
import { mobileResendVerification, mobileVerifyEmail } from "../services/authApi";

type Props = NativeStackScreenProps<RootStackParamList, "VerifyEmail">;

export function VerifyEmailScreen({ route, navigation }: Props) {
  const [email, setEmail] = useState(route.params?.email || "");
  const [token, setToken] = useState(route.params?.token || "");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [verified, setVerified] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleVerify = async () => {
    if (!token.trim()) {
      setError("Please enter your verification token.");
      return;
    }
    setError(null);
    setMessage(null);
    setLoading(true);
    try {
      const res = await mobileVerifyEmail(token.trim());
      setMessage(res.message);
      setVerified(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Email verification failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    if (!email.trim()) {
      setError("Enter your registered email address to resend verification.");
      return;
    }
    setError(null);
    setMessage(null);
    setLoading(true);
    try {
      const res = await mobileResendVerification(email.trim());
      setMessage(res.message);
      if (res.dev_token) {
        setToken(res.dev_token);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resend verification.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Verify Your Email</Text>
        <Text style={styles.subtitle}>
          Email verification is required before signing in to CivicMind AI.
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

        <Text style={styles.label}>Verification Token</Text>
        <TextInput
          style={styles.input}
          autoCapitalize="none"
          value={token}
          onChangeText={setToken}
          placeholder="Paste verification token"
        />

        <Pressable
          style={styles.primaryBtn}
          onPress={() => void handleVerify()}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.primaryBtnText}>Verify Email Address</Text>
          )}
        </Pressable>

        {verified && (
          <Pressable
            style={styles.signInBtn}
            onPress={() => navigation.replace("Login")}
          >
            <Text style={styles.signInBtnText}>Continue to Sign In →</Text>
          </Pressable>
        )}

        <View style={styles.divider} />

        <Text style={styles.sectionTitle}>Need a new verification link?</Text>
        <Text style={styles.label}>Registered Email Address</Text>
        <TextInput
          style={styles.input}
          autoCapitalize="none"
          keyboardType="email-address"
          value={email}
          onChangeText={setEmail}
          placeholder="you@example.com"
        />

        <Pressable
          style={styles.secondaryBtn}
          onPress={() => void handleResend()}
          disabled={loading}
        >
          <Text style={styles.secondaryBtnText}>Resend Verification Link</Text>
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F8FAFC" },
  container: { padding: 20 },
  title: { fontSize: 22, fontWeight: "800", color: "#0F2942" },
  subtitle: { fontSize: 13, color: "#475569", marginTop: 4, marginBottom: 16 },
  sectionTitle: { fontSize: 15, fontWeight: "700", color: "#0F2942", marginBottom: 4 },
  label: { fontSize: 13, fontWeight: "600", color: "#334155", marginTop: 10 },
  input: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#CBD5E1",
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    marginTop: 6,
    fontSize: 14,
  },
  primaryBtn: {
    backgroundColor: "#0F2942",
    borderRadius: 12,
    paddingVertical: 13,
    alignItems: "center",
    marginTop: 16,
  },
  primaryBtnText: { color: "#FFFFFF", fontWeight: "700", fontSize: 14 },
  signInBtn: {
    backgroundColor: "#047857",
    borderRadius: 12,
    paddingVertical: 13,
    alignItems: "center",
    marginTop: 12,
  },
  signInBtnText: { color: "#FFFFFF", fontWeight: "700", fontSize: 14 },
  secondaryBtn: {
    borderColor: "#0F2942",
    borderWidth: 1,
    borderRadius: 12,
    paddingVertical: 12,
    alignItems: "center",
    marginTop: 14,
  },
  secondaryBtnText: { color: "#0F2942", fontWeight: "700", fontSize: 14 },
  divider: { height: 1, backgroundColor: "#E2E8F0", marginVertical: 22 },
  errorBox: {
    backgroundColor: "#FEF2F2",
    borderColor: "#FECACA",
    borderWidth: 1,
    borderRadius: 10,
    padding: 12,
    marginBottom: 10,
  },
  errorText: { color: "#B91C1C", fontSize: 13 },
  successBox: {
    backgroundColor: "#ECFDF5",
    borderColor: "#A7F3D0",
    borderWidth: 1,
    borderRadius: 10,
    padding: 12,
    marginBottom: 10,
  },
  successText: { color: "#065F46", fontSize: 13 },
});
