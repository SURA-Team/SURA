import { Stack, router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppHeader from "@/components/layout/AppHeader";
import useAuth from "@/hooks/useAuth";
import { colors } from "@/theme";

/** Menu Vínculos (FEAT-ORG-008 e TASK-ORG-018). */
export default function LinksLayout() {
  const { signOut, user } = useAuth();
  const insets = useSafeAreaInsets();

  async function handleLogout() {
    await signOut();
    router.replace("/");
  }

  return (
    <View style={styles.layout}>
      <StatusBar style="light" />
      <AppHeader onLogout={handleLogout} user={user} />

      {/* A área segura inferior fica fora da rolagem das telas: assim nada é
          desenhado sob a barra de navegação translúcida do Android, onde um
          toque aciona o sistema e não o botão (TASK-ORG-027). */}
      <View style={[styles.content, { paddingBottom: insets.bottom }]}>
        <Stack
          screenOptions={{
            contentStyle: styles.screen,
            headerShown: false,
          }}
        >
          <Stack.Screen name="index" options={{ animation: "none" }} />
          <Stack.Screen name="properties/index" />
          <Stack.Screen name="properties/[type]" />
          <Stack.Screen name="properties/add-sectors" />
          <Stack.Screen name="sectors/index" />
          <Stack.Screen name="sectors/[id]" />
          <Stack.Screen name="sectors/add-job-titles" />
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
