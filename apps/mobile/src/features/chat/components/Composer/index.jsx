import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_CONTENTS, BUTTON_SIZES } from "@/components/ui/Button";
import { colors, fontVariants, typography } from "@/theme";

/**
 * `Chat / Campo de escrever`, só para quem tem `viewer.canPublish`.
 *
 * O envio é da SPEC-024: até ela chegar, o campo aparece desabilitado, com o
 * botão de enviar também desabilitado. Assim a tela já mostra quem escreve na
 * conversa (cenários 2.7 e 2.8), sem deixar o colaborador digitar um texto que
 * não teria para onde ir.
 *
 * Por isso o campo ainda não é um `TextInput`: sem digitação, não há teclado
 * para acompanhar. A SPEC-024 troca a moldura pelo campo de texto, com o
 * tratamento do teclado que o rodapé da conversa pedir (regra
 * `no-restricted-imports` do `eslint.config.js`), e liga o envio.
 */
export default function Composer() {
  return (
    <View style={styles.container}>
      <View
        accessibilityHint="O envio de mensagens ainda não está disponível."
        accessibilityLabel="Escreva uma mensagem"
        accessibilityState={{ disabled: true }}
        accessible
        style={styles.input}
      >
        <Text numberOfLines={1} style={styles.placeholder}>
          Escreva uma mensagem
        </Text>
      </View>
      <Button
        accessibilityLabel="Enviar mensagem"
        content={BUTTON_CONTENTS.ICON_ONLY}
        disabled
        iconLeft="send"
        size={BUTTON_SIZES.MEDIUM}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingHorizontal: 16,
    paddingVertical: 10,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  input: {
    flex: 1,
    minHeight: 44,
    paddingHorizontal: 16,
    justifyContent: "center",
    borderRadius: 22,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.palette.grey[50],
  },
  placeholder: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.placeholder,
  },
});
