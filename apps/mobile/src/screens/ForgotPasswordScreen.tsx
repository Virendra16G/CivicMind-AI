import React, { useState } from "react";
import {
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { mobileForgotPassword, mobileResetPassword } from "../services/authApi";

export function ForgotPasswordScreen() {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleRequest = async () => {
    setError(null);
    setMessage(null);
    try {
      const res = await mobileForgotPassword(email.trim());
      setMessage(res.message);
      if (res.dev_token) setToken(res.dev_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    }
  };

  const handleReset = async () => {
    setError(null);
    setMessage(null);
    try {
      const res = await mobileResetPassword(token.trim(), newPassword);
      setMessage(res.message);
      setNewPassword("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed.");
    }
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Password Recovery</Text>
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

        <Text style={styles.label}>1. Registered Email</Text>
        <TextInput
          style={styles.input}
          autoCapitalize="none"
          keyboardType="email-address"
          value={email}
          onChangeText={setEmail}
          placeholder="you@example.com"
        />
        <Pressable style={styles.btn} onPress={() => void handleRequest()}>
          <Text style={styles.btnText}>Send Reset Token</Text>
        </Pressable>

        <Text style={styles.label}>2. Reset Token</Text>
        <TextInput
          style={styles.input}
          value={token}
          onChangeText={setToken}
          placeholder="Paste reset token"
        />
        <Text style={styles.label}>3. New Password</Text>
        <TextInput
          style={styles.input}
          secureTextEntry
          value={newPassword}
          onChangeText={setNewPassword}
          placeholder="Min 8 chars, upper, lower & digit"
        />
        <Pressable style={styles.btn} onPress={() => void handleReset()}>
          <Text style={styles.btnText}>Reset Password</Text>
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F8FAFC" },
  container: { padding: 20 },
  title: { fontSize: 22, fontWeight: "800", color: "#0F2942", marginBottom: 12 },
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
  btn: {
    backgroundColor: "#0F2942",
    borderRadius: 12,
    paddingVertical: 12,
    alignItems: "center",
    marginTop: 12,
  },
  btnText: { color: "#FFFFFF", fontWeight: "700", fontSize: 14 },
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
