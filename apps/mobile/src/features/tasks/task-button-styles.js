import { StyleSheet } from "react-native";
import { BUTTON_STYLES } from "@/components/ui/Button";
import { colors } from "@/theme";

// Botões das barras de ação das tarefas (TAR 36.09, 36.11 a 36.16 e 36.24): sem
// conexão, o botão fica cinza, em vez de esmaecido como no resto do app.

const styles = StyleSheet.create({
  button: { borderRadius: 12 },
  outline: { borderWidth: 1.5 },
  // A opacidade desfaz o esmaecimento do `Button` desabilitado.
  disabled: {
    opacity: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.grey[200],
  },
  disabledOutline: { opacity: 1, borderColor: colors.palette.grey[200] },
  danger: { borderColor: colors.palette.red[700] },
  dangerText: { color: colors.palette.red[700] },
  disabledText: { color: colors.palette.grey[400] },
});

/**
 * `style` e `textStyle` do `Button`, preenchido ou com contorno.
 *
 * @param {boolean} [options.isDanger] contorno e texto vermelhos, como "Excluir"
 * (TAR 36.14).
 */
export function taskButtonStyles({
  buttonStyle = BUTTON_STYLES.PRIMARY,
  disabled = false,
  isDanger = false,
} = {}) {
  const isOutline = buttonStyle === BUTTON_STYLES.OUTLINE;

  return {
    style: [
      styles.button,
      isOutline && styles.outline,
      isDanger && styles.danger,
      disabled && (isOutline ? styles.disabledOutline : styles.disabled),
    ],
    textStyle: [isDanger && styles.dangerText, disabled && styles.disabledText],
  };
}
