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
import { spacing } from "@/theme";

export default function HomeScreen() {
  const { signIn } = useAuth();
  const [isLoginVisible, setIsLoginVisible] = useState(false);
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
    paddingTop: spacing.xl,
    paddingHorizontal: spacing.xxl,
  },
  container: {
    flex: 1,
    justifyContent: "space-between",
  },
});
