import { ScrollView, StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import PageHeading from "@/components/ui/PageHeading";
import ScreenHeader from "@/components/ui/ScreenHeader";
import { colors } from "@/theme";

/**
 * Estrutura comum das telas de Usuários: rolagem, "Voltar" opcional, título e
 * o conteúdo. `overlays` (pop-ups) ficam fora da rolagem. Sem `title`, a
 * tela fica sem cabeçalho, como o "Convite enviado!" (USR 15.33).
 *
 * `keyboardAware` para telas com campos de texto, que precisam subir acima do
 * teclado.
 *
 * `footer`: barra de ação fixa abaixo da rolagem, como "Convidar colaborador"
 * no USR 08. A área segura inferior já fica no layout de Usuários.
 *
 * O "Voltar" é o do "Cabeçalho da página" dos frames USR 15, 16 e 19: numa linha
 * de 44, a 4 do título.
 *
 * `revised`: título e subtítulo com a tipografia dos mesmos frames (SPEC-015).
 */
export default function UsersScreenFrame({
  title,
  subtitle,
  onBack,
  backLabel,
  keyboardAware = false,
  overlays,
  footer,
  revised = false,
  children,
}) {
  const body = (
    <>
      {onBack || title ? (
        <View style={styles.heading}>
          {onBack || revised ? (
            <PageHeading
              backAccessibilityLabel={backLabel}
              onBack={onBack}
              subtitle={revised ? subtitle : undefined}
              title={revised ? title : undefined}
              variant="frame"
            />
          ) : null}
          {title && !revised ? <ScreenHeader subtitle={subtitle} title={title} /> : null}
        </View>
      ) : null}
      {children}
    </>
  );

  const contentStyle = [styles.content, onBack && styles.contentWithBack];

  return (
    <View style={styles.screen}>
      {keyboardAware ? (
        <KeyboardAwareScrollView
          contentContainerStyle={contentStyle}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          {body}
        </KeyboardAwareScrollView>
      ) : (
        <ScrollView contentContainerStyle={contentStyle} showsVerticalScrollIndicator={false}>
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
  // O "Voltar" já traz 13 acima do texto (USR 15.18).
  contentWithBack: { paddingTop: 11 },
  heading: { gap: 4 },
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
