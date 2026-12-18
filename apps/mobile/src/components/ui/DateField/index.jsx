import { useRef } from "react";
import { StyleSheet, Text, TextInput, View } from "react-native";
import Icon from "@/components/ui/Icon";
import useKeyboardAwareInput from "@/hooks/useKeyboardAwareInput";
import { colors, fontVariants } from "@/theme";

/**
 * Campo de data digitada, com o ícone de calendário (HIST 12.17). O ícone é só
 * visual: não há seletor de calendário. A máscara e a mensagem de erro são de
 * quem usa, porque o frame mostra um erro só para o par "De" e "Até".
 *
 * @param {string} label rótulo acima do campo, em caixa alta.
 * @param {string} accessibilityLabel nome do campo para o leitor de tela.
 * @param {boolean} [invalid] borda vermelha.
 */
export default function DateField({
  label,
  accessibilityLabel,
  value,
  invalid = false,
  onChangeText,
}) {
  const inputRef = useRef(null);
  const handleFocus = useKeyboardAwareInput(inputRef);

  return (
    <View style={styles.container}>
      <Text style={styles.label}>{label}</Text>
      <View style={[styles.box, invalid && styles.boxInvalid]}>
        <TextInput
          accessibilityLabel={accessibilityLabel}
          accessibilityState={{ invalid }}
          keyboardType="number-pad"
          maxLength={10}
          onChangeText={onChangeText}
          onFocus={handleFocus}
          placeholder="dd/mm/aaaa"
          placeholderTextColor={colors.palette.grey[500]}
          ref={inputRef}
          style={styles.input}
          value={value}
        />
        <Icon color={colors.palette.grey[500]} name="calendar" size={20} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, minWidth: 0, gap: 6 },
  label: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  // Valores do campo "Entrada" do HIST 12.17.
  box: {
    minHeight: 53,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 14,
    borderWidth: 2,
    borderColor: colors.palette.grey[200],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  boxInvalid: { borderColor: colors.wireframe.errorText },
  input: {
    ...fontVariants.inter.regular,
    flex: 1,
    minWidth: 0,
    paddingVertical: 0,
    fontSize: 16,
    color: colors.palette.grey[900],
  },
});
