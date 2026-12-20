import { Fragment, useEffect, useState } from "react";
import { Animated, Easing, Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import useReducedMotion from "@/hooks/useReducedMotion";
import { colors, fontVariants, typography } from "@/theme";

const STEP_TRANSITION_MS = 320;

// `NODES` (padrão): círculos numerados ligados por uma linha. `BARS`: uma barra
// por etapa, roxa até a atual, com o rótulo embaixo, alinhado à esquerda, como
// nos frames de cargo (CARG 07.14 e 07.17).
export const STEPPER_VARIANTS = Object.freeze({
  NODES: "nodes",
  BARS: "bars",
});

/**
 * Barra de progresso de um fluxo em etapas, com os nós clicáveis.
 *
 * Uma única `Animated.Value` guarda a etapa atual em ponto flutuante e todo o
 * resto é derivado dela por interpolação. Assim avançar e voltar percorrem o
 * mesmo caminho — só muda o sentido — e nenhum estado precisa ser mantido em
 * sincronia com `currentStep`.
 *
 * O componente não guarda a etapa atual: quem o usa continua dono dela e decide,
 * em `onStepPress`, se o salto é permitido.
 *
 * @param {{ key: string, label: string }[]} steps etapas, na ordem de exibição.
 * @param {number} currentStep índice da etapa atual.
 * @param {number} [furthestStep] etapa mais avançada já alcançada. Os nós até a
 *   seguinte ficam clicáveis; o resto fica desabilitado. Padrão: `currentStep`.
 * @param {(index: number) => void} [onStepPress] toque em um nó liberado.
 * @param {"nodes" | "bars"} [variant] `STEPPER_VARIANTS`.
 */
export default function Stepper({
  steps,
  currentStep,
  furthestStep = currentStep,
  onStepPress,
  variant = STEPPER_VARIANTS.NODES,
  style,
}) {
  if (variant === STEPPER_VARIANTS.BARS) {
    return (
      <StepperBars
        currentStep={currentStep}
        furthestStep={furthestStep}
        onStepPress={onStepPress}
        steps={steps}
        style={style}
      />
    );
  }

  return (
    <StepperNodes
      currentStep={currentStep}
      furthestStep={furthestStep}
      onStepPress={onStepPress}
      steps={steps}
      style={style}
    />
  );
}

/** Barras do CARG 07.14: sem animação, a cor acompanha a etapa atual. */
function StepperBars({ steps, currentStep, furthestStep, onStepPress, style }) {
  return (
    <View accessibilityRole="tablist" style={[styles.bars, style]}>
      {steps.map((step, index) => {
        const isCurrent = index === currentStep;
        const isEnabled = index <= furthestStep + 1;

        return (
          <Pressable
            accessibilityLabel={`Etapa ${index + 1} de ${steps.length}: ${step.label}`}
            accessibilityRole="tab"
            accessibilityState={{ disabled: !isEnabled, selected: isCurrent }}
            disabled={!isEnabled}
            hitSlop={{ top: 8, bottom: 8 }}
            key={step.key}
            onPress={() => onStepPress?.(index)}
            style={({ pressed }) => [styles.barStep, pressed && styles.nodePressed]}
          >
            <View style={[styles.bar, index <= currentStep && styles.barFilled]} />
            <Text
              numberOfLines={1}
              style={[
                styles.barLabel,
                index < currentStep && styles.barLabelDone,
                isCurrent && styles.barLabelCurrent,
              ]}
            >
              {step.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

function StepperNodes({ steps, currentStep, furthestStep, onStepPress, style }) {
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
    <View accessibilityRole="tablist" style={[styles.container, style]}>
      {steps.map((step, index) => (
        <Fragment key={step.key}>
          {index > 0 ? <Connector index={index} progress={progress} /> : null}

          <StepNode
            currentStep={currentStep}
            index={index}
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
      {/* Número e check vão em duas camadas idênticas, as duas fora do fluxo e
          cobrindo o círculo inteiro. Se um deles ficasse no fluxo, os dois
          seriam empilhados e o círculo dividiria a altura entre eles: o número
          subiria e o check desceria, cada um para a sua metade. */}
      <Animated.View style={[styles.circle, { backgroundColor, borderColor }]}>
        <Animated.View style={[styles.circleContent, { opacity: numberOpacity }]}>
          <Animated.Text style={[styles.circleNumber, { color: numberColor }]}>
            {index + 1}
          </Animated.Text>
        </Animated.View>

        <Animated.View
          pointerEvents="none"
          style={[styles.circleContent, { opacity: checkOpacity }]}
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
  // As duas camadas cobrem o mesmo espaço e centralizam do mesmo jeito, então
  // número e check caem exatamente no mesmo ponto e a troca não desloca nada.
  circleContent: {
    position: "absolute",
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
    alignItems: "center",
    justifyContent: "center",
  },
  // Sem o `lineHeight` da escala de `typography` (20px para um texto de 14px):
  // essa folga vira espaço dentro da caixa do texto e tira o dígito do centro.
  // Com a altura natural da fonte e `includeFontPadding` desligado, sobra só o
  // glifo para a camada centralizar.
  circleNumber: {
    ...fontVariants.inter.bold,
    fontSize: 14,
    includeFontPadding: false,
    textAlign: "center",
  },
  // O peso da fonte não é interpolável, então acompanha o estado discreto.
  // `minWidth` além de `width`: em telas estreitas o nó fica mais estreito que
  // o rótulo, e na web o texto encolheria até ele, cortando "Endereço".
  label: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    width: 72,
    minWidth: 72,
    fontSize: 11,
    textAlign: "center",
  },
  labelCurrent: { ...fontVariants.inter.bold },
  labelPending: { ...fontVariants.inter.medium },
  bars: { flexDirection: "row", gap: 8 },
  // CARG 07.14 e 07.17: barras de 5 com raio 3 e o nome 8 abaixo; a etapa
  // seguinte em #6D717F, a concluída em #4D5461 e a atual em roxo.
  barStep: { flex: 1, gap: 8 },
  bar: {
    height: 5,
    borderRadius: 3,
    backgroundColor: colors.frames.stepTrack,
  },
  barFilled: { backgroundColor: colors.brand.primary },
  barLabel: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 18,
    color: colors.palette.grey[500],
  },
  barLabelDone: { color: colors.palette.grey[600] },
  barLabelCurrent: { ...fontVariants.inter.semiBold, color: colors.brand.primary },
});
