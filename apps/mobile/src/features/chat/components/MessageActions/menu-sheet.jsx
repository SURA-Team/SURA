import { useContext, useEffect, useState } from "react";
import { Platform, Pressable, ScrollView, StyleSheet, useWindowDimensions, View } from "react-native";
import { Gesture, GestureDetector, GestureHandlerRootView } from "react-native-gesture-handler";
import Animated, { useAnimatedStyle, useSharedValue, withTiming } from "react-native-reanimated";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import { scheduleOnRN } from "react-native-worklets";
import {
  MENU_BOTTOM_PADDING,
  menuHeightBounds,
  pulledMenuHeight,
  settledMenuHeight,
} from "@/features/chat/components/MessageActions/menu-height";
import { colors } from "@/theme";

const NO_INSETS = Object.freeze({ top: 0, right: 0, bottom: 0, left: 0 });
const SETTLE_DURATION = 220;

// O toque numa reação não pode virar puxão, nem o movimento de lado.
const PULL_ACTIVATION = 6;
const SIDEWAYS_FAILURE = 16;

/**
 * A folha do menu da mensagem (AJUSTE-007; CHAT 30.01): abre com a altura do frame,
 * as opções rolam por dentro, e a barrinha, com as reações, fica parada no topo.
 * Puxar o topo para cima aumenta a folha; para baixo, volta à altura inicial. As
 * alturas estão em `menu-height.js`.
 *
 * Fica dentro do `Modal` e é desmontada com ele: cada abertura começa na altura
 * inicial e no alto da rolagem.
 *
 * @param {object} props
 * @param {import("react").ReactNode} props.children as opções, na rolagem.
 * @param {import("react").ReactNode} [props.header] parado no topo, abaixo da barrinha.
 * @param {import("react").ReactNode} [props.notice] aviso solto, sobre o fundo escurecido.
 * @param {import("react").ReactNode} [props.preview] a mensagem, logo acima da folha.
 * @param {() => void} props.onClose
 */
export default function MenuSheet({ children, header, notice, preview, onClose }) {
  // Sem o provedor (testes), a folha usa só o espaço do frame.
  const insets = useContext(SafeAreaInsetsContext) ?? NO_INSETS;
  const { height: windowHeight } = useWindowDimensions();
  const [overlayHeight, setOverlayHeight] = useState(null);
  const [topHeight, setTopHeight] = useState(null);
  const [optionsHeight, setOptionsHeight] = useState(null);
  const [isFull, setIsFull] = useState(false);
  const bounds = menuHeightBounds({
    screenHeight: overlayHeight ?? windowHeight,
    topInset: insets.top,
    bottomInset: insets.bottom,
    contentHeight: topHeight && optionsHeight ? topHeight + optionsHeight : undefined,
  });
  const restingHeight = isFull ? bounds.full : bounds.initial;
  // Altura máxima, e não fixa: com poucas opções, a folha fica do tamanho delas.
  const maxHeight = useSharedValue(restingHeight);
  const pullStart = useSharedValue(restingHeight);

  // As opções e a tela podem mudar de tamanho com o menu aberto.
  useEffect(() => {
    maxHeight.set(withTiming(restingHeight, { duration: SETTLE_DURATION }));
  }, [maxHeight, restingHeight]);

  const pull = Gesture.Pan()
    .enabled(bounds.full > bounds.initial)
    .activeOffsetY([-PULL_ACTIVATION, PULL_ACTIVATION])
    .failOffsetX([-SIDEWAYS_FAILURE, SIDEWAYS_FAILURE])
    .onStart(() => {
      pullStart.set(maxHeight.get());
    })
    .onUpdate((event) => {
      maxHeight.set(pulledMenuHeight(pullStart.get(), event.translationY, bounds));
    })
    .onEnd((event) => {
      const height = settledMenuHeight(pullStart.get(), event.translationY, event.velocityY, bounds);

      maxHeight.set(withTiming(height, { duration: SETTLE_DURATION }));
      scheduleOnRN(setIsFull, height === bounds.full);
    });

  const sheetStyle = useAnimatedStyle(() => ({ maxHeight: maxHeight.get() }));

  const handle = (
    <View style={styles.handleZone} testID="message-actions-handle">
      <View style={styles.handle} />
    </View>
  );
  const fixedHeader = header ? <View style={styles.header}>{header}</View> : null;

  return (
    // No Android, o Modal fica fora da raiz de gestos do app: sem esta raiz, o gesto
    // da barrinha não chega.
    <GestureHandlerRootView
      onLayout={(event) => setOverlayHeight(event.nativeEvent.layout.height)}
      style={[styles.overlay, { paddingTop: insets.top }]}
      testID="message-actions-overlay"
    >
      {/* Irmão da folha, e não em volta dela: um toque dentro não fecha, e o leitor
          de tela alcança cada opção. */}
      <Pressable
        accessibilityLabel="Fechar ações da mensagem"
        accessibilityRole="button"
        onPress={onClose}
        style={StyleSheet.absoluteFill}
      />
      {notice}
      {preview ? (
        <View pointerEvents="none" style={styles.preview}>
          {preview}
        </View>
      ) : null}
      <Animated.View
        accessibilityLabel="Ações da mensagem"
        accessibilityRole="menu"
        onAccessibilityEscape={onClose}
        style={[styles.sheet, sheetStyle]}
        testID="message-actions-sheet"
      >
        <View onLayout={(event) => setTopHeight(event.nativeEvent.layout.height)} testID="message-actions-top">
          {/* No celular, puxar pelas reações também vale: a barrinha é fina para o
              dedo, e o gesto cancela o toque nelas. Na web ele não cancela, e soltar
              o mouse fora reagiria: ali, só a faixa da barrinha puxa. */}
          {Platform.OS === "web" ? (
            <>
              <GestureDetector gesture={pull}>{handle}</GestureDetector>
              {fixedHeader}
            </>
          ) : (
            <GestureDetector gesture={pull}>
              <View>
                {handle}
                {fixedHeader}
              </View>
            </GestureDetector>
          )}
        </View>
        <ScrollView
          bounces={false}
          contentContainerStyle={[styles.options, { paddingBottom: Math.max(insets.bottom, MENU_BOTTOM_PADDING) }]}
          onContentSizeChange={(_width, height) => setOptionsHeight(height)}
          showsVerticalScrollIndicator={false}
          style={styles.scroll}
        >
          {children}
        </ScrollView>
      </Animated.View>
    </GestureHandlerRootView>
  );
}

// Valores do CHAT 30.01.
const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: "rgba(19, 25, 39, 0.5)",
  },
  // Encolhe por cima: com o menu puxado ou a mensagem longa, o que não cabe some
  // antes da barra do celular.
  preview: {
    width: "100%",
    maxWidth: 720,
    flexShrink: 1,
    alignSelf: "center",
    justifyContent: "flex-end",
    overflow: "hidden",
    paddingHorizontal: 12,
    paddingBottom: 12,
  },
  sheet: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handleZone: { paddingTop: 10, paddingBottom: 6 },
  handle: {
    width: 40,
    height: 4,
    alignSelf: "center",
    borderRadius: 2,
    backgroundColor: colors.palette.grey[300],
  },
  header: { paddingHorizontal: 16, paddingBottom: 6 },
  scroll: { flexGrow: 0, flexShrink: 1 },
  options: { gap: 6, paddingHorizontal: 16 },
});
