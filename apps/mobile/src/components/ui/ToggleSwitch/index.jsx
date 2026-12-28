import { Platform, Pressable, StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Botão de ligar e desligar dos frames (ARQ 02.27 e 02.28; CHAT 22.09), com a
 * bolinha branca dentro. É desenhado aqui, e não pelo `Switch` do React Native,
 * que cada sistema desenha de um jeito.
 *
 * @param {boolean} value ligado ou desligado.
 * @param {(value: boolean) => void} [onChange] recebe o valor novo.
 * @param {string} accessibilityLabel o que o botão liga, para o leitor de tela.
 * @param {string} [label] texto embaixo do botão, como "Pode publicar" (CHAT 22.09).
 * @param {number} [trackWidth] largura do botão: 48 em Arquivos e 46 no Chat.
 */
export default function ToggleSwitch({
  value,
  onChange,
  disabled = false,
  accessibilityLabel,
  label,
  trackWidth = 48,
}) {
  const toggle = () => onChange?.(!value);

  // No navegador, o `Pressable` só atende ao Enter fora do papel de botão; a barra de
  // espaço, que liga e desliga qualquer interruptor, rolaria a página. Vale ao soltar a
  // tecla, como nos botões do navegador: segurá-la não fica ligando e desligando.
  function handleKeyDown(event) {
    if (event.key === " ") event.preventDefault();
  }

  function handleKeyUp(event) {
    if (event.key === " " && !disabled) toggle();
  }

  return (
    <Pressable
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="switch"
      accessibilityState={{ checked: value, disabled }}
      // O navegador não lê o `accessibilityState`.
      aria-checked={value}
      disabled={disabled}
      hitSlop={8}
      onPress={toggle}
      style={styles.container}
      {...(Platform.OS === "web" ? { onKeyDown: handleKeyDown, onKeyUp: handleKeyUp } : null)}
    >
      <View
        style={[
          styles.track,
          { width: trackWidth },
          value && styles.trackOn,
          disabled && styles.trackDisabled,
        ]}
      >
        <View style={[styles.thumb, value && styles.thumbOn]} />
      </View>
      {label ? <Text style={styles.label}>{label}</Text> : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  // Alinhado à direita (CHAT 22.09): o botão não se desloca quando o texto troca entre
  // "Pode publicar" e "Só lê", que têm larguras diferentes.
  container: { alignItems: "flex-end", gap: 4 },
  track: {
    height: 28,
    padding: 3,
    borderRadius: 14,
    backgroundColor: colors.palette.grey[300],
  },
  trackOn: { backgroundColor: colors.brand.primary },
  trackDisabled: { opacity: 0.45 },
  thumb: { width: 22, height: 22, borderRadius: 11, backgroundColor: colors.surface.default },
  thumbOn: { alignSelf: "flex-end" },
  label: {
    ...typography.small,
    ...fontVariants.inter.medium,
    fontSize: 11,
    color: colors.text.secondary,
  },
});
