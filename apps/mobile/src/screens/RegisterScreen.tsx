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
import { mobileRegister } from "../services/authApi";

type Props = NativeStackScreenProps<RootStackParamList, "Register">;

export function RegisterScreen({ navigation }: Props) {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleRegister = async () => {
    setError(null);
    setSuccess(null);
    setDevToken(null);
    setLoading(true);
    try {
      const res = await mobileRegister({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        preferred_language: "en",
      });
      setSuccess(res.message);
      setDevToken(res.dev_verification_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Create Citizen Account</Text>
        <Text style={styles.subtitle}>
          We never ask for Aadhaar or PAN numbers.
        </Text>

        {error && (
          <View style={styles.errorBox}>
            <Text style={styles.errorText}>{error}</Text>
          </View>
        )}
        {success && (
          <View style={styles.successBox}>
            <Text style={styles.successText}>{success}</Text>
            <Pressable
              style={{ marginTop: 8 }}
              onPress={() =>
                navigation.navigate("VerifyEmail", {
                  email: email.trim(),
                  token: devToken || undefined,
                })
              }
            >
              <Text style={{ color: "#0F2942", fontWeight: "700", fontSize: 13 }}>
                Verify Email Now →
              </Text>
            </Pressable>
          </View>
        )}

        <Text style={styles.label}>Full Name</Text>
        <TextInput
          style={styles.input}
          value={fullName}
          onChangeText={setFullName}
          placeholder="e.g., Aarav Patil"
        />

        <Text style={styles.label}>Email</Text>
        <TextInput
          style={styles.input}
          autoCapitalize="none"
          keyboardType="email-address"
          value={email}
          onChangeText={setEmail}
          placeholder="you@example.com"
        />

        <Text style={styles.label}>Password</Text>
        <TextInput
          style={styles.input}
          secureTextEntry
          value={password}
          onChangeText={setPassword}
          placeholder="Min 8 chars, upper, lower & digit"
        />

        <Pressable
          style={styles.primaryBtn}
          onPress={() => void handleRegister()}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.primaryBtnText}>Create Account</Text>
          )}
        </Pressable>

        <Pressable
          style={styles.linkBtn}
          onPress={() => navigation.navigate("Login")}
        >
          <Text style={styles.linkText}>Already have an account? Sign In</Text>
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F8FAFC" },
  container: { padding: 20 },
  title: { fontSize: 22, fontWeight: "800", color: "#0F2942" },
  subtitle: { fontSize: 13, color: "#475569", marginTop: 4, marginBottom: 18 },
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
    marginTop: 20,
  },
  primaryBtnText: { color: "#FFFFFF", fontWeight: "700", fontSize: 15 },
  linkBtn: { marginTop: 14, alignItems: "center" },
  linkText: { color: "#0F2942", fontWeight: "600", fontSize: 13 },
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
