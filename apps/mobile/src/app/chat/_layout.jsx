import { Stack } from "expo-router";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import useRealtimeConnection from "@/features/chat/useRealtimeConnection";
import SystemInsetsProvider from "@/providers/SystemInsetsProvider";
import { colors } from "@/theme";

// Chat (SPEC-022 e SPEC-023): lista de conversas, Solicitações, o aviso da
// pessoa de perfil restrito, nova conversa 1 pra 1, criar grupo ou
// canal, a conversa e, a partir dela, o detalhe do grupo ou canal, a adição de
// participantes e a escolha do novo dono antes de sair (histórias 1 a 4).
//
// A conexão em tempo real das mensagens (SPEC-024) fica aberta enquanto o
// colaborador está em alguma tela do Chat. O toque nelas conta como interação
// (ADR-043, item 4), e quem o observa é o `AppShell`, junto com o cabeçalho.
export default function ChatLayout() {
  useRealtimeConnection();

  return (
    <SystemInsetsProvider>
      <ChatScreens />
    </SystemInsetsProvider>
  );
}

function ChatScreens() {
  const insets = useSafeAreaInsets();

  return (
    // A área segura inferior fica fora das telas, como nos demais layouts
    // (TASK-ORG-027): o campo de escrever não fica sob a barra de navegação do Android.
    <View style={[styles.layout, { paddingBottom: insets.bottom }]}>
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
  );
}

const styles = StyleSheet.create({
  layout: {
    flex: 1,
    backgroundColor: colors.background.default,
  },
  screen: {
    backgroundColor: colors.background.default,
  },
});
