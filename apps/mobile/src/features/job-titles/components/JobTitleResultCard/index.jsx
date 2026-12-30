import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

export const JOB_TITLE_RESULT_TONES = Object.freeze({
  SUCCESS: "success",
  WARNING: "warning",
});

// Discos do CARG 07.18 (verde) e 07.23 (âmbar).
const TONES = {
  [JOB_TITLE_RESULT_TONES.SUCCESS]: {
    circle: colors.frames.successSurface,
    icon: colors.frames.successIcon,
  },
  [JOB_TITLE_RESULT_TONES.WARNING]: {
    circle: colors.frames.warningSurface,
    icon: colors.frames.warningIcon,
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
 * @param {number} [outlineWidth] borda da segunda ação; o cadastro de setor, que
 *   usa o mesmo cartão, passa a do frame dele (SET 06.25).
 */
export default function JobTitleResultCard({ result, outlineWidth = 2, children }) {
  const tone = TONES[result.tone] ?? TONES[JOB_TITLE_RESULT_TONES.SUCCESS];
  const actions = [
    [result.primaryAction, BUTTON_STYLES.PRIMARY],
    [result.secondaryAction, BUTTON_STYLES.OUTLINE],
    [result.tertiaryAction, BUTTON_STYLES.CLEAR],
  ].filter(([action]) => action);

  return (
    <View accessibilityLiveRegion="polite" style={styles.card}>
      <View style={[styles.circle, { backgroundColor: tone.circle }]}>
        <Icon color={tone.icon} name={result.iconName} size={32} />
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
            style={[
              styles.action,
              buttonStyle === BUTTON_STYLES.OUTLINE && [
                styles.outline,
                { borderWidth: outlineWidth },
              ],
            ]}
            textStyle={styles.actionText}
          />
        ))}
      </View>
    </View>
  );
}

// CARG 07.18 e 07.23: 24 de recuo e 14 entre todos os itens, inclusive os
// botões.
const styles = StyleSheet.create({
  card: {
    padding: 24,
    alignItems: "center",
    gap: 14,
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
    fontSize: 22,
    lineHeight: 32,
    textAlign: "center",
    color: colors.palette.grey[900],
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  actions: { alignSelf: "stretch", gap: 14 },
  action: { borderRadius: 12 },
  outline: { borderColor: colors.brand.primary, backgroundColor: "transparent" },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
});
