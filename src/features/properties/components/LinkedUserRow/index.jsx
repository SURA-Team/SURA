import { memo, useEffect } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { Gesture, GestureDetector } from "react-native-gesture-handler";
import Animated, {
  interpolate,
  interpolateColor,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withTiming,
} from "react-native-reanimated";
import { scheduleOnRN } from "react-native-worklets";
import Icon from "@/components/ui/Icon";
import {
  SWIPE_ACTION,
  resolveSwipeAction,
  swipeProgress,
} from "@/features/properties/linked-user-swipe";
import { colors, fontVariants, typography } from "@/theme";

// O arrasto só começa depois de andar isso na horizontal, e desiste se andar
// isso na vertical antes: rolar a lista continua sendo o gesto principal.
const HORIZONTAL_ACTIVATION = 12;
const VERTICAL_FAILURE = 10;

const SETTLE_DURATION = 200;

// Cor do fundo antes de o arrasto chegar ao limite. A cor da ação só aparece
// inteira quando soltar já dispara — é o aviso de "pode soltar".
const IDLE_BACKGROUND = colors.icon.faint;

function initialsOf(name = "") {
  const parts = name.trim().split(/\s+/);

  return `${parts[0]?.[0] ?? ""}${parts.length > 1 ? parts.at(-1)[0] : ""}`.toUpperCase();
}

function avatarColorOf(id = "") {
  const sum = [...id].reduce((total, char) => total + char.charCodeAt(0), 0);

  return colors.avatarPalette[sum % colors.avatarPalette.length];
}

/** Onde o card fica para cada estado: fora da tela enquanto a ação está aberta. */
function restingOffsetFor(action, width) {
  "worklet";

  if (action === SWIPE_ACTION.INACTIVATE) return -width;
  if (action === SWIPE_ACTION.MOVE) return width;
  return 0;
}

/**
 * Colaborador vinculado: toque seleciona, arrasto age sobre ele sozinho.
 *
 * Como no Gmail, arrastar revela por baixo do card a ação da direção — para a
 * esquerda, inativar (vermelho); para a direita, mover (cor da marca). Soltando
 * depois do limite o card sai de vez e deixa o fundo com o ícone no lugar dele
 * enquanto o modal da ação está aberto; se o modal for cancelado, o card volta.
 *
 * A linha inteira é o alvo do toque: uma caixinha de 20 px sozinha seria difícil
 * de acertar numa lista longa. Quem usa leitor de tela, e não arrasta, encontra
 * as mesmas ações em `accessibilityActions`.
 *
 * @param {(userId: string, action: string) => boolean} [onSwipeAction] pede a
 *   ação. Deve devolver `false` quando não puder abri-la, e o card volta.
 * @param {string|null} [swipedAction] ação aberta por arrasto para esta linha.
 *   Enquanto houver, o card fica fora do lugar.
 */
function LinkedUserRow({ user, selected, onToggle, onSwipeAction, swipedAction }) {
  const translateX = useSharedValue(0);
  const rowWidth = useSharedValue(0);
  const reduceMotion = useReducedMotion();

  // Segue a tela: o card sai quando o modal da ação abre e volta quando fecha.
  useEffect(() => {
    const target = restingOffsetFor(swipedAction, rowWidth.get());

    translateX.set(
      reduceMotion ? target : withTiming(target, { duration: SETTLE_DURATION }),
    );
  }, [reduceMotion, rowWidth, swipedAction, translateX]);

  function requestAction(action) {
    const isOpened = onSwipeAction?.(user.id, action) ?? false;

    if (!isOpened) {
      translateX.set(withTiming(0, { duration: SETTLE_DURATION }));
    }
  }

  const pan = Gesture.Pan()
    .enabled(Boolean(onSwipeAction))
    .activeOffsetX([-HORIZONTAL_ACTIVATION, HORIZONTAL_ACTIVATION])
    .failOffsetY([-VERTICAL_FAILURE, VERTICAL_FAILURE])
    .onUpdate((event) => {
      translateX.set(event.translationX);
    })
    .onEnd((event) => {
      const width = rowWidth.get();
      const action = resolveSwipeAction(
        event.translationX,
        event.velocityX,
        width,
      );

      translateX.set(
        withTiming(restingOffsetFor(action, width), {
          duration: SETTLE_DURATION,
        }),
      );

      if (action) scheduleOnRN(requestAction, action);
    });

  const cardStyle = useAnimatedStyle(() => ({
    transform: [{ translateX: translateX.get() }],
  }));

  const backgroundStyle = useAnimatedStyle(() => {
    const offset = translateX.get();
    const actionColor =
      offset < 0 ? colors.status.danger : colors.brand.primary;

    return {
      // Parado, o fundo some: o card pressionado fica translúcido e não pode
      // deixar a cor da ação aparecer por trás.
      opacity: offset === 0 ? 0 : 1,
      backgroundColor: interpolateColor(
        swipeProgress(offset, rowWidth.get()),
        [0, 1],
        [IDLE_BACKGROUND, actionColor],
      ),
    };
  });

  // Cada ícone só aparece do lado que o card descobre, e cresce até o limite.
  const moveIconStyle = useAnimatedStyle(() => {
    const offset = translateX.get();
    const progress = offset > 0 ? swipeProgress(offset, rowWidth.get()) : 0;

    return {
      opacity: progress,
      transform: [{ scale: interpolate(progress, [0, 1], [0.6, 1]) }],
    };
  });

  const inactivateIconStyle = useAnimatedStyle(() => {
    const offset = translateX.get();
    const progress = offset < 0 ? swipeProgress(offset, rowWidth.get()) : 0;

    return {
      opacity: progress,
      transform: [{ scale: interpolate(progress, [0, 1], [0.6, 1]) }],
    };
  });

  return (
    <View
      onLayout={(event) => rowWidth.set(event.nativeEvent.layout.width)}
      style={styles.container}
    >
      <Animated.View
        importantForAccessibility="no-hide-descendants"
        accessibilityElementsHidden
        style={[StyleSheet.absoluteFill, styles.actionBackground, backgroundStyle]}
      >
        <Animated.View style={[styles.actionIcon, moveIconStyle]}>
          <Icon color={colors.text.onBrand} name="transfer" size={24} />
        </Animated.View>
        <Animated.View style={[styles.actionIcon, inactivateIconStyle]}>
          <Icon color={colors.text.onBrand} name="minus-circle" size={24} />
        </Animated.View>
      </Animated.View>

      <GestureDetector gesture={pan}>
        <Animated.View style={cardStyle}>
          <Pressable
            accessibilityActions={
              onSwipeAction
                ? [
                    { name: SWIPE_ACTION.INACTIVATE, label: "Inativar" },
                    {
                      name: SWIPE_ACTION.MOVE,
                      label: "Mover para outra propriedade",
                    },
                  ]
                : undefined
            }
            accessibilityLabel={`${user.name}, ${user.sector}`}
            accessibilityRole="checkbox"
            accessibilityState={{ checked: selected }}
            onAccessibilityAction={(event) =>
              onSwipeAction?.(user.id, event.nativeEvent.actionName)
            }
            onPress={() => onToggle(user.id)}
            style={({ pressed }) => [
              styles.row,
              selected && styles.rowSelected,
              pressed && styles.pressed,
            ]}
          >
            <View style={[styles.checkbox, selected && styles.checkboxSelected]}>
              {selected ? (
                <Icon color={colors.text.onBrand} name="check" size={12} />
              ) : null}
            </View>

            <View
              style={[styles.avatar, { backgroundColor: avatarColorOf(user.id) }]}
            >
              <Text style={styles.avatarText}>{initialsOf(user.name)}</Text>
            </View>

            <View style={styles.info}>
              <Text numberOfLines={1} style={styles.name}>
                {user.name}
              </Text>
              {/* CPF e e-mail só chegam para quem pode vê-los (RH e
                  administrador); para os demais o serviço nem manda os campos. */}
              {user.cpf ? (
                <Text numberOfLines={1} style={styles.email}>
                  CPF {user.cpf}
                </Text>
              ) : null}
              {user.email ? (
                <Text numberOfLines={1} style={styles.email}>
                  {user.email}
                </Text>
              ) : null}
            </View>

            <View style={styles.sectorChip}>
              <Text numberOfLines={1} style={styles.sectorText}>
                {user.sector}
              </Text>
            </View>
          </Pressable>
        </Animated.View>
      </GestureDetector>
    </View>
  );
}

// A lista pode ter mais de cem linhas e a seleção muda uma por vez.
export default memo(LinkedUserRow);

const styles = StyleSheet.create({
  // Recorta o card enquanto ele desliza, para o fundo da ação ter a mesma forma.
  container: { borderRadius: 12, overflow: "hidden" },
  actionBackground: {
    paddingHorizontal: 24,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    borderRadius: 12,
  },
  actionIcon: { alignItems: "center", justifyContent: "center" },
  row: {
    minHeight: 64,
    paddingHorizontal: 12,
    paddingVertical: 10,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  rowSelected: {
    borderColor: colors.border.violet,
    backgroundColor: colors.surface.tintStrong,
  },
  pressed: { opacity: 0.8 },
  checkbox: {
    width: 20,
    height: 20,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 1.5,
    borderColor: colors.icon.faint,
    borderRadius: 5,
  },
  checkboxSelected: {
    borderColor: colors.brand.primary,
    backgroundColor: colors.brand.primary,
  },
  avatar: {
    width: 36,
    height: 36,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 18,
  },
  avatarText: {
    ...typography.small,
    ...fontVariants.inter.bold,
    color: colors.text.onBrand,
  },
  info: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  email: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  sectorChip: {
    maxWidth: 120,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    backgroundColor: colors.surface.tint,
  },
  sectorText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
});
