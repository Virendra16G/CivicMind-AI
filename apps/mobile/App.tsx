import React from "react";
import { NavigationContainer } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { StatusBar } from "expo-status-bar";
import { AuthProvider } from "./src/context/AuthContext";
import type { RootStackParamList } from "./src/navigation/types";
import { AssistantScreen } from "./src/screens/AssistantScreen";
import { ConnectivityScreen } from "./src/screens/ConnectivityScreen";
import { DashboardScreen } from "./src/screens/DashboardScreen";
import { DomainPreviewScreen } from "./src/screens/DomainPreviewScreen";
import { ForgotPasswordScreen } from "./src/screens/ForgotPasswordScreen";
import { LoginScreen } from "./src/screens/LoginScreen";
import { MetasearchScreen } from "./src/screens/MetasearchScreen";
import { ProfileScreen } from "./src/screens/ProfileScreen";
import { RegisterScreen } from "./src/screens/RegisterScreen";
import { SavedSchemesScreen } from "./src/screens/SavedSchemesScreen";
import { SchemeDetailScreen } from "./src/screens/SchemeDetailScreen";
import { SchemeListScreen } from "./src/screens/SchemeListScreen";
import { VerifyEmailScreen } from "./src/screens/VerifyEmailScreen";
import { WelcomeScreen } from "./src/screens/WelcomeScreen";

const Stack = createNativeStackNavigator<RootStackParamList>();

export default function App() {
  return (
    <AuthProvider>
      <NavigationContainer>
        <StatusBar style="light" />
        <Stack.Navigator
          initialRouteName="Welcome"
          screenOptions={{
            headerStyle: { backgroundColor: "#0F2942" },
            headerTintColor: "#FFFFFF",
            headerTitleStyle: { fontWeight: "700" },
          }}
        >
          <Stack.Screen
            name="Welcome"
            component={WelcomeScreen}
            options={{ headerShown: false }}
          />
          <Stack.Screen
            name="Login"
            component={LoginScreen}
            options={{ title: "Sign In" }}
          />
          <Stack.Screen
            name="Register"
            component={RegisterScreen}
            options={{ title: "Create Account" }}
          />
          <Stack.Screen
            name="VerifyEmail"
            component={VerifyEmailScreen}
            options={{ title: "Verify Email" }}
          />
          <Stack.Screen
            name="ForgotPassword"
            component={ForgotPasswordScreen}
            options={{ title: "Password Recovery" }}
          />
          <Stack.Screen
            name="Dashboard"
            component={DashboardScreen}
            options={{ title: "Citizen Dashboard" }}
          />
          <Stack.Screen
            name="Assistant"
            component={AssistantScreen}
            options={{ title: "CivicMind AI Assistant" }}
          />
          <Stack.Screen
            name="Metasearch"
            component={MetasearchScreen}
            options={{ title: "Metasearch" }}
          />
          <Stack.Screen
            name="SchemeList"
            component={SchemeListScreen}
            options={({ route }) => ({ title: route.params.title })}
          />
          <Stack.Screen
            name="SchemeDetail"
            component={SchemeDetailScreen}
            options={({ route }) => ({ title: route.params.title || "Scheme Details" })}
          />
          <Stack.Screen
            name="SavedSchemes"
            component={SavedSchemesScreen}
            options={{ title: "Saved Schemes" }}
          />
          <Stack.Screen
            name="Profile"
            component={ProfileScreen}
            options={{ title: "Citizen Profile" }}
          />
          <Stack.Screen
            name="DomainPreview"
            component={DomainPreviewScreen}
            options={({ route }) => ({ title: route.params.title })}
          />
          <Stack.Screen
            name="Connectivity"
            component={ConnectivityScreen}
            options={{ title: "API & DB Diagnostics" }}
          />
        </Stack.Navigator>
      </NavigationContainer>
    </AuthProvider>
  );
}
