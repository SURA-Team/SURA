import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

const TONES = Object.freeze({
  neutral: { background: colors.palette.grey[100], color: colors.palette.grey[500] },
  // Cadeado escuro do "sem acesso" (ARQ 01.28).
  strong: { background: colors.palette.grey[100], color: colors.palette.grey[900] },
  warning: {
    background: colors.wireframe.warningNoticeSurface,
    color: colors.palette.yellow[700],
  },
});

/**
 * Cartão de estado da pré-visualização (ARQ 01.25 e 01.27 a 01.31): formato sem
 * prévia, em verificação, sem permissão, acesso expirado, indisponível e erro.
 *
 * @param {"neutral" | "strong" | "warning"} [tone]
 * @param {{ label: string, onPress: () => void }} [action] botão do estado, como
 *   "Tentar novamente".
 */
export default function FileStateMessage({ iconName, tone = "neutral", title, description, action }) {
  const toneColors = TONES[tone] ?? TONES.neutral;

  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole={tone === "warning" ? "alert" : undefined}
      style={styles.card}
    >
      <View style={[styles.circle, { backgroundColor: toneColors.background }]}>
        <Icon color={toneColors.color} name={iconName} size={32} />
      </View>
      <Text style={styles.title}>{title}</Text>
      <Text style={styles.description}>{description}</Text>
      {action ? (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label={action.label}
          onPress={action.onPress}
          size={BUTTON_SIZES.LARGE}
          style={styles.action}
          textStyle={styles.actionText}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    paddingHorizontal: 24,
    paddingVertical: 32,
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
    lineHeight: 26,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  action: {
    alignSelf: "center",
    paddingHorizontal: 28,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
});
