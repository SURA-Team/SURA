import { useEffect, useRef } from "react";
import {
  AccessibilityInfo,
  findNodeHandle,
  StyleSheet,
  Text,
  View,
} from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import { RESUME_MESSAGES, RESUME_STATUS } from "@/services/auth/session-resume";
import { colors, fontVariants, typography } from "@/theme";

function useFocusOnMount(ref, enabled) {
  useEffect(() => {
    if (!enabled) return;

    const node = ref.current ? findNodeHandle(ref.current) : null;
    if (node) AccessibilityInfo.setAccessibilityFocus(node);
  }, [enabled, ref]);
}

/**
 * Estados da retomada de acesso que o sistema operacional não desenha
 * (Especificação de UX/UI — Retomada de Acesso, 4.4 a 4.6). Cobre a tela
 * inteira para que nenhuma ação dispare outra renovação. Não há frame próprio
 * no Figma ainda (pendência da especificação).
 */
export default function SessionResumeOverlay({ status, onRetry, onGoToLogin }) {
  const titleRef = useRef(null);
  const messageRef = useRef(null);

  useFocusOnMount(titleRef, status === RESUME_STATUS.OFFLINE);
  useFocusOnMount(messageRef, status === RESUME_STATUS.CONNECTION_LOST);

  if (!status) return null;

  return (
    <View style={styles.overlay}>
      {status === RESUME_STATUS.RENEWING ? (
        <View style={styles.content} accessibilityLiveRegion="polite">
          <Loading accessibilityLabel={RESUME_MESSAGES.RENEWING} />
          <Text style={styles.message}>{RESUME_MESSAGES.RENEWING}</Text>
        </View>
      ) : null}

      {status === RESUME_STATUS.OFFLINE ? (
        <View style={styles.content}>
          <Text
            ref={titleRef}
            accessibilityRole="header"
            style={styles.title}
          >
            {RESUME_MESSAGES.OFFLINE_TITLE}
          </Text>
          <Text style={styles.message}>{RESUME_MESSAGES.OFFLINE_MESSAGE}</Text>
          <Button
            label={RESUME_MESSAGES.OFFLINE_ACTION}
            size={BUTTON_SIZES.LARGE}
            buttonStyle={BUTTON_STYLES.PRIMARY}
            onPress={onRetry}
          />
        </View>
      ) : null}

      {status === RESUME_STATUS.CONNECTION_LOST ? (
        <View style={styles.content}>
          <Text
            ref={messageRef}
            accessibilityRole="alert"
            style={styles.message}
          >
            {RESUME_MESSAGES.CONNECTION_LOST_MESSAGE}
          </Text>
          <Button
            label={RESUME_MESSAGES.CONNECTION_LOST_ACTION}
            size={BUTTON_SIZES.LARGE}
            buttonStyle={BUTTON_STYLES.PRIMARY}
            onPress={onGoToLogin}
          />
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  overlay: {
    ...StyleSheet.absoluteFillObject,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 24,
    backgroundColor: colors.background.default,
  },
  content: {
    alignSelf: "stretch",
    alignItems: "center",
    gap: 20,
  },
  title: {
    ...typography.h2,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    textAlign: "center",
  },
  message: {
    ...typography.p,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
});
