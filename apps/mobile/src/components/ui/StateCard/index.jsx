import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

export const STATE_CARD_TONES = Object.freeze({
  BRAND: "brand",
  NEUTRAL: "neutral",
  WARNING: "warning",
});

const TONES = {
  [STATE_CARD_TONES.BRAND]: {
    circle: colors.palette.primary[50],
    icon: colors.brand.primary,
  },
  // Círculo cinza dos estados das telas de pasta (ARQ 02.03, 02.05, 02.07, 02.35 e 02.41).
  [STATE_CARD_TONES.NEUTRAL]: {
    circle: colors.palette.grey[100],
    icon: colors.palette.grey[600],
  },
  [STATE_CARD_TONES.WARNING]: {
    circle: colors.palette.yellow[50],
    icon: colors.palette.yellow[800],
  },
};

/**
 * Estado de uma lista que não tem itens para mostrar: vazio, nenhum resultado,
 * erro de carregamento ou sem permissão (PROP 01.2, 01.3, 01.4 e 01.6, e os
 * mesmos estados de setores e cargos).
 *
 * @param {string} icon nome do `Icon`.
 * @param {"brand" | "neutral" | "warning"} [tone] `STATE_CARD_TONES`.
 * @param {{ label: string, onPress: () => void, primary?: boolean }} [action]
 *   botão do cartão; contorno por padrão, preenchido com `primary`.
 * @param {{ label: string, onPress: () => void }} [secondaryAction] segundo botão,
 *   de contorno, abaixo do primeiro; com ele, os dois ocupam a largura do cartão
 *   (ARQ 02.03, 02.35 e 02.41).
 */
export default function StateCard({
  icon,
  tone = STATE_CARD_TONES.BRAND,
  title,
  description,
  action,
  secondaryAction,
  style,
}) {
  const config = TONES[tone] ?? TONES[STATE_CARD_TONES.BRAND];

  return (
    <View accessibilityLiveRegion="polite" style={[styles.card, style]}>
      <View style={[styles.circle, { backgroundColor: config.circle }]}>
        <Icon color={config.icon} name={icon} size={28} />
      </View>
      <Text accessibilityRole="header" style={styles.title}>
        {title}
      </Text>
      {description ? <Text style={styles.description}>{description}</Text> : null}
      {action ? (
        <Button
          buttonStyle={action.primary ? BUTTON_STYLES.PRIMARY : BUTTON_STYLES.OUTLINE}
          label={action.label}
          onPress={action.onPress}
          size={BUTTON_SIZES.LARGE}
          style={[styles.action, secondaryAction && styles.actionWide, !action.primary && styles.actionOutline]}
          textStyle={styles.actionText}
        />
      ) : null}
      {secondaryAction ? (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label={secondaryAction.label}
          onPress={secondaryAction.onPress}
          size={BUTTON_SIZES.LARGE}
          style={[styles.action, action && styles.actionWide, styles.actionOutline]}
          textStyle={styles.actionText}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    paddingVertical: 40,
    paddingHorizontal: 24,
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  circle: {
    width: 64,
    height: 64,
    borderRadius: 32,
    alignItems: "center",
    justifyContent: "center",
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 18,
    lineHeight: 22,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 18,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  action: { alignSelf: "center", paddingHorizontal: 24, borderRadius: 10 },
  actionWide: { alignSelf: "stretch" },
  actionOutline: { backgroundColor: colors.surface.default },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
});
