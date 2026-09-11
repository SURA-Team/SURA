import { Fragment, useEffect, useState } from "react";
import { Animated, Easing, Pressable, StyleSheet, View } from "react-native";
import Icon from "@/components/ui/Icon";
import useReducedMotion from "@/hooks/useReducedMotion";
import { colors, fontVariants, typography } from "@/theme";

const STEP_TRANSITION_MS = 320;

/**
 * Barra de progresso do cadastro, com os nós clicáveis.
 *
 * Uma única `Animated.Value` guarda a etapa atual em ponto flutuante e todo o
 * resto é derivado dela por interpolação. Assim avançar e voltar percorrem o
 * mesmo caminho — só muda o sentido — e nenhum estado precisa ser mantido em
 * sincronia com `currentStep`.
 */
export default function PropertyFormStepper({
  steps,
  currentStep,
  furthestStep = currentStep,
  onStepPress,
}) {
  const [progress] = useState(() => new Animated.Value(currentStep));
  const prefersReducedMotion = useReducedMotion();

  useEffect(() => {
    Animated.timing(progress, {
      toValue: currentStep,
      duration: prefersReducedMotion ? 0 : STEP_TRANSITION_MS,
      easing: Easing.out(Easing.cubic),
      // Cor e largura não são suportadas pelo driver nativo.
      useNativeDriver: false,
    }).start();
  }, [currentStep, prefersReducedMotion, progress]);

  return (
    <View accessibilityRole="tablist" style={styles.container}>
      {steps.map((step, index) => (
        <Fragment key={step.key}>
          {index > 0 ? <Connector index={index} progress={progress} /> : null}

          <StepNode
            currentStep={currentStep}
            index={index}
            // Só é possível saltar para uma etapa já alcançada ou para a
            // imediatamente seguinte — esta última ainda passa pela validação
            // da etapa atual, como o botão "Próximo".
            isEnabled={index <= furthestStep + 1}
            onPress={() => onStepPress?.(index)}
            progress={progress}
            step={step}
            totalSteps={steps.length}
          />
        </Fragment>
      ))}
    </View>
  );
}

/** Linha entre os nós `index - 1` e `index`, preenchida conforme o avanço. */
function Connector({ index, progress }) {
  const fillWidth = progress.interpolate({
    inputRange: [index - 1, index],
    outputRange: ["0%", "100%"],
    extrapolate: "clamp",
  });

  return (
    <View style={styles.connector}>
      <View style={styles.connectorTrack}>
        <Animated.View style={[styles.connectorFill, { width: fillWidth }]} />
      </View>
    </View>
  );
}

function StepNode({
  currentStep,
  index,
  isEnabled,
  onPress,
  progress,
  step,
  totalSteps,
}) {
  const isCompleted = index < currentStep;
  const isCurrent = index === currentStep;

  // Três estados no mesmo eixo: pendente (antes), atual (no ponto) e concluída
  // (depois). Interpolar sobre `[index - 1, index, index + 1]` faz a troca de
  // cores acontecer junto com o preenchimento da linha.
  const stateRange = { inputRange: [index - 1, index, index + 1], extrapolate: "clamp" };
  const backgroundColor = progress.interpolate({
    ...stateRange,
    outputRange: [colors.surface.default, colors.brand.primary, colors.brand.deep],
  });
  const borderColor = progress.interpolate({
    ...stateRange,
    outputRange: [colors.border.default, colors.brand.primary, colors.brand.deep],
  });
  const labelColor = progress.interpolate({
    ...stateRange,
    outputRange: [colors.text.secondary, colors.brand.deep, colors.brand.deep],
  });
  const numberColor = progress.interpolate({
    inputRange: [index - 1, index],
    outputRange: [colors.text.secondary, colors.text.onBrand],
    extrapolate: "clamp",
  });
  // O número sai e o check entra na metade do caminho, quando o círculo já está
  // escuro o bastante para o traço branco aparecer.
  const numberOpacity = progress.interpolate({
    inputRange: [index, index + 0.5],
    outputRange: [1, 0],
    extrapolate: "clamp",
  });
  const checkOpacity = progress.interpolate({
    inputRange: [index + 0.5, index + 1],
    outputRange: [0, 1],
    extrapolate: "clamp",
  });

  return (
    <Pressable
      accessibilityLabel={`Etapa ${index + 1} de ${totalSteps}: ${step.label}`}
      accessibilityRole="tab"
      accessibilityState={{ disabled: !isEnabled, selected: isCurrent }}
      disabled={!isEnabled}
      hitSlop={6}
      onPress={onPress}
      style={({ pressed }) => [styles.node, pressed && styles.nodePressed]}
    >
      {/* Número e check ocupam a mesma camada centralizada, um por cima do
          outro: assim os dois caem exatamente no meio do círculo e a troca
          entre eles não desloca nada. */}
      <Animated.View style={[styles.circle, { backgroundColor, borderColor }]}>
        <Animated.View style={[styles.circleLayer, { opacity: numberOpacity }]}>
          <Animated.Text style={[styles.circleNumber, { color: numberColor }]}>
            {index + 1}
          </Animated.Text>
        </Animated.View>

        <Animated.View
          pointerEvents="none"
          style={[styles.circleLayer, { opacity: checkOpacity }]}
        >
          <Icon color={colors.text.onBrand} name="check" size={14} />
        </Animated.View>
      </Animated.View>

      <Animated.Text
        numberOfLines={1}
        style={[
          styles.label,
          isCurrent && styles.labelCurrent,
          !isCurrent && !isCompleted && styles.labelPending,
          { color: labelColor },
        ]}
      >
        {step.label}
      </Animated.Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingVertical: 8,
    flexDirection: "row",
    alignItems: "flex-start",
  },
  node: {
    flex: 1,
    alignItems: "center",
    gap: 6,
  },
  nodePressed: {
    opacity: 0.72,
    transform: [{ scale: 0.96 }],
  },
  // Mesma altura do círculo, para que a linha centralizada aqui caia exatamente
  // no meio dos nós vizinhos.
  connector: {
    flex: 1,
    height: 32,
    justifyContent: "center",
  },
  connectorTrack: {
    height: 2,
    backgroundColor: colors.border.default,
  },
  connectorFill: {
    height: 2,
    backgroundColor: colors.brand.deep,
  },
  circle: {
    width: 32,
    height: 32,
    borderRadius: 16,
    borderWidth: 1,
  },
  circleLayer: {
    ...StyleSheet.absoluteFillObject,
    alignItems: "center",
    justifyContent: "center",
  },
  circleNumber: {
    ...typography.p,
    ...fontVariants.inter.bold,
    textAlign: "center",
    // No Android a fonte reserva um espaço extra acima e abaixo do glifo, que
    // empurra o número para baixo dentro do círculo.
    includeFontPadding: false,
    textAlignVertical: "center",
  },
  // O peso da fonte não é interpolável, então acompanha o estado discreto.
  label: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    fontSize: 11,
    textAlign: "center",
  },
  labelCurrent: { ...fontVariants.inter.bold },
  labelPending: { ...fontVariants.inter.medium },
});
