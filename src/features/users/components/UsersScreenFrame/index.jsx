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
 */
export default function UsersScreenFrame({
  title,
  subtitle,
  onBack,
  backLabel,
  keyboardAware = false,
  overlays,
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
});
