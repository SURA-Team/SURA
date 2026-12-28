import { useRef, useState } from "react";
import { Keyboard, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import NewPasswordFields from "@/features/auth/components/NewPasswordFields";
import { validateNewPasswordForm } from "@/features/auth/new-password-form";
import {
  PASSWORD_RESET_DONE,
  PASSWORD_RESET_FEEDBACK,
  getResetPasswordErrorFeedback,
} from "@/features/auth/password-reset-model";
import { resetPassword } from "@/services/auth/auth-service";

/**
 * Nova senha da redefinição (AUTH 03.3, TASK-AUTH-033), com a política do
 * ADR-006 e o limite de 72 bytes na nova senha e na confirmação. O
 * `resetToken` chega por prop, vive só na memória do `AuthFlow` e serve
 * somente para esta chamada a `resetPassword`.
 */
export default function ResetNewPasswordScreen({ resetToken, onDone, onRestart }) {
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [errors, setErrors] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dialog, setDialog] = useState(null);
  // O estado só muda na próxima renderização: sem a trava, um Enter seguido de
  // um toque no mesmo frame enviaria duas vezes, e a segunda chamada, com o
  // token já consumido, trocaria o "Senha criada" por um erro.
  const isSubmittingRef = useRef(false);

  async function handleSubmit() {
    if (isSubmittingRef.current) return;

    const nextErrors = validateNewPasswordForm({ newPassword, confirmation });
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length) return;

    Keyboard.dismiss();
    isSubmittingRef.current = true;
    setIsSubmitting(true);
    try {
      await resetPassword({ resetToken, newPassword });
      setNewPassword("");
      setConfirmation("");
      setDialog({
        iconName: "confirmed-bold",
        title: PASSWORD_RESET_DONE.title,
        description: PASSWORD_RESET_DONE.description,
        primaryAction: { label: PASSWORD_RESET_DONE.actionLabel },
        onRequestClose: onDone,
      });
    } catch (error) {
      const feedback = getResetPasswordErrorFeedback(error);

      if (feedback.type === PASSWORD_RESET_FEEDBACK.FIELD) {
        setErrors({ newPassword: feedback.message });
      } else {
        const restarts = feedback.type === PASSWORD_RESET_FEEDBACK.RESTART;
        setDialog({
          iconName: "error-bold",
          title: feedback.title,
          description: feedback.description,
          primaryAction: { label: feedback.actionLabel },
          onRequestClose: restarts ? onRestart : undefined,
        });
      }
    } finally {
      isSubmittingRef.current = false;
      setIsSubmitting(false);
    }
  }

  // A ação do pop-up fecha o modal, e o fechamento segue adiante, também pelo
  // voltar do Android: depois da conclusão ou do token recusado, a pessoa não
  // fica na tela de nova senha.
  function closeDialog() {
    const next = dialog?.onRequestClose;
    setDialog(null);
    next?.();
  }

  return (
    <View style={styles.container}>
      {/* Textos do AUTH 03.3, os mesmos da troca do primeiro acesso (seção 9
          de "Conteúdo e Mensagens — Recuperação e Política de Senha"). */}
      <AuthScreenHeader
        eyebrow="Proteja sua conta"
        title="Crie uma nova senha"
        description="Escolha uma senha que você ainda não usou."
      />
      <NewPasswordFields
        confirmation={confirmation}
        errors={errors}
        newPassword={newPassword}
        onChangeConfirmation={(value) => {
          setConfirmation(value);
          if (errors.confirmation) setErrors((current) => ({ ...current, confirmation: undefined }));
        }}
        onChangeNewPassword={(value) => {
          setNewPassword(value);
          if (errors.newPassword) setErrors((current) => ({ ...current, newPassword: undefined }));
        }}
        onSubmitEditing={handleSubmit}
      />
      <Button
        label="Criar nova senha"
        disabled={isSubmitting}
        onPress={handleSubmit}
        size={BUTTON_SIZES.LARGE}
        style={styles.submit}
      />

      <LoadingOverlay accessibilityLabel="Criando nova senha" visible={isSubmitting && !dialog} />
      <AppModal
        visible={Boolean(dialog)}
        iconName={dialog?.iconName}
        title={dialog?.title}
        description={dialog?.description}
        primaryAction={dialog?.primaryAction}
        onRequestClose={closeDialog}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 20 },
  submit: { marginTop: 8, borderRadius: 14 },
});
