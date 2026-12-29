import { useEffect, useRef } from "react";
import { Keyboard, StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import ScreenBackground from "@/components/layout/ScreenBackground";
import BackButton from "@/components/ui/BackButton";
import BrandHeader from "@/features/landing/components/BrandHeader";
import PanelEdge from "@/features/landing/components/PanelEdge";
import { BRAND_SPACE, entryPanelStyle } from "@/features/landing/entry-panel";
import { colors } from "@/theme";

/**
 * Moldura das telas de primeiro acesso (AUTH 03.3 e USR 03): a marca com o
 * selo de acesso seguro sobre o fundo escuro e o conteúdo num painel claro,
 * como o painel do login.
 *
 * @param {() => void} [onBack] sem ele, o "Voltar" não aparece.
 * @param {string} [scrollKey] trocar o valor leva a rolagem de volta ao topo,
 *   como ao avançar uma etapa.
 * @param {ReactNode} [footer] ações da barra fixa do rodapé, fora da rolagem
 *   (FR-013 da SPEC-017; USR 17.01 a 17.20).
 */
export default function FirstAccessLayout({ onBack, backDisabled, scrollKey, footer, children }) {
  const scrollViewRef = useRef(null);

  useEffect(() => {
    Keyboard.dismiss();
    scrollViewRef.current?.scrollTo({ y: 0, animated: false });
  }, [scrollKey]);

  return (
    <ScreenBackground hasPanel>
      <View style={styles.header}>
        <BrandHeader showSecureAccess />
      </View>

      <View style={styles.panel}>
        <PanelEdge />

        {onBack ? (
          <BackButton
            onPress={backDisabled ? undefined : onBack}
            style={[styles.backButton, backDisabled && styles.dimmed]}
            variant="entry"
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

        {footer ? (
          <View style={styles.footer} testID="first-access-footer">
            <View style={styles.footerContent}>{footer}</View>
          </View>
        ) : null}
      </View>
    </ScreenBackground>
  );
}

const styles = StyleSheet.create({
  header: {
    paddingTop: BRAND_SPACE.top,
    paddingHorizontal: 24,
    paddingBottom: BRAND_SPACE.bottom,
  },
  panel: { ...entryPanelStyle, flex: 1 },
  backButton: { zIndex: 1, minHeight: 66, paddingTop: 16, paddingBottom: 6, paddingHorizontal: 24 },
  dimmed: { opacity: 0.45 },
  scrollContent: { flexGrow: 1, paddingHorizontal: 24, paddingBottom: 32 },
  withoutBack: { paddingTop: 28 },
  content: { width: "100%", maxWidth: 560, alignSelf: "center" },
  // "Barra de ação fixa" dos frames USR 17.01 a 17.20. O frame deixa 28 embaixo
  // contando a barra do celular, que aqui já fica na área segura.
  footer: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 8,
  },
  footerContent: {
    width: "100%",
    maxWidth: 560,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
});
