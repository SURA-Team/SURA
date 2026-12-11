import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import DiscardChangesModal from "@/components/ui/DiscardChangesModal";
import FormSection from "@/components/ui/FormSection";
import SkeletonList from "@/components/ui/SkeletonList";
import TextField from "@/components/ui/TextField";
import { UserUnavailableState } from "@/features/users/components/LoadStates";
import NewPrimaryManagersField from "@/features/users/components/NewPrimaryManagersField";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import {
  keepValidChoices,
  missingPrimaryChoices,
  toPrimaryManagers,
} from "@/features/users/new-primary-managers";
import {
  FORBIDDEN_DIALOG,
  INACTIVATION_OUTCOME,
  getInactivationOutcome,
  validateInactivationReason,
} from "@/features/users/user-inactivation";
import {
  describeJobAndSector,
  getDisplayName,
  getUserStatusPresentation,
} from "@/features/users/user-presentation";
import useServiceContext from "@/features/users/useServiceContext";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getUserFilterOptions, getUser, inactivateUser } from "@/services/users/users-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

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

export default function InactivateUserScreen() {
  const { id } = useLocalSearchParams();
  const userId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const { permissions, isLoading: isLoadingPermissions } = usePermissionsState();
  const canInactivate = permissions.includes(PERMISSIONS.USERS_INACTIVATE);
  const { data: loadedUser, error: loadError } = useServiceLoad(
    useCallback(() => getUser(userId, context), [context, userId]),
  );
  const [inactivatedUser, setInactivatedUser] = useState(null);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dialog, setDialog] = useState(null);
  const [outcomeDialog, setOutcomeDialog] = useState(null);
  // Escolha do novo principal (SPEC-013, research D12): os blocos só existem
  // depois do 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` do primeiro envio.
  const [primaryBlocks, setPrimaryBlocks] = useState(null);
  const [primaryChoices, setPrimaryChoices] = useState({});
  const [showPrimaryErrors, setShowPrimaryErrors] = useState(false);
  const user = inactivatedUser ?? loadedUser;

  const backToDetails = useLeave(`/users/${userId}`);

  const handleCancel = useCallback(() => {
    if (isSubmitting) return;

    if (reason.trim() || Object.keys(primaryChoices).length) setDialog(DIALOG.DISCARD);
    else backToDetails();
  }, [backToDetails, isSubmitting, primaryChoices, reason]);

  useHardwareBackAction(handleCancel);

  function handleInactivatePress() {
    const error = validateInactivationReason(reason);
    const missingPrimary = primaryBlocks ? missingPrimaryChoices(primaryBlocks, primaryChoices) : [];

    setReasonError(error);
    // Sem o novo principal de cada propriedade, nem pede confirmação (PROP 13.25).
    if (missingPrimary.length) setShowPrimaryErrors(true);
    if (!error && !missingPrimary.length) setDialog(DIALOG.CONFIRM);
  }

  function choosePrimary(propertyId, managerId) {
    setPrimaryChoices((current) => ({ ...current, [propertyId]: managerId }));
  }

  // A inativação só é enviada depois da confirmação, e só aparece como
  // concluída depois da resposta de sucesso.
  async function submitInactivation() {
    setDialog(null);
    setIsSubmitting(true);

    try {
      const primaryManagers = primaryBlocks ? toPrimaryManagers(primaryBlocks, primaryChoices) : null;
      setInactivatedUser(
        await inactivateUser(userId, { reason, ...(primaryManagers ? { primaryManagers } : {}) }, context),
      );
      setDialog(DIALOG.DONE);
    } catch (error) {
      // Sem `details.properties` (research D11), os nomes vêm das opções.
      const propertyNames = error?.details?.properties
        ? []
        : await resolvePropertyNames(error?.details?.propertyIds);
      const outcome = getInactivationOutcome(error, user, propertyNames);

      if (outcome.type === INACTIVATION_OUTCOME.FIELD) setReasonError(outcome.message);
      else if (outcome.type === INACTIVATION_OUTCOME.PRIMARY_CHOICE) {
        // O motivo fica; o bloco aparece sem ninguém escolhido, com a mensagem
        // de PROP 13.25. Quem já foi escolhido e continua valendo fica.
        setPrimaryBlocks(outcome.blocks);
        setPrimaryChoices((current) => keepValidChoices(outcome.blocks, current));
        setShowPrimaryErrors(true);
      } else if (outcome.type === INACTIVATION_OUTCOME.PRIMARY_RESET) {
        setPrimaryBlocks(null);
        setPrimaryChoices({});
        setShowPrimaryErrors(false);
        setOutcomeDialog(outcome.dialog);
      } else setOutcomeDialog(outcome.dialog);
    } finally {
      setIsSubmitting(false);
    }
  }

  function closeOutcome(dialogToClose) {
    setOutcomeDialog(null);
    if (dialogToClose?.action === "details") backToDetails();
  }

  const status = user ? getUserStatusPresentation(user.status) : null;
  const summaryLine = user
    ? [describeJobAndSector(user, " • "), status.label].filter(Boolean).join(" • ")
    : "";

  function renderBody() {
    if (loadError) return <UserUnavailableState onBack={() => router.replace("/users")} />;

    if (!user) return <SkeletonList count={2} label="Carregando usuário…" />;

    return (
      <>
        <View style={styles.summaryCard}>
          <Text style={styles.summaryName}>{getDisplayName(user)}</Text>
          <Text style={styles.summaryMeta}>{summaryLine}</Text>
        </View>

        {/* Antes do motivo, como no PROP 13.24. */}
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
          <View style={isSubmitting && styles.dimmed}>
            <TextField
              editable={!isSubmitting}
              error={reasonError}
              label="Motivo"
              multiline
              onChangeText={(text) => {
                setReason(text);
                if (reasonError) setReasonError("");
              }}
              placeholder="Descreva o motivo para o registro interno."
              value={reason}
            />
          </View>
        </FormSection>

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
            buttonStyle={BUTTON_STYLES.DANGER}
            disabled={isSubmitting || !canInactivate}
            label={isSubmitting ? "Inativando…" : "Inativar usuário"}
            onPress={handleInactivatePress}
            size={BUTTON_SIZES.LARGE}
            style={styles.actionButton}
          />
        </View>
        <Text style={styles.footnote}>A inativação será registrada no histórico do usuário.</Text>
      </>
    );
  }

  // Sem a permissão, a ação nem é oferecida no detalhe; quem chega aqui por
  // outro caminho vê o pop-up do USR 07.
  const activeOutcome = !isLoadingPermissions && !canInactivate ? FORBIDDEN_DIALOG : outcomeDialog;

  const overlays = (
    <>
      <AppModal
        description="A ação será registrada no histórico e pode alterar fluxos em andamento."
        iconName="alert"
        onRequestClose={() => setDialog(null)}
        primaryAction={{
          buttonStyle: BUTTON_STYLES.DANGER,
          closeOnPress: false,
          label: "Confirmar",
          // Sem devolver a promessa: o andamento aparece no botão da tela
          // ("Inativando…"), e não no pop-up, que fecha na hora.
          onPress: () => {
            submitInactivation();
          },
        }}
        secondaryAction={{ label: "Cancelar" }}
        title="Antes de confirmar"
        visible={dialog === DIALOG.CONFIRM}
      />

      <DiscardChangesModal
        onClose={() => setDialog(null)}
        onDiscard={backToDetails}
        visible={dialog === DIALOG.DISCARD}
      />

      <AppModal
        description="O colaborador foi inativado e não terá mais acesso ao sistema."
        iconName="confirmed"
        onRequestClose={() => {
          setDialog(null);
          backToDetails();
        }}
        primaryAction={{ label: "Fechar" }}
        title="Inativado com sucesso"
        visible={dialog === DIALOG.DONE}
      />

      <AppModal
        description={activeOutcome?.description}
        iconName={activeOutcome?.iconName}
        onRequestClose={() => closeOutcome(activeOutcome)}
        primaryAction={{ label: activeOutcome?.actionLabel ?? "Entendi" }}
        title={activeOutcome?.title}
        visible={Boolean(activeOutcome)}
      />
    </>
  );

  return (
    <UsersScreenFrame
      keyboardAware
      onBack={handleCancel}
      overlays={overlays}
      subtitle="O acesso será bloqueado, mas o histórico é mantido."
      title="Inativar usuário"
    >
      {renderBody()}
    </UsersScreenFrame>
  );
}

const styles = StyleSheet.create({
  summaryCard: {
    padding: 16,
    gap: 6,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  summaryName: {
    ...typography.h5,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
  },
  summaryMeta: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  dimmed: { opacity: 0.55 },
  actions: { gap: 12 },
  actionButton: { borderRadius: 8 },
  footnote: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
});
