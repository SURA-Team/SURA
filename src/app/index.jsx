import { useState } from "react";
import { router } from "expo-router";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "../components/AppModal";
import AuthFlow from "../components/AuthFlow";
import BrandHeader from "../components/BrandHeader";
import HeroContent from "../components/HeroContent";
import ScreenBackground from "../components/ScreenBackground";
import useAuth from "../hooks/useAuth";
import { getLoginErrorMessage } from "../services/http/errors";

export default function HomeScreen() {
  const { signIn } = useAuth();
  const [isLoginVisible, setIsLoginVisible] = useState(false);
  const [modalConfig, setModalConfig] = useState(null);

  async function handleLogin(credentials) {
    try {
      await signIn(credentials);
      setIsLoginVisible(false);
      setModalConfig({
        iconName: "confirmed",
        title: "Login realizado",
        description: "Sua sessão foi iniciada com segurança.",
        primaryAction: {
          label: "Continuar",
          onPress: () => router.replace("/home"),
        },
      });
    } catch (error) {
      setModalConfig({
        title: "Não foi possível entrar",
        description: getLoginErrorMessage(error),
        primaryAction: { label: "Fechar" },
      });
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
    paddingTop: 20,
    paddingHorizontal: 24,
  },
  container: {
    flex: 1,
    justifyContent: "space-between",
  },
});
