import { ScrollView, StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import BackButton from "@/components/ui/BackButton";
import ScreenHeader from "@/components/ui/ScreenHeader";
import { colors } from "@/theme";

/**
 * Estrutura comum das telas de Usuários: rolagem, "Voltar" opcional, título e
 * o conteúdo. `overlays` (pop-ups) ficam fora da rolagem.
 *
 * `keyboardAware` para telas com campos de texto, que precisam subir acima do
 * teclado.
 *
 * `footer`: barra de ação fixa abaixo da rolagem, como "Convidar colaborador"
 * no USR 08. A área segura inferior já fica no layout de Usuários.
 */
export default function UsersScreenFrame({
  title,
  subtitle,
  onBack,
  backLabel,
  keyboardAware = false,
  overlays,
  footer,
  children,
}) {
  const body = (
    <>
      {onBack ? <BackButton accessibilityLabel={backLabel} onPress={onBack} /> : null}
      <ScreenHeader subtitle={subtitle} title={title} />
      {children}
    </>
  );

  return (
    <View style={styles.screen}>
      {keyboardAware ? (
        <KeyboardAwareScrollView
          contentContainerStyle={styles.content}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          {body}
        </KeyboardAwareScrollView>
      ) : (
        <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
          {body}
        </ScrollView>
      )}
      {footer ? <View style={styles.footer}>{footer}</View> : null}
      {overlays}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  // Medidas da "Barra de ação fixa" do USR 08 (TASK-USER-025).
  footer: {
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -4 },
    shadowOpacity: 0.08,
    shadowRadius: 16,
    elevation: 8,
  },
});
