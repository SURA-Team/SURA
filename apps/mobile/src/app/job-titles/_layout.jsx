import { Stack, router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppHeader from "@/components/layout/AppHeader";
import { ICON_SETS, IconSetProvider } from "@/components/ui/Icon";
import useAuth from "@/hooks/useAuth";
import { colors } from "@/theme";

export default function JobTitlesLayout() {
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

      {/* Os frames de cargo desenham os ícones com o Phosphor Regular (CARG
          07.01 a 07.45; SPEC-007, D18): vale para as telas de cargo, não para o
          cabeçalho do app. */}
      <IconSetProvider value={ICON_SETS.PHOSPHOR}>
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
            <Stack.Screen name="new" />
            <Stack.Screen name="[id]/index" />
            <Stack.Screen name="[id]/edit" />
            <Stack.Screen name="[id]/history" />
          </Stack>
        </View>
      </IconSetProvider>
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
