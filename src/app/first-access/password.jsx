import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { Keyboard, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import FormField from "@/features/auth/components/FormField";
import PasswordRequirements from "@/features/auth/components/PasswordRequirements";
import FirstAccessLayout from "@/features/first-access/components/FirstAccessLayout";
import {
  NEW_PASSWORD_FEEDBACK,
  getNewPasswordErrorFeedback,
  validateNewPasswordForm,
} from "@/features/first-access/new-password-model";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { ACCESS_STAGE, entryRouteFor } from "@/services/auth/access-stage";

/**
 * Troca obrigatória da senha temporária (FEAT-AUTH-009, seção 7 da
 * Especificação de UX/UI — Usuários). Reaproveita o layout e os textos da
 * tela de nova senha (AUTH 03.3); a senha temporária do login vai como senha
 * atual, sem ser pedida de novo.
 */
export default function FirstAccessPasswordScreen() {
  const { accessStage, changeTemporaryPassword, signOut } = useAuth();
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [errors, setErrors] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [hasChanged, setHasChanged] = useState(false);
  const [dialog, setDialog] = useState(null);

  // Trocada a senha, a etapa seguinte só fica liberada pelo `Stack.Protected`
  // depois de renderizada: a navegação espera por ela, como no autocadastro.
  useEffect(() => {
    if (hasChanged && accessStage !== ACCESS_STAGE.PASSWORD_CHANGE) {
      router.replace(entryRouteFor(accessStage));
    }
  }, [accessStage, hasChanged]);

  // PENDENTE na spec: o que o "Voltar" faz no primeiro acesso. Aqui ele
  // encerra a sessão restrita e volta ao login, a única tela anterior.
  const leaveToLogin = useCallback(async () => {
    await signOut();
    router.replace("/");
  }, [signOut]);

  useHardwareBack(
    useCallback(() => {
      if (!isSubmitting) leaveToLogin();
      return true;
    }, [isSubmitting, leaveToLogin]),
  );

  async function handleSubmit() {
    if (isSubmitting) return;

    const nextErrors = validateNewPasswordForm({ newPassword, confirmation });
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length) return;

    Keyboard.dismiss();
    setIsSubmitting(true);
    try {
      await changeTemporaryPassword(newPassword);
      setHasChanged(true);
    } catch (error) {
      const feedback = getNewPasswordErrorFeedback(error);

      if (feedback.type === NEW_PASSWORD_FEEDBACK.FIELD) {
        setErrors({ newPassword: feedback.message });
      } else {
        setDialog(feedback);
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <FirstAccessLayout backDisabled={isSubmitting} onBack={leaveToLogin}>
      <View style={styles.container}>
        <AuthScreenHeader
          description="Escolha uma senha que você ainda não usou."
          eyebrow="Proteja sua conta"
          title="Crie uma nova senha"
        />
        <View style={styles.fields}>
          <View style={styles.field}>
            <FormField
              autoCapitalize="none"
              autoComplete="new-password"
              error={errors.newPassword}
              label="Nova senha"
              onChangeText={(value) => {
                setNewPassword(value);
                if (errors.newPassword) setErrors((current) => ({ ...current, newPassword: undefined }));
              }}
              placeholder="Digite a nova senha"
              secureTextEntry
              value={newPassword}
            />
            {/* Os requisitos que faltam aparecem enquanto se digita
                (TASK-AUTH-020). */}
            {!errors.newPassword ? <PasswordRequirements value={newPassword} /> : null}
          </View>
          <FormField
            autoCapitalize="none"
            autoComplete="new-password"
            error={errors.confirmation}
            label="Confirmar nova senha"
            onChangeText={(value) => {
              setConfirmation(value);
              if (errors.confirmation) setErrors((current) => ({ ...current, confirmation: undefined }));
            }}
            onSubmitEditing={handleSubmit}
            placeholder="Digite a senha de novo"
            secureTextEntry
            value={confirmation}
          />
        </View>
        <Button
          label="Criar nova senha"
          onPress={handleSubmit}
          size={BUTTON_SIZES.LARGE}
          style={styles.submit}
        />
      </View>

      <LoadingOverlay accessibilityLabel="Criando nova senha" visible={isSubmitting} />

      <AppModal
        description={dialog?.description}
        iconName="error"
        onRequestClose={() => {
          const leave = dialog?.type === NEW_PASSWORD_FEEDBACK.SESSION_ENDED;
          setDialog(null);
          if (leave) leaveToLogin();
        }}
        primaryAction={{ label: dialog?.actionLabel ?? "Fechar" }}
        title={dialog?.title}
        visible={Boolean(dialog)}
      />
    </FirstAccessLayout>
  );
}

const styles = StyleSheet.create({
  container: { gap: 20 },
  fields: { marginTop: -20, gap: 20 },
  field: { gap: 8 },
  submit: { marginTop: 8, borderRadius: 14 },
});
