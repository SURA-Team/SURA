import { Modal, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Loading from "@/components/ui/Loading";
import { RESUME_MESSAGES, RESUME_STATUS } from "@/services/auth/session-resume";
import { colors, fontVariants, typography } from "@/theme";

const ignoreRequestClose = () => {};

/**
 * Estados da retomada de acesso que o sistema operacional não desenha
 * (Especificação de UX/UI — Retomada de Acesso, 4.4 a 4.6). Usa `Modal`, que
 * fica acima da pilha de navegação nativa, para que nenhuma ação dispare outra
 * renovação. Não há frame próprio no Figma ainda (pendência da especificação):
 * os erros reaproveitam o modal de erro do login.
 *
 * Durante o desbloqueio (`UNLOCKING`) nada é desenhado: um `Modal` aberto
 * poderia ficar na frente da solicitação nativa de biometria no Android.
 */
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
        iconName="offline"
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
        iconName="offline"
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
