import { router, useSegments } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import AppHeader from "@/components/layout/AppHeader";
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

function FixedHeader() {
  const { signOut, user } = useAuth();
  const route = useSegments().join("/");

  async function handleLogout() {
    await signOut();
    router.replace("/");
  }

  return (
    <>
      <StatusBar style="light" />
      <AppHeader
        hasShadow={!ROUTES_WITH_CONVERSATION_BAR.includes(route)}
        onLogout={handleLogout}
        user={user}
      />
    </>
  );
}

// Só observa o toque: devolver `false` deixa a tela tratá-lo normalmente.
function noteChatInteraction() {
  markUserInteraction();
  return false;
}

/**
 * Moldura das telas do app (AJUSTE-037). Depois do login há um cabeçalho só, fora das
 * telas: ao trocar de tela, muda apenas o que está abaixo dele, e ele só se mexe para abrir
 * e fechar o menu. Por isso nenhuma tela nem layout de módulo desenha o próprio cabeçalho.
 *
 * @param {object} props
 * @param {import("react").ReactNode} props.children O navegador da raiz.
 * @param {string | null} props.screen A rota da raiz em foco, ou `null` nas telas sem
 *   cabeçalho (entrada e primeiro acesso).
 */
export default function AppShell({ children, screen }) {
  return (
    <View
      // Sem isto, o Android juntaria esta camada à de cima, e o cabeçalho, que tem
      // `elevation`, ficaria na frente dos avisos desenhados sobre o app.
      collapsable={false}
      // Todo toque no Chat, inclusive no cabeçalho, conta como interação: sem ela dentro da
      // janela de inatividade da sessão, a conexão em tempo real não é reaberta nem chama a
      // API sozinha (ADR-043, item 4).
      onStartShouldSetResponderCapture={screen === "chat" ? noteChatInteraction : undefined}
      style={[
        styles.shell,
        screen && styles.appBackground,
        screen === "home" && styles.homeBackground,
      ]}
    >
      {screen ? <FixedHeader /> : null}
      <View style={styles.content}>{children}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  shell: {
    flex: 1,
  },
  // A cor aparece atrás dos cantos arredondados do cabeçalho: é a da tela abaixo dele.
  appBackground: {
    backgroundColor: colors.background.default,
  },
  homeBackground: {
    backgroundColor: colors.background.alt,
  },
  content: {
    flex: 1,
  },
});
