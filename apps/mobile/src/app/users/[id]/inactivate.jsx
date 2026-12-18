import { Stack, router, useLocalSearchParams } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import { avatarColor } from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import DiscardChangesModal from "@/components/ui/DiscardChangesModal";
import FormSection from "@/components/ui/FormSection";
import SkeletonList from "@/components/ui/SkeletonList";
import TextField from "@/components/ui/TextField";
import { LoadErrorState, UserUnavailableState } from "@/features/users/components/LoadStates";
import NewPrimaryManagersField from "@/features/users/components/NewPrimaryManagersField";
import OfflineRetryBanner from "@/features/users/components/OfflineRetryBanner";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import {
  keepValidChoices,
  missingPrimaryChoices,
  toPrimaryManagers,
} from "@/features/users/new-primary-managers";
import {
  DIALOG_ACTION,
  FORBIDDEN_DIALOG,
  INACTIVATION_OUTCOME,
  OFFLINE_MESSAGE,
  getConfirmationTexts,
  getDoneTexts,
  getInactivationOutcome,
  validateInactivationReason,
} from "@/features/users/user-inactivation";
import {
  describeJobAndSector,
  getDisplayName,
  getInitials,
  getUserStatusPresentation,
} from "@/features/users/user-presentation";
import useServiceContext from "@/features/users/useServiceContext";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getUserFilterOptions, getUser, inactivateUser } from "@/services/users/users-service";
import { colors, fontVariants } from "@/theme";

// Pop-ups do fluxo. Só um fica aberto por vez; o desfecho de uma recusa fica
// em `outcomeDialog`.
const DIALOG = Object.freeze({
  CONFIRM: "confirm",
  DISCARD: "discard",
  DONE: "done",
});

/** Nomes das propriedades recusadas, para o texto do último responsável. */
async function resolvePropertyNames(propertyIds = []) {
  if (!propertyIds.length) return [];

  try {
    const { properties } = await getUserFilterOptions();

    return propertyIds
      .map((id) => properties.find((property) => property.id === id)?.name)
      .filter(Boolean);
  } catch {
    return [];
  }
}

/** Iniciais, nome e "Cargo • Setor • Situação" (USR 15.44). */
function UserSummary({ user }) {
  const meta = [describeJobAndSector(user, " • "), getUserStatusPresentation(user.status).label]
    .filter(Boolean)
    .join(" • ");

  return (
    <View style={styles.summary}>
      <View
        accessibilityElementsHidden
        importantForAccessibility="no-hide-descendants"
        style={[
          styles.avatar,
          { backgroundColor: user.name ? avatarColor(user.name) : colors.palette.grey[500] },
        ]}
      >
        <Text style={styles.initials}>{getInitials(user)}</Text>
      </View>
      <View style={styles.summaryTexts}>
        <Text style={styles.summaryName}>{getDisplayName(user)}</Text>
        <Text style={styles.summaryMeta}>{meta}</Text>
      </View>
    </View>
  );
}

export default function InactivateUserScreen() {
  const { id } = useLocalSearchParams();
  const userId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const {
    permissions,
    isLoading: isLoadingPermissions,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = usePermissionsState();
  const canInactivate = permissions.includes(PERMISSIONS.USERS_INACTIVATE);
  const isForbidden = !isLoadingPermissions && !permissionsFailed && !canInactivate;
  const {
    data: loadedUser,
    error: loadError,
    isLoading: isLoadingUser,
    reload: reloadUser,
  } = useServiceLoad(useCallback(() => getUser(userId, context), [context, userId]));
  const [inactivatedUser, setInactivatedUser] = useState(null);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  // A tela só bloqueia na renderização seguinte; a trava segura o toque duplo.
  const isSendingRef = useRef(false);
  // Envio que não saiu por falta de conexão, com os dados daquele envio.
  const [offlineAttempt, setOfflineAttempt] = useState(null);
  // O servidor não achou mais o usuário no envio.
  const [isMissing, setIsMissing] = useState(false);
  const [dialog, setDialog] = useState(null);
  const [outcomeDialog, setOutcomeDialog] = useState(null);
  // Escolha do novo principal (SPEC-013, research D12): os blocos só existem
  // depois do 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` do primeiro envio.
  const [primaryBlocks, setPrimaryBlocks] = useState(null);
  const [primaryChoices, setPrimaryChoices] = useState({});
  const [showPrimaryErrors, setShowPrimaryErrors] = useState(false);
  const user = inactivatedUser ?? loadedUser;
  const isUnavailable =
    isMissing || (loadError && ["USER_NOT_FOUND", "FORBIDDEN"].includes(loadError.code));
  const showsForm = Boolean(user) && !loadError && !isMissing && !permissionsFailed;
  const hasChanges =
    !inactivatedUser &&
    !isMissing &&
    Boolean(reason.trim() || Object.keys(primaryChoices).length);

  const backToDetails = useLeave(`/users/${userId}`);
  const backToUsers = useCallback(() => router.dismissTo("/users"), []);

  const handleCancel = useCallback(() => {
    if (isSubmitting) return;

    if (hasChanges) setDialog(DIALOG.DISCARD);
    else backToDetails();
  }, [backToDetails, hasChanges, isSubmitting]);

  useHardwareBackAction(handleCancel);

  function handleInactivatePress() {
    if (isSubmitting) return;

    const error = validateInactivationReason(reason);
    const missingPrimary = primaryBlocks ? missingPrimaryChoices(primaryBlocks, primaryChoices) : [];

    setReasonError(error);
    // Sem o novo principal de cada propriedade, nem pede confirmação (USR 15.57).
    if (missingPrimary.length) setShowPrimaryErrors(true);
    if (!error && !missingPrimary.length) setDialog(DIALOG.CONFIRM);
  }

  function choosePrimary(propertyId, managerId) {
    setPrimaryChoices((current) => ({ ...current, [propertyId]: managerId }));
  }

  function showOutcome(outcome) {
    switch (outcome.type) {
      case INACTIVATION_OUTCOME.FIELD:
        setReasonError(outcome.message);
        break;
      case INACTIVATION_OUTCOME.OFFLINE:
        setOfflineAttempt({ reason, primaryChoices });
        break;
      case INACTIVATION_OUTCOME.NOT_FOUND:
        setIsMissing(true);
        break;
      case INACTIVATION_OUTCOME.PRIMARY_CHOICE:
        // O motivo fica; o bloco aparece sem ninguém escolhido, com a mensagem
        // do USR 15.57. Quem já foi escolhido e continua valendo fica.
        setPrimaryBlocks(outcome.blocks);
        setPrimaryChoices((current) => keepValidChoices(outcome.blocks, current));
        setShowPrimaryErrors(true);
        break;
      case INACTIVATION_OUTCOME.PRIMARY_RESET:
        setPrimaryBlocks(null);
        setPrimaryChoices({});
        setShowPrimaryErrors(false);
        setOutcomeDialog(outcome.dialog);
        break;
      default:
        setOutcomeDialog(outcome.dialog);
    }
  }

  // A inativação só é enviada depois da confirmação, e só aparece como
  // concluída depois da resposta de sucesso.
  async function sendInactivation() {
    if (isSendingRef.current) return;
    isSendingRef.current = true;

    setDialog(null);
    setOutcomeDialog(null);
    setOfflineAttempt(null);
    setIsSubmitting(true);

    try {
      const primaryManagers = primaryBlocks ? toPrimaryManagers(primaryBlocks, primaryChoices) : null;
      setInactivatedUser(
        await inactivateUser(userId, { reason, ...(primaryManagers ? { primaryManagers } : {}) }, context),
      );
      setDialog(DIALOG.DONE);
    } catch (error) {
      // Sem `details.properties` (SPEC-013, research D11), os nomes vêm das opções.
      const propertyNames = error?.details?.properties
        ? []
        : await resolvePropertyNames(error?.details?.propertyIds);

      showOutcome(getInactivationOutcome(error, user, { propertyNames, canInactivate }));
      // A permissão pode ter sido retirada com a tela aberta (research D10).
      if (error?.code === "FORBIDDEN") reloadPermissions();
    } finally {
      isSendingRef.current = false;
      setIsSubmitting(false);
    }
  }

  // Sem edição, repete os mesmos dados, sem pedir de novo a confirmação
  // (SPEC-015, research D12). Com edição, é um envio novo.
  function handleOfflineRetry() {
    const isSameAttempt =
      offlineAttempt?.reason === reason && offlineAttempt.primaryChoices === primaryChoices;

    if (isSameAttempt) sendInactivation();
    else handleInactivatePress();
  }

  function closeOutcome(dialogToClose) {
    setOutcomeDialog(null);
    if (dialogToClose?.action === DIALOG_ACTION.DETAILS) backToDetails();
  }

  function renderBody() {
    if (isUnavailable) return <UserUnavailableState onBack={() => router.replace("/users")} />;

    if (isLoadingUser) return <SkeletonList count={2} label="Carregando usuário…" />;

    if (!showsForm) {
      return (
        <LoadErrorState
          onRetry={loadError ? reloadUser : reloadPermissions}
          title="Não foi possível carregar o usuário"
        />
      );
    }

    return (
      <>
        {offlineAttempt ? (
          <OfflineRetryBanner message={OFFLINE_MESSAGE} onRetry={handleOfflineRetry} />
        ) : null}

        <UserSummary user={user} />

        {/* Antes do motivo, como no USR 15.56. */}
        {primaryBlocks ? (
          <NewPrimaryManagersField
            blocks={primaryBlocks}
            choices={primaryChoices}
            disabled={isSubmitting}
            onChoose={choosePrimary}
            showErrors={showPrimaryErrors}
            userName={getDisplayName(user)}
            verb="inativar"
          />
        ) : null}

        <FormSection
          description="Informe por que o acesso está sendo encerrado."
          title="Motivo da inativação"
        >
          <TextField
            editable={!isSubmitting}
            error={reasonError}
            label="Motivo"
            multiline
            onChangeText={(text) => {
              setReason(text);
              if (reasonError) setReasonError("");
            }}
            placeholder="Escreva o motivo. Ele fica no histórico."
            value={reason}
          />
        </FormSection>

        <Text style={styles.footnote}>A inativação será registrada no histórico do usuário.</Text>
      </>
    );
  }

  const isSendBlocked = isSubmitting || !canInactivate;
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
        buttonStyle={BUTTON_STYLES.DANGER}
        disabled={isSendBlocked}
        label={isSubmitting ? "Inativando…" : "Inativar usuário"}
        onPress={handleInactivatePress}
        size={BUTTON_SIZES.LARGE}
        style={[styles.inactivate, isSendBlocked && [styles.disabled, styles.inactivateDisabled]]}
        textStyle={[styles.actionText, isSendBlocked && styles.disabledText]}
      />
    </View>
  ) : null;

  const confirmation = getConfirmationTexts(user);
  const done = getDoneTexts(user);
  const isRetry = outcomeDialog?.action === DIALOG_ACTION.RETRY;

  const overlays = (
    <>
      <AppModal
        description={confirmation.description}
        iconName="alert"
        onRequestClose={() => setDialog(null)}
        primaryAction={{
          buttonStyle: BUTTON_STYLES.DANGER,
          closeOnPress: false,
          label: "Sim, inativar usuário",
          // Sem devolver a promessa: o andamento aparece no botão da tela
          // ("Inativando…"), e não no pop-up, que fecha na hora.
          onPress: () => {
            sendInactivation();
          },
        }}
        secondaryAction={{ label: "Manter ativo" }}
        title={confirmation.title}
        variant="frame"
        visible={dialog === DIALOG.CONFIRM}
      />

      <DiscardChangesModal
        description="O motivo que você escreveu será perdido."
        destructive
        discardLabel="Sim, descartar"
        onClose={() => setDialog(null)}
        onDiscard={backToDetails}
        visible={dialog === DIALOG.DISCARD}
      />

      <AppModal
        description={done.description}
        iconName="confirmed"
        onRequestClose={() => {
          setDialog(null);
          backToUsers();
        }}
        primaryAction={{ label: "Voltar para usuários" }}
        title={done.title}
        variant="frame"
        visible={dialog === DIALOG.DONE}
      />

      <AppModal
        description={outcomeDialog?.description}
        iconColor={outcomeDialog?.iconName === "info" ? colors.brand.primary : undefined}
        iconName={outcomeDialog?.iconName}
        onRequestClose={() => closeOutcome(outcomeDialog)}
        primaryAction={{
          closeOnPress: !isRetry,
          label: outcomeDialog?.actionLabel,
          onPress: isRetry
            ? () => {
                sendInactivation();
              }
            : undefined,
        }}
        secondaryAction={isRetry ? { label: "Fechar" } : undefined}
        title={outcomeDialog?.title}
        variant="frame"
        visible={Boolean(outcomeDialog)}
      />

      {/* Sem a permissão, a ação nem é oferecida no detalhe; quem chega aqui
          por outro caminho, ou a perde com a tela aberta, vê o USR 15.54. */}
      <AppModal
        description={FORBIDDEN_DIALOG.description}
        iconName={FORBIDDEN_DIALOG.iconName}
        onRequestClose={backToDetails}
        primaryAction={{ label: FORBIDDEN_DIALOG.actionLabel }}
        title={FORBIDDEN_DIALOG.title}
        variant="frame"
        visible={isForbidden && !outcomeDialog && !inactivatedUser}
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
        keyboardAware
        onBack={handleCancel}
        overlays={overlays}
        revised
        subtitle="O acesso será bloqueado, mas o histórico é mantido."
        title="Inativar usuário"
      >
        {renderBody()}
      </UsersScreenFrame>
    </>
  );
}

// Valores dos USR 15.44 a 15.48.
const styles = StyleSheet.create({
  summary: {
    paddingHorizontal: 14,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  avatar: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 20,
  },
  initials: {
    ...fontVariants.inter.semiBold,
    fontSize: 18,
    lineHeight: 28,
    color: colors.text.onBrand,
  },
  summaryTexts: { flex: 1, minWidth: 0, gap: 2 },
  summaryName: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.brand.deep,
  },
  summaryMeta: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  footnote: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  actions: { flexDirection: "row", gap: 12 },
  cancel: { paddingHorizontal: 12, borderRadius: 12 },
  inactivate: {
    flex: 1,
    borderRadius: 12,
    backgroundColor: colors.palette.red[700],
    borderColor: colors.palette.red[700],
  },
  actionText: { ...fontVariants.inter.semiBold, lineHeight: 20 },
  disabled: { opacity: 1 },
  inactivateDisabled: {
    backgroundColor: colors.palette.grey[200],
    borderColor: colors.palette.grey[200],
  },
  disabledText: { color: colors.palette.grey[400] },
});
