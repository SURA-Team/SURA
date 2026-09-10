import { useCallback, useEffect, useRef, useState } from "react";
import {
  Animated,
  Easing,
  Keyboard,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  useWindowDimensions,
} from "react-native";
import Icon from "@/components/ui/Icon";
import { LoginPanelKeyboardProvider } from "./KeyboardContext";
import { colors, fontVariants, radii, spacing, typography } from "@/theme";

export default function LoginPanel({ visible, screenKey, onBack, children }) {
  const { height } = useWindowDimensions();
  const panelTranslateY = useRef(new Animated.Value(height)).current;
  const [keyboardInset, setKeyboardInset] = useState(0);
  const scrollViewRef = useRef(null);
  const focusedInputRef = useRef(null);
  const keyboardTopRef = useRef(null);
  const scrollOffsetRef = useRef(0);

  const centerFocusedInput = useCallback(
    (keyboardTop) => {
      const input = focusedInputRef.current;
      if (!input?.measureInWindow || !keyboardTop) return;

      input.measureInWindow((_x, inputY, _width, inputHeight) => {
        scrollViewRef.current?.measureInWindow(
          (_scrollX, scrollY, _scrollWidth, scrollHeight) => {
            const visibleBottom = Math.min(keyboardTop, scrollY + scrollHeight);
            const visibleCenter = scrollY + (visibleBottom - scrollY) / 2;
            const inputCenter = inputY + inputHeight / 2;
            const distanceToCenter = inputCenter - visibleCenter;

            if (Math.abs(distanceToCenter) < 4) return;

            const nextOffset = Math.max(
              0,
              scrollOffsetRef.current + distanceToCenter,
            );
            scrollViewRef.current?.scrollTo({
              y: nextOffset,
              animated: true,
            });
          },
        );
      });
    },
    [],
  );

  const handleInputFocus = useCallback(
    (input) => {
      focusedInputRef.current = input;
      if (keyboardTopRef.current) {
        requestAnimationFrame(() => centerFocusedInput(keyboardTopRef.current));
      }
    },
    [centerFocusedInput],
  );

  useEffect(() => {
    Animated.timing(panelTranslateY, {
      toValue: visible ? 0 : height,
      duration: visible ? 420 : 300,
      easing: visible ? Easing.out(Easing.cubic) : Easing.in(Easing.cubic),
      useNativeDriver: true,
    }).start();
  }, [height, panelTranslateY, visible]);

  useEffect(() => {
    const showSubscription = Keyboard.addListener("keyboardDidShow", (event) => {
      keyboardTopRef.current = event.endCoordinates.screenY;
      setKeyboardInset(event.endCoordinates.height);
      requestAnimationFrame(() => {
        requestAnimationFrame(() =>
          centerFocusedInput(event.endCoordinates.screenY),
        );
      });
    });
    const hideSubscription = Keyboard.addListener("keyboardDidHide", () => {
      keyboardTopRef.current = null;
      setKeyboardInset(0);
    });

    return () => {
      showSubscription.remove();
      hideSubscription.remove();
    };
  }, [centerFocusedInput]);

  useEffect(() => {
    Keyboard.dismiss();
    focusedInputRef.current = null;
    keyboardTopRef.current = null;
    scrollOffsetRef.current = 0;
    setKeyboardInset(0);
    scrollViewRef.current?.scrollTo({ y: 0, animated: false });
  }, [screenKey]);

  return (
    <Animated.View
      pointerEvents={visible ? "auto" : "none"}
      style={[styles.panel, { transform: [{ translateY: panelTranslateY }] }]}
    >
      <TouchableOpacity
        accessibilityRole="button"
        accessibilityLabel="Voltar"
        activeOpacity={0.7}
        onPress={onBack}
        style={styles.backButton}
      >
        <Icon name="arrow-left" size={20} color={colors.brand.primary} />
        <Text style={styles.backText}>Voltar</Text>
      </TouchableOpacity>

      <LoginPanelKeyboardProvider onInputFocus={handleInputFocus}>
        <ScrollView
          ref={scrollViewRef}
          automaticallyAdjustKeyboardInsets={false}
          keyboardDismissMode="on-drag"
          keyboardShouldPersistTaps="handled"
          onScroll={(event) => {
            scrollOffsetRef.current = event.nativeEvent.contentOffset.y;
          }}
          scrollEventThrottle={16}
          showsVerticalScrollIndicator={false}
          contentContainerStyle={[
            styles.scrollContent,
            { paddingBottom: spacing.huge + keyboardInset },
          ]}
        >
          {children}
        </ScrollView>
      </LoginPanelKeyboardProvider>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  panel: {
    position: "absolute",
    top: "20%",
    right: 0,
    bottom: 0,
    left: 0,
    overflow: "hidden",
    borderTopLeftRadius: radii.r28,
    borderTopRightRadius: radii.r28,
    backgroundColor: colors.background.default,
  },
  backButton: {
    zIndex: 1,
    flexDirection: "row",
    alignItems: "center",
    alignSelf: "flex-start",
    gap: spacing.sm,
    minHeight: 48,
    paddingTop: spacing.sm,
    paddingHorizontal: spacing.xxl,
  },
  backText: {
    ...typography.p,
    ...fontVariants.montserrat.medium,
    color: colors.brand.primary,
  },
  scrollContent: {
    flexGrow: 1,
    paddingHorizontal: spacing.xxl,
  },
});
