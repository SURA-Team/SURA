import { useState } from "react";
import { router } from "expo-router";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import AuthFlow from "@/features/auth/components/AuthFlow";
import BrandHeader from "@/features/landing/components/BrandHeader";
import HeroContent from "@/features/landing/components/HeroContent";
import ScreenBackground from "@/components/layout/ScreenBackground";
import useAuth from "@/hooks/useAuth";
import { entryRouteFor } from "@/services/auth/access-stage";
import { getLoginErrorMessage } from "@/services/http/errors";

export default function HomeScreen() {
  const { loginNotice, signIn } = useAuth();
  // O login começa fechado e só abre sozinho quando a retomada falha.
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
      const { accessStage } = await signIn(credentials);
      setIsLoginVisible(false);
      // Senha temporária ou autocadastro pendente abrem o primeiro acesso.
      router.replace(entryRouteFor(accessStage));
    } catch (error) {
      setModalConfig({
        iconName: "error-bold",
        title: "Não foi possível conectar",
        description: getLoginErrorMessage(error),
        primaryAction: { label: "Fechar" },
      });
      // A senha temporária vencida estava correta: os campos não ficam em erro.
      const isWrongCredential =
        (error?.status === 400 || error?.status === 401) &&
        error?.code !== "AUTH_TEMPORARY_PASSWORD_EXPIRED";
      return {
        fieldErrors:
          isWrongCredential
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
      iconName: "confirmed-bold",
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
