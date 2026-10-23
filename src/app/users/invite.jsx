import { router } from "expo-router";
import { useCallback, useMemo, useState } from "react";
import { StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import DiscardChangesModal from "@/components/ui/DiscardChangesModal";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import SkeletonList from "@/components/ui/SkeletonList";
import InvitationForm from "@/features/users/components/InvitationForm";
import InvitationSent from "@/features/users/components/InvitationSent";
import { LoadErrorState } from "@/features/users/components/LoadStates";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import {
  EMPTY_INVITATION_VALUES,
  INVITATION_FEEDBACK,
  applyInvitationScope,
  changeInvitationField,
  getInvitationErrorFeedback,
  isInvitationDirty,
  normalizeEmail,
  requiresAdmissionYearConfirmation,
  toInvitationInput,
  validateInvitationForm,
} from "@/features/users/invitation-form-model";
import useServiceContext from "@/features/users/useServiceContext";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getInvitationOptions, inviteUser } from "@/services/users/users-service";

const DIALOG = Object.freeze({
  CONFIRM_YEAR: "confirm-year",
  DISCARD: "discard",
  FORBIDDEN: "forbidden",
});

/** Erros de validação local no formato que o formulário consome. */
function toFieldErrors(messages) {
  return Object.fromEntries(
    Object.entries(messages).map(([field, message]) => [field, { message, tone: "error" }]),
  );
}

export default function InviteUserScreen() {
  const context = useServiceContext();
  const { permissions, isLoading: isLoadingPermissions } = usePermissionsState();
  const {
    data: options,
    error: optionsError,
    isLoading: isLoadingOptions,
    reload: reloadOptions,
  } = useServiceLoad(useCallback(() => getInvitationOptions(context), [context]));
  // "Sem permissão" só pela permissão de convite. No modo real, as opções vêm
  // de Estrutura Organizacional, e um `FORBIDDEN` delas, com a permissão de
  // convite, é erro de carregamento do formulário.
  const isForbidden =
    !isLoadingPermissions && !permissions.includes(PERMISSIONS.USERS_INVITATIONS_CREATE);
  // "Vincular perfis ao cargo" só para quem pode gravar os perfis do cargo
  // (seção 5.6 da especificação de UX/UI de Usuários).
  const canUpdateJobTitleRoles = permissions.includes(PERMISSIONS.JOB_TITLE_ROLES_UPDATE);
  // O escopo vem junto com as opções: o que ele fixa nasce preenchido.
  const initialValues = useMemo(
    () => applyInvitationScope(EMPTY_INVITATION_VALUES, options?.scope),
    [options],
  );
  // `null` enquanto nada foi digitado: o formulário mostra `initialValues`.
  const [editedValues, setEditedValues] = useState(null);
  const values = editedValues ?? initialValues;
  const [errors, setErrors] = useState({});
  const [sendFailed, setSendFailed] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dialog, setDialog] = useState(null);
  const [invitedUser, setInvitedUser] = useState(null);

  const backToUsers = useLeave("/users");

  const handleCancel = useCallback(() => {
    if (isSubmitting) return;

    if (!invitedUser && isInvitationDirty(values, initialValues)) setDialog(DIALOG.DISCARD);
    else backToUsers();
  }, [backToUsers, initialValues, invitedUser, isSubmitting, values]);

  useHardwareBackAction(handleCancel);

  function handleChange(field, value) {
    setEditedValues((current) =>
      changeInvitationField(current ?? initialValues, field, value, options?.scope),
    );
    setErrors((current) => {
      if (!current[field]) return current;
      const { [field]: _removed, ...rest } = current;
      return rest;
    });
  }

  async function sendInvitation() {
    setDialog(null);
    setIsSubmitting(true);
    setSendFailed(false);

    try {
      setInvitedUser(await inviteUser(toInvitationInput(values), context));
    } catch (error) {
      const feedback = getInvitationErrorFeedback(error);

      if (feedback.type === INVITATION_FEEDBACK.FIELD) {
        setErrors({ [feedback.field]: feedback });
      } else if (feedback.type === INVITATION_FEEDBACK.FORBIDDEN) {
        setDialog(DIALOG.FORBIDDEN);
      } else {
        // Os dados ficam no formulário, e o botão passa a "Tentar novamente".
        setSendFailed(true);
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleSubmit() {
    if (isSubmitting) return;

    const fieldErrors = validateInvitationForm(values);
    setErrors(toFieldErrors(fieldErrors));
    if (Object.keys(fieldErrors).length > 0) return;

    if (requiresAdmissionYearConfirmation(values.admissionDate)) {
      setDialog(DIALOG.CONFIRM_YEAR);
      return;
    }

    sendInvitation();
  }

  function handleInviteAnother() {
    setInvitedUser(null);
    setEditedValues(null);
    setErrors({});
    setSendFailed(false);
  }

  function renderBody() {
    if (isLoadingOptions || isLoadingPermissions) {
      return <SkeletonList count={1} label="Carregando formulário…" lines={5} />;
    }

    if (isForbidden) return null;

    if (optionsError) {
      return <LoadErrorState onRetry={reloadOptions} title="Não foi possível carregar o formulário" />;
    }

    if (invitedUser) {
      return (
        <InvitationSent
          invitedUser={invitedUser}
          onBackToUsers={backToUsers}
          onInviteAnother={handleInviteAnother}
        />
      );
    }

    return (
      <>
        {sendFailed ? (
          <InlineAlert
            description="Verifique sua conexão e tente novamente. Os dados foram mantidos."
            title="Não foi possível enviar o convite"
            tone={ALERT_TONES.DANGER}
          />
        ) : null}

        <InvitationForm
          disabled={isSubmitting}
          errors={errors}
          onChange={handleChange}
          onOpenJobTitleRoles={
            canUpdateJobTitleRoles && values.jobTitleId
              ? () => router.push(`/links/job-titles/${values.jobTitleId}`)
              : undefined
          }
          onOpenPendingInvitations={() => router.push("/users/invitations")}
          options={options}
          values={values}
        />

        <View style={styles.actions}>
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            disabled={isSubmitting}
            label="Cancelar"
            onPress={handleCancel}
            size={BUTTON_SIZES.LARGE}
            style={styles.actionButton}
          />
          <Button
            accessibilityState={{ busy: isSubmitting, disabled: isSubmitting }}
            disabled={isSubmitting}
            label={
              isSubmitting ? "Enviando convite…" : sendFailed ? "Tentar novamente" : "Enviar convite"
            }
            onPress={handleSubmit}
            size={BUTTON_SIZES.LARGE}
            style={styles.actionButton}
          />
        </View>
      </>
    );
  }

  const overlays = (
    <>
      <AppModal
        description={`O colaborador ${normalizeEmail(values.email)} será convidado com admissão em ${values.admissionDate}. Confira antes de enviar.`}
        iconName="alert"
        onRequestClose={() => setDialog(null)}
        primaryAction={{
          closeOnPress: false,
          label: "Confirmar e enviar",
          onPress: () => {
            sendInvitation();
          },
        }}
        secondaryAction={{ label: "Revisar data" }}
        title="Confirmar data de admissão"
        visible={dialog === DIALOG.CONFIRM_YEAR}
      />

      <DiscardChangesModal
        onClose={() => setDialog(null)}
        onDiscard={backToUsers}
        visible={dialog === DIALOG.DISCARD}
      />

      <AppModal
        description="Seu perfil não permite convidar colaboradores. Fale com o administrador do SURA."
        iconName="lock"
        onRequestClose={() => {
          setDialog(null);
          if (isForbidden) backToUsers();
        }}
        primaryAction={{ label: "Entendi" }}
        title="Sem permissão para esta ação"
        visible={dialog === DIALOG.FORBIDDEN || isForbidden}
      />
    </>
  );

  return (
    <UsersScreenFrame
      keyboardAware
      onBack={handleCancel}
      overlays={overlays}
      subtitle="Enviaremos um convite por e-mail para o colaborador criar o acesso."
      title="Convidar colaborador"
    >
      {renderBody()}
    </UsersScreenFrame>
  );
}

const styles = StyleSheet.create({
  actions: { flexDirection: "row", gap: 12 },
  actionButton: { flex: 1, borderRadius: 8 },
});
