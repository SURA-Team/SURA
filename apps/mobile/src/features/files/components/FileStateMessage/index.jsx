import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

const TONES = Object.freeze({
  neutral: { background: colors.surface.tint, color: colors.brand.primary },
  warning: { background: colors.status.warningBackground, color: colors.status.warningText },
  danger: { background: colors.status.neutralBackground, color: colors.status.danger },
});

/**
 * Estado da lista ou da pré-visualização de Arquivos: vazio, nenhum resultado,
 * erro, sem permissão, em verificação, acesso expirado e indisponível.
 *
 * @param {{ label: string, onPress: () => void, iconLeft?: string }} [action]
 *   botão do estado, como "Tentar novamente".
 * @param {boolean} [compact] dentro de um cartão, com menos respiro.
 */
export default function FileStateMessage({
  iconName,
  tone = "neutral",
  title,
  description,
  action,
  compact = false,
  style,
}) {
  const toneColors = TONES[tone] ?? TONES.neutral;

  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole={tone === "neutral" ? undefined : "alert"}
      style={[styles.container, compact && styles.compact, style]}
    >
      <View style={[styles.iconCircle, { backgroundColor: toneColors.background }]}>
        <Icon color={toneColors.color} name={iconName} size={24} />
      </View>
      <Text style={styles.title}>{title}</Text>
      {description ? <Text style={styles.description}>{description}</Text> : null}
      {action ? (
        <Button
          buttonStyle={action.buttonStyle ?? BUTTON_STYLES.OUTLINE}
          iconLeft={action.iconLeft}
          label={action.label}
          onPress={action.onPress}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.action}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    minHeight: 260,
    paddingHorizontal: 24,
    paddingVertical: 32,
    alignItems: "center",
    justifyContent: "center",
    gap: 10,
  },
  compact: { minHeight: 0, paddingVertical: 24 },
  iconCircle: {
    width: 52,
    height: 52,
    borderRadius: 26,
    marginBottom: 4,
    alignItems: "center",
    justifyContent: "center",
  },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.input,
    textAlign: "center",
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    maxWidth: 420,
    color: colors.text.secondary,
    textAlign: "center",
  },
  action: { marginTop: 8, minWidth: 180, borderRadius: 10 },
});
