import { Stack, router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppHeader from "@/components/layout/AppHeader";
import useAuth from "@/hooks/useAuth";
import { colors } from "@/theme";

// Tarefas (SPEC-035). Por enquanto só a criação, aberta pela rota `/tasks/new`:
// onde o módulo entra no app ainda é decisão da UX/UI (plan.md, "Pendências"),
// e Minhas tarefas é da SPEC-036.
export default function TasksLayout() {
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
      <View style={[styles.content, { paddingBottom: insets.bottom }]}>
        <Stack screenOptions={{ contentStyle: styles.screen, headerShown: false }}>
          <Stack.Screen name="new" />
        </Stack>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  layout: { flex: 1, backgroundColor: colors.background.default },
  content: { flex: 1 },
  screen: { backgroundColor: colors.background.default },
});
