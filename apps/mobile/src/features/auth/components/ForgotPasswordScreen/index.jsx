import { useState } from "react";
import { Keyboard, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FormField from "@/features/auth/components/FormField";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import {
  PASSWORD_RESET_FEEDBACK,
  PASSWORD_RESET_MESSAGES,
  formatCountdown,
  getForgotPasswordErrorFeedback,
  validateRecoveryEmail,
} from "@/features/auth/password-reset-model";
import useResendCountdown from "@/features/auth/useResendCountdown";
import { forgotPassword } from "@/services/auth/auth-service";
import { colors } from "@/theme";

/**
 * Pedido do código de redefinição (AUTH 03.1, TASK-AUTH-033). Toda solicitação
 * aceita mostra o mesmo conteúdo, exista ou não a conta, sem repetir o e-mail
 * (seção 3.2 de "Conteúdo e Mensagens — Recuperação e Política de Senha").
 */
export default function ForgotPasswordScreen({
  initialEmail = "",
  lastSentAt,
  onCodeRequested,
  onEnterCode,
  onBackToLogin,
}) {
  const [email, setEmail] = useState(initialEmail);
  const [emailError, setEmailError] = useState(null);
  const [dialog, setDialog] = useState(null);
  const [isSending, setIsSending] = useState(false);
  const secondsLeft = useResendCountdown(lastSentAt);

  function handleEmailChange(value) {
    setEmail(value);
    if (emailError) setEmailError(null);
  }

  async function handleRequestCode() {
    if (isSending || secondsLeft) return;

    const validationError = validateRecoveryEmail(email);
    if (validationError) {
      setEmailError(validationError);
      return;
    }

    const normalizedEmail = email.trim();
    Keyboard.dismiss();
    setIsSending(true);
    try {
      await forgotPassword({ email: normalizedEmail });
      onCodeRequested?.(normalizedEmail);
      setDialog({
        iconName: "confirmed-bold",
        title: PASSWORD_RESET_MESSAGES.REQUEST_SENT_TITLE,
        description: PASSWORD_RESET_MESSAGES.REQUEST_SENT_DESCRIPTION,
        primaryAction: { label: PASSWORD_RESET_MESSAGES.REQUEST_SENT_ACTION, onPress: onEnterCode },
      });
    } catch (error) {
      const feedback = getForgotPasswordErrorFeedback(error);

      if (feedback.type === PASSWORD_RESET_FEEDBACK.FIELD) {
        setEmailError(feedback.message);
      } else {
        setDialog({
          iconName: "error-bold",
          title: feedback.title,
          description: feedback.description,
          primaryAction: { label: feedback.actionLabel },
        });
      }
    } finally {
      setIsSending(false);
    }
  }

  return (
    <View style={styles.container}>
      {/* Frame AUTH 03.1. O frame ainda fala em "e-mail ou telefone" e em
          link; o canal é só o e-mail e a entrega é um código (ADR-014). */}
      <AuthScreenHeader
        eyebrow="Recuperar acesso"
        title="Redefinir sua senha"
        description="Informe seu e-mail. Vamos enviar um código de 6 dígitos para você criar uma nova senha."
      />
      <FormField
        label="E-mail"
        placeholder="E-mail"
        placeholderTextColor={colors.text.input}
        value={email}
        onChangeText={handleEmailChange}
        error={emailError}
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="email"
        onSubmitEditing={handleRequestCode}
      />
      <View style={styles.buttonGroup}>
        <Button
          label={secondsLeft ? `Enviar código em ${formatCountdown(secondsLeft)}` : "Enviar código"}
          size={BUTTON_SIZES.LARGE}
          buttonStyle={BUTTON_STYLES.PRIMARY}
          disabled={Boolean(secondsLeft)}
          onPress={handleRequestCode}
        />
        {/* Proposto: volta ao código já pedido sem pedir outro. */}
        {lastSentAt ? (
          <Button
            label={PASSWORD_RESET_MESSAGES.REQUEST_SENT_ACTION}
            size={BUTTON_SIZES.LARGE}
            buttonStyle={BUTTON_STYLES.OUTLINE}
            onPress={onEnterCode}
            style={styles.outlineButton}
          />
        ) : null}
        <Button
          label="Voltar à tela de entrada"
          size={BUTTON_SIZES.LARGE}
          buttonStyle={BUTTON_STYLES.OUTLINE}
          onPress={onBackToLogin}
          style={styles.outlineButton}
        />
      </View>

      <AppModal
        visible={Boolean(dialog)}
        {...(dialog ?? {})}
        onRequestClose={() => setDialog(null)}
      />
      <LoadingOverlay
        accessibilityLabel="Enviando código"
        visible={isSending && !dialog}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  buttonGroup: {
    gap: 16,
    marginVertical: 20,
  },
  // Nos frames da entrada, o contorno é mais fino que no resto do app (AUTH 03.1).
  outlineButton: { borderWidth: 1 },
});
