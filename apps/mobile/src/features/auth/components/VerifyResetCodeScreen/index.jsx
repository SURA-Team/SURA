import { useRef, useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import ResetCodeInput from "@/features/auth/components/ResetCodeInput";
import {
  PASSWORD_RESET_FEEDBACK,
  PASSWORD_RESET_MESSAGES,
  formatCountdown,
  getForgotPasswordErrorFeedback,
  getVerifyCodeErrorFeedback,
  isValidResetCode,
  sanitizeResetCode,
} from "@/features/auth/password-reset-model";
import useResendCountdown from "@/features/auth/useResendCountdown";
import { forgotPassword, verifyPasswordCode } from "@/services/auth/auth-service";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Verificação do código de seis dígitos (AUTH 03.2, TASK-AUTH-033). Só envia
 * um código com exatamente seis dígitos; o `resetToken` recebido vai direto
 * para `onVerified`, sem passar pelo estado da tela. Nenhuma mensagem repete o
 * código digitado ou o e-mail.
 */
export default function VerifyResetCodeScreen({
  email,
  lastSentAt,
  onCodeResent,
  onVerified,
  onRestart,
}) {
  const [code, setCode] = useState("");
  const [codeError, setCodeError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [dialog, setDialog] = useState(null);
  const [busyAction, setBusyAction] = useState(null);
  // Trava síncrona: o estado só muda na próxima renderização, e um Enter
  // seguido de um toque no mesmo frame gastaria duas tentativas do código.
  const busyRef = useRef(false);
  const secondsLeft = useResendCountdown(lastSentAt);

  function handleCodeChange(value) {
    setCode(sanitizeResetCode(value));
    if (codeError) setCodeError(null);
  }

  function showDialog(feedback) {
    setDialog({
      iconName: "error-bold",
      title: feedback.title,
      description: feedback.description,
      primaryAction: { label: feedback.actionLabel },
      onRequestClose: feedback.type === PASSWORD_RESET_FEEDBACK.RESTART ? onRestart : undefined,
    });
  }

  // Como na nova senha: a ação do pop-up fecha o modal, e o fechamento segue
  // adiante, também pelo voltar do Android. Depois de tentativas esgotadas, a
  // pessoa não fica na verificação de um código já invalidado.
  function closeDialog() {
    const next = dialog?.onRequestClose;
    setDialog(null);
    next?.();
  }

  function startBusy(action) {
    busyRef.current = true;
    setBusyAction(action);
  }

  function endBusy() {
    busyRef.current = false;
    setBusyAction(null);
  }

  async function handleVerify() {
    if (busyRef.current) return;

    if (!isValidResetCode(code)) {
      setCodeError(PASSWORD_RESET_MESSAGES.CODE_INCOMPLETE);
      return;
    }

    Keyboard.dismiss();
    setNotice(null);
    startBusy("verify");
    try {
      const { resetToken } = await verifyPasswordCode({ email, code });
      setCode("");
      onVerified?.(resetToken);
    } catch (error) {
      const feedback = getVerifyCodeErrorFeedback(error);
      // O código recusado sai do campo: a pessoa digita de novo ou pede outro.
      setCode("");

      if (feedback.type === PASSWORD_RESET_FEEDBACK.FIELD) {
        setCodeError(feedback.message);
      } else {
        showDialog(feedback);
      }
    } finally {
      endBusy();
    }
  }

  async function handleResend() {
    if (busyRef.current || secondsLeft) return;

    Keyboard.dismiss();
    startBusy("resend");
    try {
      await forgotPassword({ email });
      onCodeResent?.();
      setCode("");
      setCodeError(null);
      setNotice(PASSWORD_RESET_MESSAGES.RESEND_SENT);
    } catch (error) {
      showDialog(getForgotPasswordErrorFeedback(error));
    } finally {
      endBusy();
    }
  }

  return (
    <View>
      {/* Título e aviso do frame AUTH 03.2. O frame mostra o e-mail
          mascarado na descrição; aqui ele não aparece, porque a TASK-AUTH-033
          proíbe repeti-lo (pendência registrada). Proposto: a descrição não
          está nas seções 3.2 e 3.3 das Mensagens de Recuperação. */}
      <AuthScreenHeader
        eyebrow="Recuperar acesso"
        title="Verifique seu e-mail"
        description="Se esse e-mail estiver cadastrado, enviamos um código de 6 dígitos. Digite-o abaixo para continuar."
      />
      {notice ? (
        <Text accessibilityLiveRegion="polite" style={styles.notice}>
          {notice}
        </Text>
      ) : null}
      <ResetCodeInput
        label="Código de verificação"
        value={code}
        onChangeText={handleCodeChange}
        error={codeError}
        onSubmitEditing={handleVerify}
      />
      <View style={styles.buttonGroup}>
        <Button
          label="Verificar código"
          size={BUTTON_SIZES.LARGE}
          buttonStyle={BUTTON_STYLES.PRIMARY}
          disabled={!isValidResetCode(code) || Boolean(busyAction)}
          onPress={handleVerify}
        />
        {/* Proposto: o reenvio fica desabilitado, com a contagem, durante os
            60 segundos do ADR-014. */}
        <Button
          label={secondsLeft ? `Reenviar código em ${formatCountdown(secondsLeft)}` : "Reenviar código"}
          size={BUTTON_SIZES.LARGE}
          buttonStyle={BUTTON_STYLES.OUTLINE}
          disabled={Boolean(secondsLeft) || Boolean(busyAction)}
          onPress={handleResend}
          style={styles.outlineButton}
        />
      </View>
      <View style={styles.infoBox}>
        <Text style={styles.infoText}>
          O código expira em 10 minutos. Por segurança, não compartilhe com ninguém.
        </Text>
      </View>

      <AppModal
        visible={Boolean(dialog)}
        iconName={dialog?.iconName}
        title={dialog?.title}
        description={dialog?.description}
        primaryAction={dialog?.primaryAction}
        onRequestClose={closeDialog}
      />
      <LoadingOverlay
        accessibilityLabel={busyAction === "resend" ? "Enviando código" : "Verificando código"}
        visible={Boolean(busyAction) && !dialog}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  notice: {
    ...typography.p,
    ...fontVariants.inter.medium,
    marginTop: -8,
    marginBottom: 20,
    color: colors.brand.primary,
  },
  buttonGroup: {
    gap: 16,
    marginTop: 24,
    marginBottom: 20,
  },
  // Nos frames da entrada, o contorno é mais fino que no resto do app (AUTH 03.2).
  outlineButton: { borderWidth: 1 },
  infoBox: {
    borderWidth: 1,
    borderColor: colors.border.violet,
    borderRadius: 16,
    paddingVertical: 13,
    paddingHorizontal: 19,
    backgroundColor: colors.surface.tintSoft,
  },
  infoText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 18,
    color: colors.text.violetStrong,
  },
});
