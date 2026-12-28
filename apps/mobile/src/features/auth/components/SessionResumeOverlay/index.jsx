import { Modal, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Loading from "@/components/ui/Loading";
import { RESUME_MESSAGES, RESUME_STATUS } from "@/services/auth/session-resume";
import { colors, fontVariants, typography } from "@/theme";

const ignoreRequestClose = () => {};

// Telas da retomada de acesso (carregando, sem conexão e conexão perdida).
// Durante o desbloqueio nada é desenhado, para não cobrir a biometria.
export default function SessionResumeOverlay({ status, onRetry, onGoToLogin }) {
  return (
    <>
      <Modal
        animationType="fade"
        navigationBarTranslucent
        onRequestClose={ignoreRequestClose}
        statusBarTranslucent
        transparent
        visible={status === RESUME_STATUS.RENEWING}
      >
        <View style={styles.loadingOverlay} accessibilityLiveRegion="polite">
          <Loading accessibilityLabel={RESUME_MESSAGES.RENEWING} />
          <Text style={styles.loadingText}>{RESUME_MESSAGES.RENEWING}</Text>
        </View>
      </Modal>

      <AppModal
        visible={status === RESUME_STATUS.OFFLINE}
        iconName="offline-bold"
        title={RESUME_MESSAGES.OFFLINE_TITLE}
        description={RESUME_MESSAGES.OFFLINE_MESSAGE}
        primaryAction={{
          label: RESUME_MESSAGES.OFFLINE_ACTION,
          onPress: onRetry,
          closeOnPress: false,
        }}
        onRequestClose={ignoreRequestClose}
      />

      <AppModal
        visible={status === RESUME_STATUS.CONNECTION_LOST}
        iconName="offline-bold"
        description={RESUME_MESSAGES.CONNECTION_LOST_MESSAGE}
        primaryAction={{
          label: RESUME_MESSAGES.CONNECTION_LOST_ACTION,
          onPress: onGoToLogin,
          closeOnPress: false,
        }}
        onRequestClose={ignoreRequestClose}
      />
    </>
  );
}

const styles = StyleSheet.create({
  loadingOverlay: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    gap: 20,
    paddingHorizontal: 24,
    backgroundColor: colors.overlay.loading,
  },
  loadingText: {
    ...typography.p,
    ...fontVariants.montserrat.medium,
    color: colors.text.onBrand,
    textAlign: "center",
  },
});
