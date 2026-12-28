import { Stack, router, useSegments } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppHeader from "@/components/layout/AppHeader";
import useRealtimeConnection from "@/features/chat/useRealtimeConnection";
import useAuth from "@/hooks/useAuth";
import { markUserInteraction } from "@/services/chat/realtime/user-activity";
import { colors } from "@/theme";

// Telas com a barra branca da conversa colada no cabeçalho do app. No Figma, ela cobre
// a sombra do cabeçalho (CHAT 23.15, 24.01 e 30.12).
const ROUTES_WITH_CONVERSATION_BAR = [
  "chat/[id]",
  "chat/[id]/messages/[messageId]/thread",
  "chat/restricted",
];

// Chat (SPEC-022 e SPEC-023): lista de conversas, Solicitações, o aviso da
// pessoa de perfil restrito, nova conversa 1 pra 1, criar grupo ou
// canal, a conversa e, a partir dela, o detalhe do grupo ou canal, a adição de
// participantes e a escolha do novo dono antes de sair (histórias 1 a 4).
//
// A conexão em tempo real das mensagens (SPEC-024) fica aberta enquanto o
// colaborador está em alguma tela do Chat. Todo toque nelas conta como
// interação: sem interação dentro da janela de inatividade da sessão, a
// conexão não é reaberta nem chama a API sozinha (ADR-043, item 4).
export default function ChatLayout() {
  const { signOut, user } = useAuth();
  const insets = useSafeAreaInsets();
  const route = useSegments().join("/");

  useRealtimeConnection();

  // Só observa o toque: devolver `false` deixa a tela tratá-lo normalmente.
  function noteInteraction() {
    markUserInteraction();
    return false;
  }

  async function handleLogout() {
    await signOut();
    router.replace("/");
  }

  return (
    <View onStartShouldSetResponderCapture={noteInteraction} style={styles.layout}>
      <StatusBar style="light" />
      <AppHeader
        hasShadow={!ROUTES_WITH_CONVERSATION_BAR.includes(route)}
        onLogout={handleLogout}
        user={user}
      />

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
          <Stack.Screen name="requests/index" options={{ animation: "none" }} />
          <Stack.Screen name="restricted" />
          <Stack.Screen name="new" />
          <Stack.Screen name="create" />
          <Stack.Screen name="[id]/index" />
          <Stack.Screen name="[id]/details" />
          <Stack.Screen name="[id]/add-participants" />
          <Stack.Screen name="[id]/new-owner" />
          <Stack.Screen name="[id]/messages/[messageId]/info" />
          <Stack.Screen name="[id]/messages/[messageId]/thread" />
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
