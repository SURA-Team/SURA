// Só os pesos que `src/theme/typography.js` expõe. Cada arquivo extra aqui é
// custo de partida: o Android descompacta as fontes do APK para o cache a cada
// abertura a frio, e o app fica no splash até todas resolverem.
import {
  Inter_400Regular,
  Inter_500Medium,
  Inter_600SemiBold,
  Inter_700Bold,
} from "@expo-google-fonts/inter";
import {
  Montserrat_400Regular,
  Montserrat_500Medium,
  Montserrat_600SemiBold,
  Montserrat_700Bold,
} from "@expo-google-fonts/montserrat";
import { useFonts } from "expo-font";
import { Stack } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { useCallback, useEffect, useState } from "react";
import { Platform, StyleSheet, View } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import AppShell from "@/components/layout/AppShell";
import AppOpening from "@/components/ui/AppOpening";
import Loading from "@/components/ui/Loading";
import SessionResumeOverlay from "@/features/auth/components/SessionResumeOverlay";
import ChatInAppNoticeHost from "@/features/chat/components/ChatInAppNotice";
import RejectedPhotoNoticeHost from "@/features/first-access/components/RejectedPhotoNoticeHost";
import useNotificationResponseRouting from "@/features/notifications/useNotificationResponseRouting";
import TaskNoticeHost from "@/features/tasks/components/TaskNoticeHost";
import useAuth from "@/hooks/useAuth";
import AuthProvider from "@/providers/AuthProvider";
import NotificationsProvider from "@/providers/NotificationsProvider";
import SystemInsetsProvider from "@/providers/SystemInsetsProvider";
import { ACCESS_STAGE } from "@/services/auth/access-stage";
import { colors } from "@/theme";

SplashScreen.preventAutoHideAsync();

// Telas de depois do login, todas abaixo do mesmo cabeçalho (`AppShell`).
const APP_SCREENS = [
  "home",
  "properties",
  "sectors",
  "job-titles",
  "links",
  "users",
  "files",
  "chat",
  "tasks",
  "notifications",
];

// No iPhone, Tarefas e Notificações deslizam, abaixo do cabeçalho: sem a animação do
// sistema, o gesto de voltar fecha a tela assim que começa. As outras trocam sem animação.
const IOS_SLIDING_SCREENS = ["tasks", "notifications"];

function AppNavigator() {
  const {
    accessStage,
    isAuthenticated,
    isRestoringSession,
    onResumeAction,
    resumeStatus,
  } = useAuth();
  // Toque no push: abre o destino, ou guarda até o login (SPEC-040).
  useNotificationResponseRouting();

  if (isRestoringSession) {
    return (
      <View style={styles.loadingScreen}>
        <Loading accessibilityLabel="Restaurando sessão" />
      </View>
    );
  }

  // A retomada fica por cima da navegação, sem desmontá-la.
  return (
    <View style={styles.navigator}>
      <AppStack
        hasPendingFirstAccess={accessStage !== ACCESS_STAGE.READY}
        isAuthenticated={isAuthenticated}
      />
      {/* O aviso da tarefa criada continua visível na tela de onde a criação
          foi aberta (SPEC-035, cenário 1.5). */}
      <TaskNoticeHost />
      {/* Push do Chat com o aplicativo aberto, de outra conversa (SPEC-028, CHAT 28.02). */}
      <ChatInAppNoticeHost />
      <SessionResumeOverlay
        status={resumeStatus}
        onRetry={onResumeAction}
        onGoToLogin={onResumeAction}
      />
      <RejectedPhotoNoticeHost />
    </View>
  );
}

// Com troca de senha ou autocadastro pendentes, só o primeiro acesso fica
// disponível: o restante do app é bloqueado (FEAT-AUTH-009 e FEAT-USER-013).
function AppStack({ isAuthenticated, hasPendingFirstAccess }) {
  return (
    <Stack
      // A moldura muda no mesmo instante que a tela: por fora do navegador, o cabeçalho
      // chegaria um passo depois, e a tela nova daria um pulo para baixo.
      layout={({ children, state }) => {
        const screen = state.routes[state.index]?.name;
        return (
          <AppShell screen={APP_SCREENS.includes(screen) ? screen : null}>{children}</AppShell>
        );
      }}
      screenOptions={({ route }) => ({
        animation:
          Platform.OS === "ios" && IOS_SLIDING_SCREENS.includes(route.name) ? "default" : "none",
        headerShown: false,
      })}
    >
      <Stack.Protected guard={!isAuthenticated}>
        <Stack.Screen name="index" />
      </Stack.Protected>
      <Stack.Protected guard={isAuthenticated && hasPendingFirstAccess}>
        <Stack.Screen name="first-access" />
      </Stack.Protected>
      <Stack.Protected guard={isAuthenticated && !hasPendingFirstAccess}>
        {APP_SCREENS.map((name) => (
          <Stack.Screen key={name} name={name} />
        ))}
      </Stack.Protected>
    </Stack>
  );
}

export default function RootLayout() {
  const [fontsLoaded, fontError] = useFonts({
    Inter_400Regular,
    Inter_500Medium,
    Inter_600SemiBold,
    Inter_700Bold,
    Montserrat_400Regular,
    Montserrat_500Medium,
    Montserrat_600SemiBold,
    Montserrat_700Bold,
  });

  const [hasOpeningFinished, setHasOpeningFinished] = useState(false);
  const [isOpeningReady, setIsOpeningReady] = useState(false);
  // A abertura só começa a tocar depois que o splash nativo sai: enquanto ele
  // estiver na frente, a animação correria escondida e o usuário veria apenas
  // o último pedaço dela.
  const [hasSplashHidden, setHasSplashHidden] = useState(false);

  const areFontsReady = fontsLoaded || Boolean(fontError);

  // A abertura segue na tela até a animação terminar E as fontes resolverem.
  // Normalmente as fontes chegam bem antes do fim dos 4,8s de animação; o
  // segundo termo só cobre o caso de elas demorarem mais que isso.
  const isOpeningVisible = !hasOpeningFinished || !areFontsReady;

  const handleOpeningReady = useCallback(() => setIsOpeningReady(true), []);

  const handleOpeningFinish = useCallback(() => {
    // Também marca a abertura como pronta: se ela terminar antes do primeiro
    // layout (redução de movimento, por exemplo), o splash nativo ainda sai.
    setIsOpeningReady(true);
    setHasOpeningFinished(true);
  }, []);

  // O splash nativo sai assim que a abertura esta montada, pintada e com a
  // composicao do Lottie parseada. As fontes NAO entram nesse gate: a animacao
  // nao usa nenhuma delas (o Lottie traz os glifos embutidos), entao esperar
  // pelas 36 famílias aqui so adiava o inicio da abertura. Elas carregam por
  // baixo, durante a animacao.
  useEffect(() => {
    if (!isOpeningReady) return;

    SplashScreen.hideAsync()
      .catch(() => {})
      .finally(() => setHasSplashHidden(true));
  }, [isOpeningReady]);

  return (
    // Os gestos do Gesture Handler (o arrasto dos colaboradores vinculados, por
    // exemplo) só são reconhecidos abaixo desta raiz, por isso ela envolve o app
    // inteiro.
    <GestureHandlerRootView style={styles.root}>
      {areFontsReady ? (
        <SystemInsetsProvider>
          <AuthProvider isReadyToResume={!isOpeningVisible}>
            <NotificationsProvider>
              <AppNavigator />
            </NotificationsProvider>
          </AuthProvider>
        </SystemInsetsProvider>
      ) : null}

      {isOpeningVisible ? (
        <AppOpening
          isActive={hasSplashHidden}
          onFinish={handleOpeningFinish}
          onReady={handleOpeningReady}
        />
      ) : null}
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.background.splash,
  },
  navigator: {
    flex: 1,
  },
  loadingScreen: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.background.default,
  },
});
