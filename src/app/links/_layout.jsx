import { Stack, router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import AppHeader from "@/components/layout/AppHeader";
import useAuth from "@/hooks/useAuth";
import { colors } from "@/theme";

/** Menu Vínculos (FEAT-ORG-008 e TASK-ORG-018). */
export default function LinksLayout() {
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
          <Stack.Screen name="properties/index" />
          <Stack.Screen name="properties/[type]" />
          <Stack.Screen name="sectors/index" />
          <Stack.Screen name="sectors/[id]" />
          <Stack.Screen name="job-titles/index" />
          <Stack.Screen name="job-titles/[id]" />
          <Stack.Screen name="roles/index" />
          <Stack.Screen name="roles/[code]" />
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
