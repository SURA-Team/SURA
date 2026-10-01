import { useState } from "react";
import { router } from "expo-router";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import AuthFlow from "@/features/auth/components/AuthFlow";
import BrandHeader from "@/features/landing/components/BrandHeader";
import HeroContent from "@/features/landing/components/HeroContent";
import ScreenBackground from "@/components/layout/ScreenBackground";
import useAuth from "@/hooks/useAuth";
import { getLoginErrorMessage } from "@/services/http/errors";

export default function HomeScreen() {
  const { loginNotice, signIn } = useAuth();
  // Depois da abertura, a landing aparece com o painel fechado, inclusive
  // enquanto o desbloqueio local é pedido. O painel só abre sozinho quando uma
  // retomada não pode ser concluída (Retomada de Acesso, 4.8).
  const [isLoginVisible, setIsLoginVisible] = useState(Boolean(loginNotice));
  const [handledNoticeId, setHandledNoticeId] = useState(
    loginNotice?.id ?? null,
  );

  if (loginNotice && loginNotice.id !== handledNoticeId) {
    setHandledNoticeId(loginNotice.id);
    setIsLoginVisible(true);
  }
  const [modalConfig, setModalConfig] = useState(null);

  async function handleLogin(credentials) {
    try {
      await signIn(credentials);
      setIsLoginVisible(false);
      router.replace("/home");
    } catch (error) {
      setModalConfig({
        iconName: "error",
        title: "Não foi possível conectar",
        description: getLoginErrorMessage(error),
        primaryAction: { label: "Fechar" },
      });
      return {
        fieldErrors:
          error?.status === 400 || error?.status === 401
            ? {
                email: "Confira seu e-mail.",
                password: "Confira sua senha.",
              }
            : null,
      };
    }
  }

  function handleContactSubmit() {
    setModalConfig({
      iconName: "confirmed",
      title: "Mensagem enviada",
      description: "Sua solicitação foi recebida.",
      primaryAction: { label: "Fechar" },
    });
  }

  return (
    <ScreenBackground>
      <ScrollView
        style={styles.scrollView}
        contentContainerStyle={styles.scrollContent}
      >
        <View style={styles.container}>
          <BrandHeader showSecureAccess={isLoginVisible} />
          <HeroContent onContinue={() => setIsLoginVisible(true)} />
        </View>
      </ScrollView>

      <AuthFlow
        visible={isLoginVisible}
        notice={loginNotice?.message}
        onClose={() => setIsLoginVisible(false)}
        onLogin={handleLogin}
        onContactSubmit={handleContactSubmit}
      />

      <AppModal
        visible={Boolean(modalConfig)}
        {...(modalConfig ?? {})}
        onRequestClose={() => setModalConfig(null)}
      />
    </ScreenBackground>
  );
}

const styles = StyleSheet.create({
  scrollView: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    paddingTop: 20,
    paddingHorizontal: 24,
  },
  container: {
    flex: 1,
    justifyContent: "space-between",
  },
});
