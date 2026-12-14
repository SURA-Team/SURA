import { Stack, router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useMemo, useRef, useState } from "react";
import { StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import DiscardChangesModal from "@/components/ui/DiscardChangesModal";
import SkeletonList from "@/components/ui/SkeletonList";
import { showTaskNotice } from "@/features/tasks/task-notice";
import { LoadErrorState } from "@/features/users/components/LoadStates";
import ReactivationForm from "@/features/users/components/ReactivationForm";
import { UserNotFoundState } from "@/features/users/components/UserDetailStates";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import { getDisplayName } from "@/features/users/user-presentation";
import {
  EMPTY_REACTIVATION_FORM,
  REACTIVATION_OUTCOME,
  changeReactivationField,
  clearReactivationErrors,
  confirmReactivation,
  getConfirmationTexts,
  getReactivatedNotice,
  getReactivationChoices,
  getReactivationOutcome,
  isReactivationDirty,
  toReactivationInput,
  validateReactivation,
} from "@/features/users/user-reactivation";
import useServiceContext from "@/features/users/useServiceContext";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { rolesKeyOf, usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getReactivationOptions, getUser, reactivateUser } from "@/services/users/users-service";
import { colors, fontVariants } from "@/theme";

const DIALOG = Object.freeze({ CONFIRM: "confirm", DISCARD: "discard" });

/**
 * Contexto que só muda com o conteúdo: a renovação do token traz um `user` novo
 * com os mesmos papéis, e recarregar a tela apagaria o que foi escolhido.
 */
function useStableServiceContext() {
  const { roles, userId } = useServiceContext();
  const rolesKey = rolesKeyOf(roles);

  return useMemo(
    () => ({ roles: JSON.parse(rolesKey) ?? undefined, userId }),
    [rolesKey, userId],
  );
}

/** "Reativar usuário" (SPEC-016, história 1; USR 16.04 a 16.09 e 16.14). */
export default function ReactivateUserScreen() {
  const { id } = useLocalSearchParams();
  const userId = Array.isArray(id) ? id[0] : id;
  const context = useStableServiceContext();
  const {
    permissions,
    isLoading: isLoadingPermissions,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = usePermissionsState();
  const canReactivate = permissions.includes(PERMISSIONS.USERS_REACTIVATE);
  const canUpdateJobTitleRoles = permissions.includes(PERMISSIONS.JOB_TITLE_ROLES_UPDATE);
  const {
    data: user,
    error: userError,
    isLoading: isLoadingUser,
    reload: reloadUser,
  } = useServiceLoad(
    useCallback(() => getUser(userId, context), [context, userId]),
    { enabled: canReactivate },
  );
  const {
    data: options,
    error: optionsError,
    isLoading: isLoadingOptions,
    reload: reloadOptions,
  } = useServiceLoad(
    useCallback(() => getReactivationOptions(context), [context]),
    { enabled: canReactivate },
  );

  const [form, setForm] = useState(EMPTY_REACTIVATION_FORM);
  const [errors, setErrors] = useState({});
  const [dialog, setDialog] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  // O servidor não achou mais o usuário no envio.
  const [isMissing, setIsMissing] = useState(false);
  // A tela só bloqueia na renderização seguinte; a trava segura o toque duplo.
  const isSendingRef = useRef(false);

  const isLoading = isLoadingPermissions || (canReactivate && (isLoadingUser || isLoadingOptions));
  // `USER_NOT_FOUND` e `FORBIDDEN` (fora do escopo) não se distinguem.
  const isNotFound =
    isMissing || Boolean(userError && ["USER_NOT_FOUND", "FORBIDDEN"].includes(userError.code));
  const showsForm =
    !isLoading && !permissionsFailed && canReactivate && !isNotFound && !userError && !optionsError;
  const hasChanges = showsForm && isReactivationDirty(form);

  const backToDetails = useLeave(`/users/${userId}`);

  const handleCancel = useCallback(() => {
    if (isSubmitting) return;

    if (hasChanges) setDialog(DIALOG.DISCARD);
    else backToDetails();
  }, [backToDetails, hasChanges, isSubmitting]);

  useHardwareBackAction(handleCancel);

  // A resposta pode chegar com outra tela aberta por cima, pelo menu: voltar ali
  // fecharia a tela errada. A saída espera o formulário estar de novo à frente;
  // se ele já foi fechado, não acontece.
  const isFocusedRef = useRef(false);
  const pendingExitRef = useRef(null);
  const leaveReactivated = useCallback(() => {
    const notice = pendingExitRef.current;
    if (!notice || !isFocusedRef.current) return;

    pendingExitRef.current = null;
    showTaskNotice(notice);
    backToDetails();
  }, [backToDetails]);

  useFocusEffect(
    useCallback(() => {
      isFocusedRef.current = true;
      leaveReactivated();

      return () => {
        isFocusedRef.current = false;
      };
    }, [leaveReactivated]),
  );

  function handleChange(field, value) {
    if (isSubmitting) return;

    const next = changeReactivationField(form, field, value);
    setForm(next);
    setErrors((current) => clearReactivationErrors(current, field, form, next));
  }

  function handleReactivatePress() {
    if (isSubmitting) return;

    const messages = validateReactivation(form);
    setErrors(
      Object.fromEntries(Object.entries(messages).map(([field, message]) => [field, { message }])),
    );
    if (Object.keys(messages).length === 0) setDialog(DIALOG.CONFIRM);
  }

  // Só a resposta de sucesso mostra a reativação como concluída. Os pop-ups e a
  // faixa das demais recusas (USR 16.12, 16.13, 16.15 e 16.16) são da história 2.
  async function sendReactivation() {
    if (isSendingRef.current) return;
    isSendingRef.current = true;

    const confirmed = confirmReactivation(form);
    setForm(confirmed);
    setDialog(null);
    setIsSubmitting(true);

    try {
      await reactivateUser(
        userId,
        toReactivationInput(confirmed),
        confirmed.idempotencyKey,
        context,
      );
    } catch (error) {
      const { property, sector } = getReactivationChoices(options.properties, confirmed);
      const outcome = getReactivationOutcome(error, user, {
        propertyName: property?.name,
        sectorName: sector?.name,
      });

      if (outcome.type === REACTIVATION_OUTCOME.FIELD) setErrors({ [outcome.field]: outcome });
      if (outcome.type === REACTIVATION_OUTCOME.NOT_FOUND) setIsMissing(true);
      if (outcome.renewKey) setForm({ ...confirmed, idempotencyKey: null });

      isSendingRef.current = false;
      setIsSubmitting(false);
      return;
    }

    // O envio continua travado: nada mais pode ser tocado até a tela sair.
    pendingExitRef.current = getReactivatedNotice(user);
    leaveReactivated();
  }

  function renderBody() {
    if (isLoading) return <SkeletonList count={2} label="Carregando usuário…" />;

    if (isNotFound) return <UserNotFoundState onBack={() => router.replace("/users")} />;

    if (permissionsFailed || userError) {
      return (
        <LoadErrorState
          onRetry={permissionsFailed ? reloadPermissions : reloadUser}
          title="Não foi possível carregar o usuário"
        />
      );
    }

    if (optionsError) {
      return (
        <LoadErrorState onRetry={reloadOptions} title="Não foi possível carregar o formulário" />
      );
    }

    // Sem `users.users.reactivate`: o pop-up do USR 16.15 é da história 2.
    if (!canReactivate) return null;

    return (
      <ReactivationForm
        disabled={isSubmitting}
        errors={errors}
        form={form}
        onChange={handleChange}
        onOpenJobTitleRoles={
          canUpdateJobTitleRoles
            ? () => router.push(`/links/job-titles/${form.jobTitleId}`)
            : undefined
        }
        options={options}
        user={user}
      />
    );
  }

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
        accessibilityState={{ busy: isSubmitting, disabled: isSubmitting }}
        disabled={isSubmitting}
        label={isSubmitting ? "Reativando…" : "Reativar usuário"}
        onPress={handleReactivatePress}
        size={BUTTON_SIZES.LARGE}
        style={[styles.send, isSubmitting && [styles.disabled, styles.sendDisabled]]}
        textStyle={[styles.actionText, isSubmitting && styles.disabledText]}
      />
    </View>
  ) : null;

  const confirmation = getConfirmationTexts(
    user,
    getReactivationChoices(options?.properties, form),
  );

  const overlays = (
    <>
      <AppModal
        description={confirmation.description}
        iconColor={colors.brand.primary}
        iconName="refresh"
        onRequestClose={() => setDialog(null)}
        primaryAction={{
          closeOnPress: false,
          label: "Sim, reativar",
          // Sem devolver a promessa: o andamento aparece no botão da tela
          // ("Reativando…"), e não no pop-up, que fecha na hora.
          onPress: () => {
            sendReactivation();
          },
        }}
        secondaryAction={{ label: "Revisar" }}
        title={confirmation.title}
        variant="frame"
        visible={dialog === DIALOG.CONFIRM}
      />

      <DiscardChangesModal
        description="O que você escolheu será perdido."
        destructive
        discardLabel="Sim, descartar"
        onClose={() => setDialog(null)}
        onDiscard={backToDetails}
        visible={dialog === DIALOG.DISCARD}
      />
    </>
  );

  return (
    <>
      {/* O gesto de voltar do iOS sairia sem a confirmação de descartar, ou no
          meio do envio (SPEC-015, research D17). */}
      <Stack.Screen options={{ gestureEnabled: !hasChanges && !isSubmitting }} />
      <UsersScreenFrame
        footer={footer}
        onBack={handleCancel}
        overlays={overlays}
        revised
        subtitle={`Escolha onde ${getDisplayName(user) || "a pessoa"} vai trabalhar.`}
        title="Reativar usuário"
      >
        {renderBody()}
      </UsersScreenFrame>
    </>
  );
}

// "Barra de ação fixa" dos USR 16.04 e 16.08.
const styles = StyleSheet.create({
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
