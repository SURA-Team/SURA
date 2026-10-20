import { Stack, router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import AppHeader from "@/components/layout/AppHeader";
import useAuth from "@/hooks/useAuth";
import { colors } from "@/theme";

export default function PropertiesLayout() {
  const { signOut, user } = useAuth();

  async function handleLogout() {
    await signOut();
    router.replace("/");
  }

  return (
    <View style={styles.layout}>
      <StatusBar style="light" />
      <AppHeader onLogout={handleLogout} user={user} />

      <View style={styles.content}>
        <Stack
          screenOptions={{
            contentStyle: styles.screen,
            headerShown: false,
          }}
        >
          <Stack.Screen name="index" options={{ animation: "none" }} />
          <Stack.Screen name="[id]/index" />
          <Stack.Screen name="[id]/edit" />
          <Stack.Screen name="[id]/sectors/[sectorId]/index" />
          <Stack.Screen name="[id]/sectors/[sectorId]/edit" />
          <Stack.Screen name="[id]/sectors/[sectorId]/history" />
          <Stack.Screen name="new" />
          <Stack.Screen name="types/[type]/sectors" />
        </Stack>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  layout: {
    flex: 1,
    backgroundColor: colors.background.default,
  },
  content: {
    flex: 1,
  },
  screen: {
    backgroundColor: colors.background.default,
  },
});
