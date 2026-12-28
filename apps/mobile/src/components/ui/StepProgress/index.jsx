import { Pressable, StyleSheet, Text, View } from "react-native";
import { colors, fontVariants } from "@/theme";

/**
 * Indicador de etapas em barras: "Etapa X de N" à esquerda, o tempo estimado à
 * direita, uma barra por etapa e o nome de cada uma abaixo dela, mais claro nas
 * que ainda não chegaram (frames PROP 05.02 a 05.52, ARQ 01.01 e SET 06.22;
 * SPEC-005, FR-026).
 *
 * Quem usa continua dono da etapa atual. Os nomes até a etapa seguinte à mais
 * avançada já alcançada são tocáveis, e `onStepPress` decide se o salto vale.
 *
 * @param {{ key: string, label: string }[]} steps etapas, na ordem.
 * @param {number} currentStep índice da etapa atual.
 * @param {number} [furthestStep] etapa mais avançada já alcançada.
 * @param {string} [estimate] tempo estimado, como "cerca de 2 min".
 * @param {(index: number) => void} [onStepPress] toque no nome de uma etapa.
 */
export default function StepProgress({
  steps,
  currentStep,
  furthestStep = currentStep,
  estimate,
  onStepPress,
  style,
}) {
  return (
    <View style={[styles.container, style]}>
      <View style={styles.header}>
        <Text style={styles.position}>{`Etapa ${currentStep + 1} de ${steps.length}`}</Text>
        {estimate ? <Text style={styles.estimate}>{estimate}</Text> : null}
      </View>

      <View accessibilityRole="tablist" style={styles.steps}>
        {steps.map((step, index) => {
          const isDone = index <= currentStep;
          const isCurrent = index === currentStep;
          const isEnabled = index <= furthestStep + 1;

          return (
            <Pressable
              accessibilityLabel={`Etapa ${index + 1}: ${step.label}`}
              accessibilityRole="tab"
              accessibilityState={{ selected: isCurrent, disabled: !isEnabled }}
              disabled={!isEnabled}
              key={step.key}
              onPress={() => onStepPress?.(index)}
              style={styles.step}
            >
              <View style={[styles.bar, isDone && styles.barDone]} />
              <Text
                numberOfLines={1}
                style={[
                  styles.label,
                  isDone && styles.labelDone,
                  isCurrent && styles.labelCurrent,
                ]}
              >
                {step.label}
              </Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 8 },
  header: { flexDirection: "row", justifyContent: "space-between", gap: 8 },
  position: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 18,
    color: colors.brand.deep,
  },
  estimate: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 18,
    color: colors.palette.grey[600],
  },
  steps: { flexDirection: "row", gap: 8 },
  step: { flex: 1, gap: 8 },
  bar: {
    height: 5,
    borderRadius: 3,
    backgroundColor: colors.palette.grey[200],
  },
  barDone: { backgroundColor: colors.brand.primary },
  label: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 18,
    color: colors.palette.grey[500],
  },
  labelDone: { color: colors.palette.grey[600] },
  labelCurrent: { ...fontVariants.inter.semiBold, color: colors.brand.primary },
});
