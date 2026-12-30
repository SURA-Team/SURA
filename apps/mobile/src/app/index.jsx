import { useEffect, useRef, useState } from "react";
import { router } from "expo-router";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import AuthFlow from "@/features/auth/components/AuthFlow";
import BrandHeader from "@/features/landing/components/BrandHeader";
import HeroContent from "@/features/landing/components/HeroContent";
import { BRAND_HEIGHT, BRAND_SPACE } from "@/features/landing/entry-panel";
import ScreenBackground from "@/components/layout/ScreenBackground";
import useAuth from "@/hooks/useAuth";
import { entryRouteFor } from "@/services/auth/access-stage";
import { getLoginErrorFeedback } from "@/services/http/errors";

export default function HomeScreen() {
  const { loginNotice, signIn } = useAuth();
  // O login começa fechado e só abre sozinho quando a retomada falha ou a
  // sessão termina, sem aviso: a própria tela já diz o que fazer (AUTH 06.3).
  const [isLoginVisible, setIsLoginVisible] = useState(Boolean(loginNotice));
  const [handledNoticeId, setHandledNoticeId] = useState(
    loginNotice?.id ?? null,
  );

  if (loginNotice && loginNotice.id !== handledNoticeId) {
    setHandledNoticeId(loginNotice.id);
    setIsLoginVisible(true);
  }
  const [modalConfig, setModalConfig] = useState(null);
  const [isSigningIn, setIsSigningIn] = useState(false);
  const [brandHeight, setBrandHeight] = useState(BRAND_HEIGHT);
  const scrollViewRef = useRef(null);

  // Com a letra grande do sistema, a Entrada rola até o "Continuar". A marca
  // volta ao topo, porque o painel para logo abaixo dela.
  useEffect(() => {
    if (isLoginVisible) scrollViewRef.current?.scrollTo({ y: 0, animated: true });
  }, [isLoginVisible]);

  async function handleLogin(credentials) {
    setIsSigningIn(true);
    try {
      const { accessStage } = await signIn(credentials);
      setIsLoginVisible(false);
      // Senha temporária ou autocadastro pendente abrem o primeiro acesso.
      router.replace(entryRouteFor(accessStage));
    } catch (error) {
      const { title, description, isWrongCredential } = getLoginErrorFeedback(error);
      setModalConfig({
        iconName: "error-bold",
        title,
        description,
        primaryAction: { label: "Fechar" },
      });
      return {
        fieldErrors:
          isWrongCredential
            ? {
                email: "Confira seu e-mail.",
                password: "Confira sua senha.",
              }
            : null,
      };
    } finally {
      setIsSigningIn(false);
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
    <ScreenBackground hasPanel={isLoginVisible}>
      <ScrollView
        ref={scrollViewRef}
        scrollEnabled={!isLoginVisible}
        style={styles.scrollView}
        contentContainerStyle={styles.scrollContent}
      >
        <View style={styles.container}>
          <BrandHeader
            showSecureAccess={isLoginVisible}
            onLayout={(event) => setBrandHeight(event.nativeEvent.layout.height)}
          />
          <HeroContent onContinue={() => setIsLoginVisible(true)} />
        </View>
      </ScrollView>

      <AuthFlow
        visible={isLoginVisible}
        brandHeight={brandHeight}
        onClose={() => setIsLoginVisible(false)}
        onLogin={handleLogin}
        onContactSubmit={handleContactSubmit}
      />

      <AppModal
        visible={Boolean(modalConfig)}
        {...(modalConfig ?? {})}
        busyLabel={isSigningIn ? "Entrando" : null}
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
    paddingTop: BRAND_SPACE.top,
    paddingHorizontal: 24,
  },
  container: {
    flex: 1,
    justifyContent: "space-between",
    // Com a letra grande, o texto encosta na marca. Este mínimo o deixa todo atrás
    // do painel do login, sem sobrar uma linha entre os dois.
    gap: BRAND_SPACE.bottom,
  },
});
