import { Stack, router } from "expo-router";
import { useCallback, useMemo, useRef, useState } from "react";
import { StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import DiscardChangesModal from "@/components/ui/DiscardChangesModal";
import InlineAlert, { ALERT_APPEARANCES, ALERT_TONES } from "@/components/ui/InlineAlert";
import SkeletonList from "@/components/ui/SkeletonList";
import InvitationForm from "@/features/users/components/InvitationForm";
import InvitationSent from "@/features/users/components/InvitationSent";
import { LoadErrorState } from "@/features/users/components/LoadStates";
import OfflineRetryBanner from "@/features/users/components/OfflineRetryBanner";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import { findInactiveUserId } from "@/features/users/inactive-user-lookup";
import {
  EMPTY_INVITATION_VALUES,
  INVITATION_FEEDBACK,
  applyInvitationScope,
  changeInvitationField,
  clearChangedFieldErrors,
  getInvitationChoices,
  getInvitationErrorFeedback,
  isInvitationDirty,
  normalizeEmail,
  requiresAdmissionYearConfirmation,
  toInvitationInput,
  validateInvitationForm,
} from "@/features/users/invitation-form-model";
import { resolveInvitationScope } from "@/features/users/invitation-scope";
import {
  OPTIONS_STATE,
  OPTIONS_TEXTS,
  getEmptyOptionFields,
  getOptionsState,
} from "@/features/users/structure-options-state";
import useServiceContext from "@/features/users/useServiceContext";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getInvitationOptions, inviteUser } from "@/services/users/users-service";
import { colors, fontVariants } from "@/theme";

const DIALOG = Object.freeze({
  CONFIRM_YEAR: "confirm-year",
  DISCARD: "discard",
  FORBIDDEN: "forbidden",
});

/** Erros de validação local no formato que o formulário consome. */
function toFieldErrors(messages) {
  return Object.fromEntries(
    Object.entries(messages).map(([field, message]) => [field, { message }]),
  );
}

export default function InviteUserScreen() {
  const context = useServiceContext();
  const {
    permissions,
    grants,
    link,
    isLoaded: hasPermissions,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useUserPermissionsState();
  const {
    data: options,
    error: optionsError,
    isLoading: isLoadingOptions,
    reload: reloadOptions,
  } = useServiceLoad(useCallback(() => getInvitationOptions(context), [context]));
  const optionsState = getOptionsState({
    data: options,
    error: optionsError,
    isLoading: isLoadingOptions,
  });
  const canInvite = permissions.includes(PERMISSIONS.USERS_INVITATIONS_CREATE);
  // Sem `users.invitations.create`, ou com o 403 de `getInvitationOptions` ao
  // abrir, a tela mostra o "Sem permissão" do USR 15.22 (SPEC-019, H2.6).
  const isForbidden =
    hasPermissions &&
    !permissionsFailed &&
    (!canInvite || optionsState === OPTIONS_STATE.FORBIDDEN);
  // "Vincular perfis ao cargo" só para quem pode gravar os perfis do cargo
  // (seção 5.6 da especificação de UX/UI de Usuários).
  const canUpdateJobTitleRoles = permissions.includes(PERMISSIONS.JOB_TITLE_ROLES_UPDATE);
  // O que o escopo fixa nasce preenchido e travado.
  const scope = useMemo(
    () => resolveInvitationScope(grants, link, options?.scope) ?? {},
    [grants, link, options],
  );
  const initialValues = useMemo(
    () => applyInvitationScope(EMPTY_INVITATION_VALUES, scope),
    [scope],
  );
  // `null` enquanto nada foi digitado: o formulário mostra `initialValues`.
  const [editedValues, setEditedValues] = useState(null);
  const values = editedValues ?? initialValues;
  const [errors, setErrors] = useState({});
  // Envio que não chegou ou não foi aceito, com os dados daquele envio.
  const [failure, setFailure] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  // A tela só bloqueia na renderização seguinte; a trava segura o toque duplo.
  const isSendingRef = useRef(false);
  const [dialog, setDialog] = useState(null);
  const [invitedUser, setInvitedUser] = useState(null);
  // Id do usuário inativo de cada e-mail recusado (SPEC-016, research D9). Pelo
  // e-mail, a resposta de uma busca anterior não vale para outro endereço.
  const [inactiveUserIds, setInactiveUserIds] = useState({});

  const inactiveUserId = inactiveUserIds[normalizeEmail(values.email)];
  // As opções carregam dentro do formulário (USR 19.05); só as permissões
  // seguram a tela inteira.
  const isLoading = !hasPermissions;
  const showsForm = !isLoading && canInvite && !isForbidden && !invitedUser;
  const isOffline = failure?.type === INVITATION_FEEDBACK.OFFLINE;
  const hasChanges = !invitedUser && isInvitationDirty(values, initialValues);

  const backToUsers = useLeave("/users");

  const handleCancel = useCallback(() => {
    if (isSubmitting) return;

    if (hasChanges) setDialog(DIALOG.DISCARD);
    else backToUsers();
  }, [backToUsers, hasChanges, isSubmitting]);

  useHardwareBackAction(handleCancel);

  function handleChange(field, value) {
    if (isSubmitting) return;

    const previous = values;
    const next = changeInvitationField(previous, field, value, scope);
    setEditedValues(next);
    setErrors((current) => clearChangedFieldErrors(current, field, previous, next));
  }

  // Não segura a tela: o aviso já aparece, e o botão "Reativar usuário" só vem
  // se o usuário for encontrado (USR 15.30).
  async function lookUpInactiveUser(email) {
    const id = await findInactiveUserId(email, { grants, context });
    if (id) setInactiveUserIds((current) => ({ ...current, [email]: id }));
  }

  async function sendInvitation() {
    if (isSendingRef.current) return;
    isSendingRef.current = true;

    setDialog(null);
    setIsSubmitting(true);
    setFailure(null);

    try {
      setInvitedUser(await inviteUser(toInvitationInput(values), context));
    } catch (error) {
      const { property, sector } = getInvitationChoices(options?.properties ?? [], values);
      const feedback = getInvitationErrorFeedback(error, {
        propertyName: property?.name,
        sectorName: sector?.name,
      });

      if (feedback.type === INVITATION_FEEDBACK.FIELD) {
        setErrors({ [feedback.field]: feedback });
        if (feedback.showReactivateAction) lookUpInactiveUser(normalizeEmail(values.email));
      } else if (feedback.type === INVITATION_FEEDBACK.FORBIDDEN) {
        setDialog(DIALOG.FORBIDDEN);
      } else {
        setFailure({ type: feedback.type, values });
      }
    } finally {
      isSendingRef.current = false;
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

  // Sem edição, repete os mesmos dados, sem pedir de novo a confirmação do ano
  // (SPEC-015, research D12). Com edição, é um envio novo.
  function handleRetry() {
    if (failure?.values === values) sendInvitation();
    else handleSubmit();
  }

  function handleInviteAnother() {
    setInvitedUser(null);
    setEditedValues(null);
    setErrors({});
    setFailure(null);
  }

  function renderBody() {
    if (isLoading) return <SkeletonList count={1} label="Carregando formulário…" lines={5} />;

    if (isForbidden) return null;

    if (!canInvite) {
      return (
        <LoadErrorState onRetry={reloadPermissions} title="Não foi possível carregar o formulário" />
      );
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
        {/* Opções que não chegaram (USR 19.06 e 19.07). */}
        {optionsState === OPTIONS_STATE.OFFLINE ? (
          <OfflineRetryBanner message={OPTIONS_TEXTS.invitation.offline} onRetry={reloadOptions} />
        ) : optionsState === OPTIONS_STATE.UNAVAILABLE ? (
          <InlineAlert
            action={{ label: "Tentar novamente", onPress: reloadOptions }}
            appearance={ALERT_APPEARANCES.USERS}
            description={OPTIONS_TEXTS.invitation.unavailableDescription}
            title={OPTIONS_TEXTS.invitation.unavailableTitle}
            tone={ALERT_TONES.DANGER}
          />
        ) : null}

        {isOffline ? (
          <OfflineRetryBanner
            message="Sem internet. O convite não foi enviado. O que você preencheu continua aqui."
            onRetry={handleRetry}
          />
        ) : failure ? (
          <InlineAlert
            action={{ label: "Tentar novamente", onPress: handleRetry }}
            appearance={ALERT_APPEARANCES.USERS}
            description="O convite não foi enviado. O que você preencheu continua aqui."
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
          onReactivateInactive={
            inactiveUserId ? () => router.push(`/users/${inactiveUserId}`) : undefined
          }
          options={options}
          optionsState={optionsState}
          scope={scope}
          values={values}
        />
      </>
    );
  }

  // Sem as opções, ou com um campo sem opção no alcance, não há como enviar
  // (USR 19.05 a 19.07 e 19.22).
  const hasEmptyOptionField =
    optionsState === OPTIONS_STATE.READY &&
    Object.keys(getEmptyOptionFields(getInvitationChoices(options.properties, values), values))
      .length > 0;
  const isSendBlocked =
    isSubmitting || isOffline || optionsState !== OPTIONS_STATE.READY || hasEmptyOptionField;
  const footer = showsForm ? (
    <View style={styles.actions}>
      <Button
        buttonStyle={BUTTON_STYLES.CLEAR}
        disabled={isSubmitting}
        label="Cancelar"
        onPress={handleCancel}
        size={BUTTON_SIZES.LARGE}
        style={[styles.cancel, isSubmitting && styles.disabled]}
        textStyle={[styles.actionText, isSubmitting && styles.disabledText]}
      />
      <Button
        accessibilityState={{ busy: isSubmitting, disabled: isSendBlocked }}
        disabled={isSendBlocked}
        label={isSubmitting ? "Enviando convite…" : "Enviar convite"}
        onPress={handleSubmit}
        size={BUTTON_SIZES.LARGE}
        style={[styles.send, isSendBlocked && [styles.disabled, styles.sendDisabled]]}
        textStyle={[styles.actionText, isSendBlocked && styles.disabledText]}
      />
    </View>
  ) : null;

  const overlays = (
    <>
      <AppModal
        description={`O colaborador ${normalizeEmail(values.email)} será convidado com admissão em ${values.admissionDate}, um ano diferente do atual. Confira antes de enviar.`}
        iconBackgroundColor={colors.wireframe.stateWarningSurface}
        iconColor={colors.wireframe.stateWarningIcon}
        iconName="calendar"
        iconSize={32}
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
        variant="frame"
        visible={dialog === DIALOG.CONFIRM_YEAR}
      />

      <DiscardChangesModal
        description="Você fez alterações que ainda não foram salvas no convite. Se sair agora, elas serão perdidas."
        destructive
        discardLabel="Sim, descartar"
        onClose={() => setDialog(null)}
        onDiscard={backToUsers}
        visible={dialog === DIALOG.DISCARD}
      />

      <AppModal
        description="Você não tem permissão para convidar colaboradores. Fale com o administrador do SURA."
        iconName="lock"
        onRequestClose={() => {
          setDialog(null);
          if (isForbidden) backToUsers();
        }}
        primaryAction={{ label: "Entendi" }}
        title="Sem permissão para esta ação"
        variant="frame"
        visible={dialog === DIALOG.FORBIDDEN || isForbidden}
      />
    </>
  );

  // O "Convite enviado!" ocupa a tela sem o cabeçalho (USR 15.33).
  const heading = invitedUser
    ? null
    : {
        onBack: handleCancel,
        revised: true,
        subtitle: "O colaborador recebe um e-mail para criar a conta.",
        title: "Convidar colaborador",
      };

  return (
    <>
      {/* O gesto de voltar do iOS sairia sem a confirmação de descartar, ou no
          meio do envio (SPEC-015, research D17). */}
      <Stack.Screen options={{ gestureEnabled: !hasChanges && !isSubmitting }} />
      <UsersScreenFrame {...heading} footer={footer} keyboardAware overlays={overlays}>
        {renderBody()}
      </UsersScreenFrame>
    </>
  );
}

const styles = StyleSheet.create({
  // "Barra de ação fixa" do USR 15.17 e, com o envio bloqueado, do USR 15.32.
  actions: { flexDirection: "row", gap: 12 },
  cancel: { paddingHorizontal: 12, borderRadius: 12 },
  send: { flex: 1, borderRadius: 12 },
  actionText: { ...fontVariants.inter.semiBold, lineHeight: 20 },
  disabled: { opacity: 1 },
  sendDisabled: {
    backgroundColor: colors.palette.grey[200],
    borderColor: colors.palette.grey[200],
  },
  disabledText: { color: colors.palette.grey[400] },
});
