import React from "react";
import { NavigationContainer } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { StatusBar } from "expo-status-bar";
import type { RootStackParamList } from "./src/navigation/types";
import { WelcomeScreen } from "./src/screens/WelcomeScreen";
import { DomainPreviewScreen } from "./src/screens/DomainPreviewScreen";
import { ConnectivityScreen } from "./src/screens/ConnectivityScreen";

const Stack = createNativeStackNavigator<RootStackParamList>();

export default function App() {
  return (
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
  );
}
