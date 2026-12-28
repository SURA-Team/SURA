import { Pressable, StyleSheet, Text, View } from "react-native";
import {
  REGISTRATION_ESTIMATE,
  REGISTRATION_STEPS,
  formatRegistrationStep,
} from "@/features/first-access/registration-form-model";
import { colors, fontVariants } from "@/theme";

/**
 * Barra de etapas do autocadastro (USR 17.01 a 17.19): "Etapa X de 4" à
 * esquerda, o tempo à direita e um segmento por etapa, preenchido até a atual,
 * com o nome embaixo. As etapas já alcançadas são tocáveis, para voltar a elas.
 *
 * @param {number} currentStep índice da etapa atual.
 * @param {number} furthestStep etapa mais avançada já alcançada.
 * @param {(index: number) => void} onStepPress toque numa etapa liberada.
 */
export default function RegistrationProgress({ currentStep, furthestStep, onStepPress }) {
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.step}>{formatRegistrationStep(currentStep)}</Text>
        <Text style={styles.estimate}>{REGISTRATION_ESTIMATE}</Text>
      </View>

      <View accessibilityRole="tablist" style={styles.segments}>
        {REGISTRATION_STEPS.map((step, index) => {
          const isCurrent = index === currentStep;
          const isEnabled = index <= furthestStep;

          return (
            <Pressable
              accessibilityLabel={`Etapa ${index + 1} de ${REGISTRATION_STEPS.length}: ${step.label}`}
              accessibilityRole="tab"
              accessibilityState={{ disabled: !isEnabled, selected: isCurrent }}
              disabled={!isEnabled}
              hitSlop={6}
              key={step.key}
              onPress={() => onStepPress(index)}
              style={styles.segment}
            >
              <View style={[styles.bar, index <= currentStep && styles.barFilled]} />
              {/* Com a letra grande do sistema, o nome encolhe para caber na coluna. */}
              <Text
                adjustsFontSizeToFit
                minimumFontScale={0.6}
                numberOfLines={1}
                style={[
                  styles.label,
                  index < currentStep && styles.labelDone,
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
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  step: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 18,
    color: colors.brand.deep,
  },
  estimate: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 18,
    color: colors.text.secondary,
  },
  segments: { flexDirection: "row", gap: 8 },
  segment: { flex: 1, gap: 8 },
  bar: { height: 5, borderRadius: 3, backgroundColor: colors.frames.stepTrack },
  barFilled: { backgroundColor: colors.brand.primary },
  label: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 18,
    color: colors.palette.grey[500],
  },
  labelDone: { color: colors.text.secondary },
  labelCurrent: { ...fontVariants.inter.semiBold, color: colors.brand.primary },
});
