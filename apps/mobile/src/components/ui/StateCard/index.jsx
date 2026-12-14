import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

export const STATE_CARD_TONES = Object.freeze({
  BRAND: "brand",
  WARNING: "warning",
  // Vazio e erro de Minhas tarefas (TAR 36.06 a 36.08).
  NEUTRAL: "neutral",
  ATTENTION: "attention",
});

const TONES = {
  [STATE_CARD_TONES.BRAND]: {
    circle: colors.palette.primary[50],
    icon: colors.brand.primary,
  },
  [STATE_CARD_TONES.WARNING]: {
    circle: colors.palette.yellow[50],
    icon: colors.palette.yellow[800],
  },
  [STATE_CARD_TONES.NEUTRAL]: {
    circle: colors.palette.grey[100],
    icon: colors.palette.grey[500],
  },
  [STATE_CARD_TONES.ATTENTION]: {
    circle: colors.tasks.returnedBackground,
    icon: colors.tasks.attentionIcon,
  },
};

/**
 * Estado de uma lista que não tem itens para mostrar: vazio, nenhum resultado,
 * erro de carregamento ou sem permissão (PROP 01.2, 01.3, 01.4 e 01.6, e os
 * mesmos estados de setores e cargos).
 *
 * @param {string} icon nome do `Icon`.
 * @param {"brand" | "warning" | "neutral" | "attention"} [tone] `STATE_CARD_TONES`.
 * @param {number} [iconSize] tamanho do ícone dentro do círculo.
 * @param {{ label: string, onPress: () => void, primary?: boolean, disabled?: boolean,
 *   style?: object, textStyle?: object }} [action] botão único do cartão; contorno
 *   por padrão, preenchido com `primary`.
 */
export default function StateCard({
  icon,
  iconSize = 28,
  tone = STATE_CARD_TONES.BRAND,
  title,
  description,
  action,
  style,
}) {
  const config = TONES[tone] ?? TONES[STATE_CARD_TONES.BRAND];

  return (
    <View accessibilityLiveRegion="polite" style={[styles.card, style]}>
      <View style={[styles.circle, { backgroundColor: config.circle }]}>
        <Icon color={config.icon} name={icon} size={iconSize} />
      </View>
      <Text accessibilityRole="header" style={styles.title}>
        {title}
      </Text>
      {description ? <Text style={styles.description}>{description}</Text> : null}
      {action ? (
        <Button
          buttonStyle={action.primary ? BUTTON_STYLES.PRIMARY : BUTTON_STYLES.OUTLINE}
          disabled={action.disabled}
          label={action.label}
          onPress={action.onPress}
          size={BUTTON_SIZES.LARGE}
          style={[styles.action, !action.primary && styles.actionOutline, action.style]}
          textStyle={[styles.actionText, action.textStyle]}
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
  actionOutline: { backgroundColor: colors.surface.default },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
});
