import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

export const ALERT_TONES = Object.freeze({
  INFO: "info",
  SUCCESS: "success",
  WARNING: "warning",
  DANGER: "danger",
});

const TONE_STYLES = {
  info: {
    background: colors.status.infoBackground,
    border: colors.status.infoBorder,
    icon: "alert-circle",
    iconColor: colors.brand.primary,
  },
  success: {
    background: colors.status.successBackground,
    border: colors.status.successText,
    icon: "check-circle",
    iconColor: colors.status.successText,
  },
  warning: {
    background: colors.status.warningBackground,
    border: colors.status.warningText,
    icon: "alert-circle",
    iconColor: colors.status.warningText,
  },
  danger: {
    background: colors.status.dangerBackground,
    border: colors.status.dangerBorder,
    icon: "alert-circle",
    iconColor: colors.status.danger,
  },
};

/**
 * Aviso dentro da tela: título curto e, se precisar, uma frase de apoio.
 *
 * O tom vem com ícone e borda, além da cor, para não depender só dela. Avisos
 * de sucesso e de erro são anunciados pelo leitor de tela assim que aparecem.
 *
 * @param {{ label: string, onPress: () => void }} [action] link abaixo da
 *   frase, como o "Tentar novamente" do PROP 09.27.
 * @param {string} [icon] troca o ícone do tom, para telas cujo frame usa outro.
 * @param {object} [titleStyle] acrescentado ao estilo do título.
 * @param {object} [descriptionStyle] acrescentado ao estilo da frase de apoio.
 */
export default function InlineAlert({
  tone = ALERT_TONES.INFO,
  title,
  description,
  action,
  icon,
  titleStyle,
  descriptionStyle,
  style,
}) {
  const toneStyle = TONE_STYLES[tone] ?? TONE_STYLES.info;
  const announces = tone !== ALERT_TONES.INFO;

  return (
    <View
      accessibilityLiveRegion={announces ? "polite" : undefined}
      accessibilityRole={announces ? "alert" : undefined}
      style={[
        styles.container,
        { backgroundColor: toneStyle.background, borderColor: toneStyle.border },
        style,
      ]}
    >
      <Icon color={toneStyle.iconColor} name={icon ?? toneStyle.icon} size={20} />
      <View style={styles.texts}>
        <Text style={[styles.title, titleStyle]}>{title}</Text>
        {description ? <Text style={[styles.description, descriptionStyle]}>{description}</Text> : null}
        {action ? (
          <Pressable accessibilityRole="button" hitSlop={10} onPress={action.onPress} style={styles.action}>
            <Text style={styles.actionText}>{action.label}</Text>
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    padding: 12,
    borderWidth: 1,
    borderRadius: 8,
  },
  texts: { flex: 1, gap: 2 },
  title: {
    ...typography.p,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  description: {
    ...typography.small,
    ...fontVariants.inter.regular,
    fontSize: 13,
    color: colors.text.secondary,
  },
  action: { alignSelf: "flex-start", marginTop: 4 },
  actionText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
});
