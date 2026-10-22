import { useEffect, useRef } from "react";
import { Keyboard, StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import ScreenBackground from "@/components/layout/ScreenBackground";
import BackButton from "@/components/ui/BackButton";
import BrandHeader from "@/features/landing/components/BrandHeader";
import { colors } from "@/theme";

/**
 * Moldura das telas de primeiro acesso (AUTH 03.3 e USR 03): a marca com o
 * selo de acesso seguro sobre o fundo escuro e o conteúdo num painel claro,
 * como o painel do login.
 *
 * @param {() => void} [onBack] sem ele, o "Voltar" não aparece.
 * @param {string} [scrollKey] trocar o valor leva a rolagem de volta ao topo,
 *   como ao avançar uma etapa.
 */
export default function FirstAccessLayout({ onBack, backDisabled, scrollKey, children }) {
  const scrollViewRef = useRef(null);

  useEffect(() => {
    Keyboard.dismiss();
    scrollViewRef.current?.scrollTo({ y: 0, animated: false });
  }, [scrollKey]);

  return (
    <ScreenBackground>
      <View style={styles.header}>
        <BrandHeader showSecureAccess />
      </View>

      <View style={styles.panel}>
        {onBack ? (
          <BackButton
            onPress={backDisabled ? undefined : onBack}
            style={[styles.backButton, backDisabled && styles.dimmed]}
          />
        ) : null}

        <KeyboardAwareScrollView
          ref={scrollViewRef}
          contentContainerStyle={[styles.scrollContent, !onBack && styles.withoutBack]}
          extraBottomInset={48}
          showsVerticalScrollIndicator={false}
        >
          <View style={styles.content}>{children}</View>
        </KeyboardAwareScrollView>
      </View>
    </ScreenBackground>
  );
}

const styles = StyleSheet.create({
  header: { paddingTop: 20, paddingHorizontal: 24, paddingBottom: 36 },
  panel: {
    flex: 1,
    overflow: "hidden",
    borderTopLeftRadius: 28,
    borderTopRightRadius: 28,
    backgroundColor: colors.background.default,
  },
  backButton: { zIndex: 1, paddingTop: 8, paddingHorizontal: 24 },
  dimmed: { opacity: 0.45 },
  scrollContent: { flexGrow: 1, paddingHorizontal: 24, paddingBottom: 32 },
  withoutBack: { paddingTop: 32 },
  content: { width: "100%", maxWidth: 560, alignSelf: "center" },
});
