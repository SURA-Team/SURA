import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

export const JOB_TITLE_RESULT_TONES = Object.freeze({
  SUCCESS: "success",
  WARNING: "warning",
});

const TONES = {
  [JOB_TITLE_RESULT_TONES.SUCCESS]: {
    circle: colors.palette.green[50],
    icon: colors.palette.green[700],
  },
  [JOB_TITLE_RESULT_TONES.WARNING]: {
    circle: colors.palette.yellow[50],
    icon: colors.palette.yellow[800],
  },
};

/**
 * Resultado do cadastro de cargo num cartão da própria página, no lugar do
 * formulário (CARG 07.18 e 07.23; resposta da UX/UI de 2026-12-10, que trocou o
 * pop-up pelo cartão): ícone num disco, título, texto, o resumo (`children`) e
 * as ações empilhadas, a primeira preenchida, a segunda com contorno e a
 * terceira só com o texto.
 *
 * @param {{ iconName: string, tone: string, title: string, description: string,
 *   primaryAction: { label: string, onPress: () => void },
 *   secondaryAction?: { label: string, onPress: () => void },
 *   tertiaryAction?: { label: string, onPress: () => void } }} result
 */
export default function JobTitleResultCard({ result, children }) {
  const tone = TONES[result.tone] ?? TONES[JOB_TITLE_RESULT_TONES.SUCCESS];
  const actions = [
    [result.primaryAction, BUTTON_STYLES.PRIMARY],
    [result.secondaryAction, BUTTON_STYLES.OUTLINE],
    [result.tertiaryAction, BUTTON_STYLES.CLEAR],
  ].filter(([action]) => action);

  return (
    <View accessibilityLiveRegion="polite" style={styles.card}>
      <View style={[styles.circle, { backgroundColor: tone.circle }]}>
        <Icon color={tone.icon} name={result.iconName} size={28} />
      </View>
      <Text accessibilityRole="header" style={styles.title}>
        {result.title}
      </Text>
      <Text style={styles.description}>{result.description}</Text>
      {children}
      <View style={styles.actions}>
        {actions.map(([action, buttonStyle]) => (
          <Button
            buttonStyle={buttonStyle}
            key={action.label}
            label={action.label}
            onPress={action.onPress}
            size={BUTTON_SIZES.LARGE}
            style={[styles.action, buttonStyle === BUTTON_STYLES.OUTLINE && styles.outline]}
            textStyle={styles.actionText}
          />
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    paddingVertical: 28,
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
    fontSize: 20,
    lineHeight: 26,
    textAlign: "center",
    color: colors.palette.grey[900],
  },
  description: {
    ...typography.body,
    ...fontVariants.inter.regular,
    textAlign: "center",
    color: colors.palette.grey[600],
  },
  actions: { alignSelf: "stretch", gap: 12, marginTop: 4 },
  action: { borderRadius: 12 },
  outline: { borderColor: colors.brand.primary, backgroundColor: colors.surface.default },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16 },
});
