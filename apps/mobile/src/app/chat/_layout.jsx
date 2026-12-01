import { Stack, router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppHeader from "@/components/layout/AppHeader";
import useAuth from "@/hooks/useAuth";
import { colors } from "@/theme";

// Chat (SPEC-022): lista de conversas, nova conversa 1 pra 1 e a conversa. As
// telas de criar grupo ou canal e de detalhe entram aqui com as histórias 3 e 4.
export default function ChatLayout() {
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

      {/* A área segura inferior fica fora das telas, como nos demais layouts
          (TASK-ORG-027): o campo de escrever não fica sob a barra de navegação
          do Android. */}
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
