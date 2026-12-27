import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import {
  API_BASE_URL,
  fetchApiHealth,
  fetchDatabaseCheck,
  type DatabaseCheckResponse,
  type HealthResponse,
} from "../services/api";

export function ConnectivityScreen() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [dbCheck, setDbCheck] = useState<DatabaseCheckResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runCheck = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [h, d] = await Promise.all([
        fetchApiHealth(),
        fetchDatabaseCheck(),
      ]);
      setHealth(h);
      setDbCheck(d);
    } catch (err) {
      setHealth(null);
      setDbCheck(null);
      setError(
        err instanceof Error
          ? err.message
          : "Could not reach the FastAPI backend."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void runCheck();
  }, [runCheck]);

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.heading}>Shared Backend Connectivity</Text>
        <Text style={styles.meta}>Target URL: {API_BASE_URL}/api/v1</Text>

        <Pressable
          style={styles.button}
          onPress={() => void runCheck()}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.buttonText}>Re-test FastAPI & MongoDB</Text>
          )}
        </Pressable>

        {error && (
          <View style={styles.errorBox}>
            <Text style={styles.errorTitle}>Connection Error</Text>
            <Text style={styles.errorText}>{error}</Text>
          </View>
        )}

        {health && (
          <View style={styles.card}>
            <Text style={styles.cardTitle}>
              FastAPI Health: {health.status.toUpperCase()}
            </Text>
            <Text style={styles.row}>Service: {health.service}</Text>
            <Text style={styles.row}>Environment: {health.environment}</Text>
            <Text style={styles.row}>API Version: {health.api_version}</Text>
            <Text style={styles.row}>
              DB Ping Latency:{" "}
              {health.database.latency_ms !== null
                ? `${health.database.latency_ms} ms`
                : "N/A"}
            </Text>
          </View>
        )}

        {dbCheck && (
          <View style={styles.card}>
            <Text style={styles.cardTitle}>
              MongoDB Async: {dbCheck.status.toUpperCase()}
            </Text>
            <Text style={styles.row}>Database: {dbCheck.database_name}</Text>
            <Text style={styles.row}>Collection: {dbCheck.collection}</Text>
            <Text style={styles.row}>
              Read/Write Verified: {dbCheck.read_write_verified ? "Yes" : "No"}
            </Text>
            <Text style={styles.row}>
              Latency:{" "}
              {dbCheck.latency_ms !== null ? `${dbCheck.latency_ms} ms` : "N/A"}
            </Text>
          </View>
        )}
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
  },
  heading: {
    fontSize: 21,
    fontWeight: "800",
    color: "#0F2942",
  },
  meta: {
    fontSize: 12,
    color: "#475569",
    marginTop: 4,
  },
  button: {
    backgroundColor: "#0F2942",
    borderRadius: 12,
    paddingVertical: 13,
    alignItems: "center",
    marginTop: 14,
    marginBottom: 16,
  },
  buttonText: {
    color: "#FFFFFF",
    fontWeight: "700",
    fontSize: 14,
  },
  errorBox: {
    backgroundColor: "#FEF2F2",
    borderColor: "#FECACA",
    borderWidth: 1,
    borderRadius: 12,
    padding: 14,
    marginBottom: 14,
  },
  errorTitle: {
    color: "#991B1B",
    fontWeight: "700",
    fontSize: 14,
  },
  errorText: {
    color: "#B91C1C",
    fontSize: 13,
    marginTop: 4,
  },
  card: {
    backgroundColor: "#FFFFFF",
    borderRadius: 14,
    padding: 16,
    borderWidth: 1,
    borderColor: "#E2E8F0",
    marginBottom: 12,
  },
  cardTitle: {
    fontSize: 15,
    fontWeight: "700",
    color: "#0F2942",
    marginBottom: 8,
  },
  row: {
    fontSize: 13,
    color: "#334155",
    marginBottom: 4,
  },
});
