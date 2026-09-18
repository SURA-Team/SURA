import { useEffect } from "react";
import { StyleSheet, View } from "react-native";
import { Gesture, GestureDetector } from "react-native-gesture-handler";
import Animated, {
  interpolateColor,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withTiming,
} from "react-native-reanimated";
import { scheduleOnRN } from "react-native-worklets";
import {
  dragSegmentPosition,
  resolveSegmentIndex,
  segmentIndexAt,
} from "@/components/ui/SegmentedControl/segment-position";
import { colors, fontVariants, typography } from "@/theme";

const SETTLE_DURATION = 220;

// O arrasto só começa depois de andar isso na horizontal, e desiste se andar
// isso na vertical antes: rolar a tela continua sendo o gesto principal.
const HORIZONTAL_ACTIVATION = 6;
const VERTICAL_FAILURE = 10;

/**
 * Rótulo de uma opção. A cor acompanha o marcador quadro a quadro: é a da
 * marca com ele em cima e clareia até o branco conforme ele se afasta, então
 * durante o arrasto as duas cores trocam juntas, no meio do caminho.
 */
function SegmentLabel({ index, label, position }) {
  const colorStyle = useAnimatedStyle(() => {
    const distance = Math.min(Math.abs(position.get() - index), 1);

    return {
      color: interpolateColor(
        distance,
        [0, 1],
        [colors.brand.primary, colors.text.onBrand],
      ),
    };
  });

  return (
    <Animated.Text numberOfLines={1} style={[styles.label, colorStyle]}>
      {label}
    </Animated.Text>
  );
}

/**
 * Alternância entre poucas visões do mesmo conteúdo — "Propriedades" e
 * "Colaboradores" de um gráfico, por exemplo.
 *
 * Troca-se tocando na opção ou arrastando o marcador branco até ela. Soltar no
 * meio do caminho leva à opção mais próxima; um peteleco na direção de uma
 * opção basta para escolhê-la.
 *
 * Serve a duas ou três opções curtas que cabem numa linha. Para mais que isso,
 * ou para rótulos longos, use `SelectField`.
 *
 * O valor é controlado: `onChange` só avisa, e o marcador vai para onde
 * `value` mandar.
 *
 * @param {{ label: string, value: unknown }[]} options opções, na ordem.
 * @param {unknown} value opção selecionada.
 * @param {(value: unknown) => void} onChange chamado com a opção escolhida.
 * @param {string} [accessibilityLabel] nome do grupo para leitores de tela.
 */
export default function SegmentedControl({
  options = [],
  value,
  onChange,
  accessibilityLabel,
  style,
}) {
  const count = options.length;
  const selectedIndex = Math.max(
    options.findIndex((option) => option.value === value),
    0,
  );
  const reduceMotion = useReducedMotion();
  // Posição do marcador em opções (0 é a primeira), e não em pontos: assim ela
  // não depende da largura, que só é conhecida depois do primeiro layout.
  const position = useSharedValue(selectedIndex);
  const segmentWidth = useSharedValue(0);
  const dragStart = useSharedValue(0);
  const isDraggingThumb = useSharedValue(false);

  // Segue o valor controlado: um toque, um arrasto ou uma troca feita por fora
  // terminam com o marcador sobre a opção selecionada.
  useEffect(() => {
    position.set(
      reduceMotion
        ? selectedIndex
        : withTiming(selectedIndex, { duration: SETTLE_DURATION }),
    );
  }, [position, reduceMotion, selectedIndex]);

  function commitIndex(index) {
    const option = options[index];

    if (option && option.value !== value) {
      onChange?.(option.value);
      return;
    }

    // Nada mudou (soltou na mesma opção): o efeito acima não roda, então o
    // marcador volta ao lugar por aqui.
    position.set(
      reduceMotion ? selectedIndex : withTiming(selectedIndex, { duration: SETTLE_DURATION }),
    );
  }

  const pan = Gesture.Pan()
    .activeOffsetX([-HORIZONTAL_ACTIVATION, HORIZONTAL_ACTIVATION])
    .failOffsetY([-VERTICAL_FAILURE, VERTICAL_FAILURE])
    .onBegin((event) => {
      // Só o marcador se arrasta: começar o gesto fora dele não o move, e o
      // toque segue valendo como escolha da opção.
      const width = segmentWidth.get();
      const thumbStart = position.get() * width;

      isDraggingThumb.set(
        width > 0 && event.x >= thumbStart && event.x <= thumbStart + width,
      );
      dragStart.set(position.get());
    })
    .onUpdate((event) => {
      if (!isDraggingThumb.get()) return;

      position.set(
        dragSegmentPosition(
          dragStart.get(),
          event.translationX,
          segmentWidth.get(),
          count,
        ),
      );
    })
    .onEnd((event) => {
      if (!isDraggingThumb.get()) return;

      const index = resolveSegmentIndex(
        position.get(),
        event.velocityX,
        segmentWidth.get(),
        count,
      );

      position.set(withTiming(index, { duration: SETTLE_DURATION }));
      scheduleOnRN(commitIndex, index);
    })
    .onFinalize(() => {
      isDraggingThumb.set(false);
    });

  const tap = Gesture.Tap()
    .maxDistance(10)
    .onEnd((event, success) => {
      if (!success) return;

      scheduleOnRN(commitIndex, segmentIndexAt(event.x, segmentWidth.get(), count));
    });

  const thumbStyle = useAnimatedStyle(() => {
    const width = segmentWidth.get();

    return {
      // Escondido até a medida chegar, para não piscar com largura zero.
      opacity: width > 0 ? 1 : 0,
      width,
      transform: [{ translateX: position.get() * width }],
    };
  });

  return (
    <View
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="tablist"
      style={[styles.container, style]}
    >
      <GestureDetector gesture={Gesture.Race(pan, tap)}>
        <View
          onLayout={(event) =>
            segmentWidth.set(
              count > 0 ? event.nativeEvent.layout.width / count : 0,
            )
          }
          style={styles.track}
        >
          <Animated.View pointerEvents="none" style={[styles.thumb, thumbStyle]} />

          {options.map((option, index) => (
            // Os toques são do gesto acima; cada opção guarda só o que o leitor
            // de tela precisa para anunciá-la e ativá-la.
            <View
              accessibilityActions={[{ name: "activate" }]}
              accessibilityLabel={option.label}
              accessibilityRole="tab"
              accessibilityState={{ selected: index === selectedIndex }}
              accessible
              key={String(option.value)}
              onAccessibilityAction={() => commitIndex(index)}
              style={styles.segment}
            >
              <SegmentLabel
                index={index}
                label={option.label}
                position={position}
              />
            </View>
          ))}
        </View>
      </GestureDetector>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 4,
    borderRadius: 24,
    backgroundColor: colors.brand.deep,
  },
  track: { flexDirection: "row" },
  thumb: {
    position: "absolute",
    top: 0,
    bottom: 0,
    left: 0,
    borderRadius: 20,
    backgroundColor: colors.surface.default,
  },
  segment: {
    flex: 1,
    minHeight: 38,
    paddingHorizontal: 12,
    alignItems: "center",
    justifyContent: "center",
  },
  label: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
  },
});
