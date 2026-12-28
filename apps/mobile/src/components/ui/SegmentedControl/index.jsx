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
import { SEGMENTED_CONTROL_TONES } from "@/components/ui/SegmentedControl/tones";
import { colors, fontVariants, typography } from "@/theme";

const SETTLE_DURATION = 220;

// Movimento vertical cancela o arrasto, para não disputar com a rolagem da tela.
const HORIZONTAL_ACTIVATION = 6;
const VERTICAL_FAILURE = 10;

const IDLE_LABEL_COLORS = {
  [SEGMENTED_CONTROL_TONES.BRAND]: colors.text.onBrand,
  [SEGMENTED_CONTROL_TONES.LIGHT]: colors.palette.grey[600],
};

/** Fundo escuro da marca, ou claro, como as abas de Minhas tarefas (TAR 36.01). */
export const SEGMENTED_CONTROL_APPEARANCES = Object.freeze({ BRAND: "brand", SOFT: "soft" });

/** Rótulo cuja cor vai da marca à do rótulo em repouso conforme o marcador se afasta. */
function SegmentLabel({ idleColor, index, isSelected, isSoft, label, position }) {
  const colorStyle = useAnimatedStyle(() => {
    const distance = Math.min(Math.abs(position.get() - index), 1);

    return {
      color: interpolateColor(
        distance,
        [0, 1],
        [colors.brand.primary, idleColor],
      ),
    };
  });

  return (
    <Animated.Text
      numberOfLines={1}
      style={[styles.label, isSoft && !isSelected && styles.softLabel, colorStyle]}
    >
      {label}
    </Animated.Text>
  );
}

/**
 * Alternância entre duas ou três opções curtas. Troca por toque ou arrastando o
 * marcador; para listas maiores, use `SelectField`.
 *
 * Controlado: o marcador sempre volta para onde `value` estiver.
 *
 * @param {"brand" | "light"} [tone] `SEGMENTED_CONTROL_TONES`.
 * @param {"brand" | "soft"} [appearance] `SEGMENTED_CONTROL_APPEARANCES`.
 * @param {boolean} [disabled] não troca; a aparência fica com quem usa, em `style`.
 */
export default function SegmentedControl({
  options = [],
  value,
  onChange,
  accessibilityLabel,
  appearance = SEGMENTED_CONTROL_APPEARANCES.BRAND,
  tone = SEGMENTED_CONTROL_TONES.BRAND,
  disabled = false,
  style,
}) {
  const isSoft = appearance === SEGMENTED_CONTROL_APPEARANCES.SOFT;
  const isLight = tone === SEGMENTED_CONTROL_TONES.LIGHT;
  const count = options.length;
  const selectedIndex = Math.max(
    options.findIndex((option) => option.value === value),
    0,
  );
  const reduceMotion = useReducedMotion();
  // Em opções, não em pontos: independe da largura, medida só após o layout.
  const position = useSharedValue(selectedIndex);
  const segmentWidth = useSharedValue(0);
  const dragStart = useSharedValue(0);
  const isDraggingThumb = useSharedValue(false);

  useEffect(() => {
    position.set(
      reduceMotion
        ? selectedIndex
        : withTiming(selectedIndex, { duration: SETTLE_DURATION }),
    );
  }, [position, reduceMotion, selectedIndex]);

  function commitIndex(index) {
    const option = options[index];

    if (option && option.value !== value && !disabled) {
      onChange?.(option.value);
      return;
    }

    // Soltou na mesma opção: o efeito não roda, então o marcador volta aqui.
    position.set(
      reduceMotion ? selectedIndex : withTiming(selectedIndex, { duration: SETTLE_DURATION }),
    );
  }

  const pan = Gesture.Pan()
    .enabled(!disabled)
    .activeOffsetX([-HORIZONTAL_ACTIVATION, HORIZONTAL_ACTIVATION])
    .failOffsetY([-VERTICAL_FAILURE, VERTICAL_FAILURE])
    .onBegin((event) => {
      // Só arrasta quem começou em cima do marcador.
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
    .enabled(!disabled)
    .maxDistance(10)
    .onEnd((event, success) => {
      if (!success) return;

      scheduleOnRN(commitIndex, segmentIndexAt(event.x, segmentWidth.get(), count));
    });

  const thumbStyle = useAnimatedStyle(() => {
    const width = segmentWidth.get();

    return {
      opacity: width > 0 ? 1 : 0,
      width,
      transform: [{ translateX: position.get() * width }],
    };
  });

  return (
    <View
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="tablist"
      style={[styles.container, isLight && styles.containerLight, isSoft && styles.softContainer, style]}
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
          <Animated.View
            pointerEvents="none"
            style={[styles.thumb, isLight && styles.thumbLight, isSoft && styles.softThumb, thumbStyle]}
          />

          {options.map((option, index) => (
            // O toque é tratado pelo gesto; aqui fica só a acessibilidade.
            <View
              accessibilityActions={[{ name: "activate" }]}
              accessibilityLabel={option.label}
              accessibilityRole="tab"
              accessibilityState={{ disabled, selected: index === selectedIndex }}
              accessible
              key={String(option.value)}
              onAccessibilityAction={() => commitIndex(index)}
              style={[styles.segment, isSoft && styles.softSegment]}
            >
              <SegmentLabel
                idleColor={IDLE_LABEL_COLORS[isSoft ? SEGMENTED_CONTROL_TONES.LIGHT : tone]}
                index={index}
                isSelected={index === selectedIndex}
                isSoft={isSoft}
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
  containerLight: { borderRadius: 12, backgroundColor: colors.surface.tint },
  track: { flexDirection: "row" },
  thumb: {
    position: "absolute",
    top: 0,
    bottom: 0,
    left: 0,
    borderRadius: 20,
    backgroundColor: colors.surface.default,
  },
  thumbLight: { borderRadius: 8 },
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
  softContainer: { borderRadius: 12, backgroundColor: colors.surface.tintStrong },
  softThumb: { borderRadius: 10 },
  softSegment: { minHeight: 44, paddingHorizontal: 4 },
  softLabel: { ...fontVariants.inter.medium },
});
