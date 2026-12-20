import { Stack, router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppHeader from "@/components/layout/AppHeader";
import useAuth from "@/hooks/useAuth";
import { colors } from "@/theme";

// Tarefas: Minhas tarefas, em `/tasks`, o detalhe e a edição (SPEC-036), a
// criação, em `/tasks/new` (SPEC-035), a tarefa indisponível aberta pelo aviso,
// em `/tasks/unavailable` (SPEC-037), o Painel da equipe com a pessoa, em
// `/tasks/team` (SPEC-038), e a busca, em `/tasks/search` (SPEC-039). Onde o
// módulo entra no app ainda é decisão
// da UX/UI (plan.md da SPEC-035, "Pendências").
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
      <View style={styles.content}>
        {/* O espaço de baixo fica dentro de cada tela, e não aqui: assim o branco da
            barra de botão chega ao fim da tela (TAR 38.11 a 38.15). */}
        <Stack
          screenOptions={{
            contentStyle: [styles.screen, { paddingBottom: insets.bottom }],
            headerShown: false,
          }}
        >
          <Stack.Screen name="index" />
          <Stack.Screen name="new" />
          <Stack.Screen name="unavailable" />
          <Stack.Screen name="team/index" />
          <Stack.Screen name="team/[userId]" />
          <Stack.Screen name="search" />
          <Stack.Screen name="[id]/index" />
          <Stack.Screen name="[id]/edit" />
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
