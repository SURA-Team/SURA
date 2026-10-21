import { ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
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
  const insets = useSafeAreaInsets();
  const contentStyle = [styles.content, { paddingBottom: Math.max(24, insets.bottom + 24) }];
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
          contentContainerStyle={contentStyle}
          extraBottomInset={insets.bottom}
          showsVerticalScrollIndicator={false}
        >
          {body}
        </KeyboardAwareScrollView>
      ) : (
        <ScrollView contentContainerStyle={contentStyle} showsVerticalScrollIndicator={false}>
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
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
});
