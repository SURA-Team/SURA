import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import CheckboxGroup from "@/components/ui/CheckboxGroup";
import DiscardChangesModal from "@/components/ui/DiscardChangesModal";
import FormSection from "@/components/ui/FormSection";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import SelectField from "@/components/ui/SelectField";
import SkeletonList from "@/components/ui/SkeletonList";
import { listAllRoles } from "@/features/links/link-loaders";
import { UserUnavailableState } from "@/features/users/components/LoadStates";
import NewPrimaryManagersField from "@/features/users/components/NewPrimaryManagersField";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import {
  INVITATION_FIELDS,
  changeInvitationField,
  getInvitationChoices,
} from "@/features/users/invitation-form-model";
import {
  NEW_PRIMARY_MESSAGES,
  keepValidChoices,
  missingPrimaryChoices,
  toPrimaryManagers,
} from "@/features/users/new-primary-managers";
import { getDisplayName, getUserStatusPresentation } from "@/features/users/user-presentation";
import {
  TRANSFER_FORBIDDEN_DIALOG,
  TRANSFER_MESSAGES,
  TRANSFER_OUTCOME,
  describeTransferWarnings,
  getTransferOutcome,
  initialTransferValues,
  isJobTitleChanged,
  isSameDestination,
  toTransferInput,
  validateTransferDestination,
} from "@/features/users/user-transfer";
import useServiceContext from "@/features/users/useServiceContext";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { getJobTitleRoles } from "@/services/job-title-roles/job-title-roles-service";
import { PERMISSIONS, ROLES } from "@/services/permissions/permissions-service";
import { getTransferOptions, getUser, transferUser } from "@/services/users/users-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

// Transferência de usuário (seção 12 da Especificação de UX/UI — Usuários;
// TASK-USER-018). Só um pop-up fica aberto por vez; o desfecho de uma recusa
// fica em `outcomeDialog`.
const DIALOG = Object.freeze({
  CONFIRM: "confirm",
  DISCARD: "discard",
  DONE: "done",
});

const CONNECTION_ALERT = Object.freeze({
  title: "Não foi possível transferir o colaborador",
  description: "Verifique sua conexão e tente novamente. Os dados foram mantidos.",
});

/** Perfis que podem ser marcados: todos, menos o `admin`. */
async function loadRoleOptions(context) {
  const roles = await listAllRoles(context);

  return roles
    .filter((role) => role.code !== ROLES.ADMIN)
    .map((role) => ({ label: role.name, value: role.code }));
}

/** Perfis sugeridos pelo cargo de destino, sem o `admin`. */
async function loadSuggestedRoles(jobTitleId, context) {
  const { roles } = await getJobTitleRoles(jobTitleId, context);

  return roles.map((role) => role.code).filter((code) => code !== ROLES.ADMIN);
}

export default function TransferUserScreen() {
  const { id } = useLocalSearchParams();
  const userId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const { permissions, isLoading: isLoadingPermissions } = usePermissionsState();
  const canTransfer = permissions.includes(PERMISSIONS.USERS_TRANSFER);
  const canReadRoles = permissions.includes(PERMISSIONS.ROLES_READ);
  const { data: user, error: loadError } = useServiceLoad(
    useCallback(() => getUser(userId, context), [context, userId]),
  );
  const {
    data: options,
    error: optionsError,
    isLoading: isLoadingOptions,
    reload: reloadOptions,
  } = useServiceLoad(useCallback(() => getTransferOptions(context), [context]));

  // `null` até a primeira alteração: o destino começa no vínculo atual.
  const [editedValues, setEditedValues] = useState(null);
  // Perfis marcados para um cargo; sem marcação para o cargo atual, vale a
  // sugestão dele.
  const [roleSelection, setRoleSelection] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});
  const [rolesError, setRolesError] = useState("");
  const [showConnectionAlert, setShowConnectionAlert] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dialog, setDialog] = useState(null);
  const [outcomeDialog, setOutcomeDialog] = useState(null);
  const [transferredUser, setTransferredUser] = useState(null);
  // Avisos da transferência concluída, como o destino com 5 responsáveis
  // (`TransferEnvelope.warnings`, SPEC-013, cenário 5.7).
  const [transferWarnings, setTransferWarnings] = useState([]);
  // Escolha do novo principal (SPEC-013, research D12): os blocos só existem
  // depois do 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` do primeiro envio, e o
  // pop-up de confirmação volta com eles (PROP 13.27).
  const [primaryBlocks, setPrimaryBlocks] = useState(null);
  const [primaryChoices, setPrimaryChoices] = useState({});
  const [showPrimaryErrors, setShowPrimaryErrors] = useState(false);

  const values = editedValues ?? initialTransferValues(user);
  const jobTitleChanged = Boolean(user) && isJobTitleChanged(user, values);
  const targetJobTitleId = jobTitleChanged ? values.jobTitleId : null;

  // O catálogo de perfis não depende do cargo: é lido quando o bloco aparece, e
  // só a sugestão é lida a cada cargo de destino.
  const roleOptionsLoad = useServiceLoad(
    useCallback(() => loadRoleOptions(context), [context]),
    { enabled: Boolean(targetJobTitleId) },
  );
  const suggestionLoad = useServiceLoad(
    useCallback(() => loadSuggestedRoles(targetJobTitleId, context), [context, targetJobTitleId]),
    { enabled: Boolean(targetJobTitleId) },
  );
  const isLoadingRoles = roleOptionsLoad.isLoading || suggestionLoad.isLoading;
  const rolesLoadError = isLoadingRoles ? null : (roleOptionsLoad.error ?? suggestionLoad.error);
  const rolesData =
    roleOptionsLoad.data && suggestionLoad.data
      ? { options: roleOptionsLoad.data, suggested: suggestionLoad.data }
      : null;

  function reloadRoles() {
    if (roleOptionsLoad.error) roleOptionsLoad.reload();
    if (suggestionLoad.error) suggestionLoad.reload();
  }

  const choices = getInvitationChoices(options?.properties ?? [], values);
  const rolesReady = Boolean(targetJobTitleId) && !isLoadingRoles && !rolesLoadError && rolesData;
  const rolesEdited = roleSelection?.jobTitleId === targetJobTitleId;
  const selectedRoles = rolesEdited ? roleSelection.codes : (rolesReady ? rolesData.suggested : []);
  const sameDestination = Boolean(user) && isSameDestination(user, values);
  const isDirty = editedValues !== null || roleSelection !== null;

  const backToDetails = useLeave(`/users/${userId}`);

  const handleCancel = useCallback(() => {
    if (isSubmitting) return;

    if (isDirty) setDialog(DIALOG.DISCARD);
    else backToDetails();
  }, [backToDetails, isDirty, isSubmitting]);

  useHardwareBackAction(handleCancel);

  function changeField(field, value) {
    setEditedValues(changeInvitationField(values, field, value));
    setFieldErrors({});
    setRolesError("");
    setShowConnectionAlert(false);
    // Outra propriedade de destino pode mudar quem é afetado: a escolha do novo
    // principal recomeça no próximo envio.
    if (field === INVITATION_FIELDS.PROPERTY && primaryBlocks) {
      setPrimaryBlocks(null);
      setPrimaryChoices({});
      setShowPrimaryErrors(false);
    }
  }

  function toggleRole(code) {
    const next = selectedRoles.includes(code)
      ? selectedRoles.filter((item) => item !== code)
      : [...selectedRoles, code];

    setRoleSelection({ jobTitleId: targetJobTitleId, codes: next });
    setRolesError("");
  }

  function handleTransferPress() {
    const errors = validateTransferDestination(values);

    setFieldErrors(errors);
    if (!Object.keys(errors).length) setDialog(DIALOG.CONFIRM);
  }

  // A transferência só é enviada depois da confirmação, e só aparece como
  // concluída depois da resposta de sucesso (seção 12.4).
  async function submitTransfer() {
    setDialog(null);
    setIsSubmitting(true);
    setShowConnectionAlert(false);

    try {
      const primaryManagers = primaryBlocks ? toPrimaryManagers(primaryBlocks, primaryChoices) : null;
      const result = await transferUser(
        userId,
        toTransferInput(user, values, selectedRoles, primaryManagers),
        context,
      );
      setTransferredUser(result.user);
      setTransferWarnings(result.warnings ?? []);
      setDialog(DIALOG.DONE);
    } catch (error) {
      const outcome = getTransferOutcome(error, user, {
        propertyName: choices.property?.name,
        sectorName: choices.sector?.name,
      });

      if (outcome.type === TRANSFER_OUTCOME.FIELD) setFieldErrors({ [outcome.field]: outcome.message });
      else if (outcome.type === TRANSFER_OUTCOME.ROLES) setRolesError(outcome.message);
      else if (outcome.type === TRANSFER_OUTCOME.PRIMARY_CHOICE) {
        // O destino e os perfis ficam; a confirmação volta com o bloco de cada
        // propriedade, sem ninguém escolhido. Quem já foi escolhido e continua
        // valendo fica.
        setPrimaryBlocks(outcome.blocks);
        setPrimaryChoices((current) => keepValidChoices(outcome.blocks, current));
        setShowPrimaryErrors(true);
        setDialog(DIALOG.CONFIRM);
      } else if (outcome.type === TRANSFER_OUTCOME.PRIMARY_RESET) {
        setPrimaryBlocks(null);
        setPrimaryChoices({});
        setShowPrimaryErrors(false);
        setOutcomeDialog(outcome.dialog);
      } else if (outcome.type === TRANSFER_OUTCOME.DIALOG) setOutcomeDialog(outcome.dialog);
      else setShowConnectionAlert(true);
    } finally {
      setIsSubmitting(false);
    }
  }

  function choosePrimary(propertyId, managerId) {
    setPrimaryChoices((current) => ({ ...current, [propertyId]: managerId }));
  }

  // Na confirmação com os blocos, sem o novo principal de cada propriedade o
  // pop-up fica aberto, com a mensagem (PROP 13.25).
  function confirmTransfer() {
    if (primaryBlocks && missingPrimaryChoices(primaryBlocks, primaryChoices).length) {
      setShowPrimaryErrors(true);
      return;
    }

    submitTransfer();
  }

  function closeOutcome(dialogToClose) {
    setOutcomeDialog(null);
    if (dialogToClose?.action === "details") backToDetails();
    if (dialogToClose?.action === "list") router.replace("/users");
  }

  function rolesMessage() {
    if (rolesError) return rolesError;
    if (!rolesReady || selectedRoles.length) return "";

    return !rolesEdited && !rolesData.suggested.length
      ? TRANSFER_MESSAGES.noSuggestedRoles
      : TRANSFER_MESSAGES.noRoles;
  }

  // Sem `getUserRoles` implementado, o aplicativo não sabe se o usuário tem o
  // `admin`; a lista vazia fica sempre bloqueada (pendência no pull request).
  const rolesBlockTransfer = jobTitleChanged && (!rolesReady || selectedRoles.length === 0);
  const canSubmit =
    canTransfer &&
    canReadRoles &&
    Boolean(options) &&
    !isSubmitting &&
    !sameDestination &&
    !rolesBlockTransfer;

  function renderRoles() {
    if (!jobTitleChanged) return null;

    let content;
    if (rolesLoadError) {
      content = (
        <View style={styles.rolesState}>
          <Text style={styles.stateText}>{TRANSFER_MESSAGES.rolesLoadFailed}</Text>
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Tentar novamente"
            onPress={reloadRoles}
            size={BUTTON_SIZES.MEDIUM}
          />
        </View>
      );
    } else if (!rolesReady) {
      content = <Text style={styles.stateText}>Carregando perfis…</Text>;
    } else {
      content = (
        <CheckboxGroup
          error={rolesMessage()}
          label="Perfis"
          onToggle={toggleRole}
          options={rolesData.options}
          values={selectedRoles}
        />
      );
    }

    return (
      <FormSection
        description="Confira os perfis que o colaborador vai ter no novo cargo."
        title="Perfis do novo cargo"
      >
        <View style={isSubmitting && styles.dimmed} pointerEvents={isSubmitting ? "none" : "auto"}>
          {content}
        </View>
        <Text style={styles.footnote}>{TRANSFER_MESSAGES.rolesNote}</Text>
      </FormSection>
    );
  }

  function renderDestination() {
    if (optionsError && !isLoadingOptions) {
      return (
        <View style={styles.rolesState}>
          <Text style={styles.stateText}>Não foi possível carregar as opções de destino.</Text>
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Tentar novamente"
            onPress={reloadOptions}
            size={BUTTON_SIZES.MEDIUM}
          />
        </View>
      );
    }

    if (!options) return <Text style={styles.stateText}>Carregando…</Text>;

    return (
      <View style={[styles.fields, isSubmitting && styles.dimmed]} pointerEvents={isSubmitting ? "none" : "auto"}>
        <SelectField
          error={fieldErrors.propertyId}
          label="Propriedade"
          onChange={(value) => changeField(INVITATION_FIELDS.PROPERTY, value)}
          options={choices.properties}
          placeholder="Selecione a propriedade"
          value={values.propertyId}
        />
        <SelectField
          error={fieldErrors.sectorId}
          label="Setor"
          onChange={(value) => changeField(INVITATION_FIELDS.SECTOR, value)}
          options={choices.sectors}
          placeholder="Selecione o setor"
          value={values.sectorId}
        />
        <SelectField
          error={fieldErrors.jobTitleId}
          label="Cargo"
          onChange={(value) => changeField(INVITATION_FIELDS.JOB_TITLE, value)}
          options={choices.jobTitles}
          placeholder="Selecione o cargo"
          value={values.jobTitleId}
        />
        {sameDestination ? <Text style={styles.footnote}>{TRANSFER_MESSAGES.sameDestination}</Text> : null}
      </View>
    );
  }

  function renderBody() {
    if (loadError) return <UserUnavailableState onBack={() => router.replace("/users")} />;

    if (!user) return <SkeletonList count={2} label="Carregando usuário…" />;

    const link = user.officialLink;
    const status = getUserStatusPresentation(user.status);

    return (
      <>
        {showConnectionAlert ? (
          <InlineAlert
            description={CONNECTION_ALERT.description}
            title={CONNECTION_ALERT.title}
            tone={ALERT_TONES.DANGER}
          />
        ) : null}

        <View style={styles.summaryCard}>
          <Text style={styles.summaryName}>{getDisplayName(user)}</Text>
          <Text style={styles.summaryMeta}>{status.label}</Text>
        </View>

        <FormSection description="Onde o colaborador trabalha hoje." title="Vínculo atual">
          {link?.property ? (
            <View style={styles.currentLink}>
              <Text style={styles.summaryMeta}>{`Propriedade: ${link.property.name}`}</Text>
              <Text style={styles.summaryMeta}>{`Setor: ${link.sector?.name ?? ""}`}</Text>
              <Text style={styles.summaryMeta}>{`Cargo: ${link.jobTitle?.name ?? ""}`}</Text>
            </View>
          ) : (
            <Text style={styles.summaryMeta}>Sem vínculo oficial</Text>
          )}
        </FormSection>

        <FormSection
          description="Escolha a propriedade, o setor e o cargo de destino."
          title="Novo vínculo"
        >
          {renderDestination()}
        </FormSection>

        {renderRoles()}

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
            accessibilityState={{ busy: isSubmitting, disabled: !canSubmit }}
            disabled={!canSubmit}
            label={isSubmitting ? "Transferindo…" : "Transferir"}
            onPress={handleTransferPress}
            size={BUTTON_SIZES.LARGE}
            style={styles.actionButton}
          />
        </View>
      </>
    );
  }

  const confirmDescription = user
    ? `${getDisplayName(user)} passa para ${choices.jobTitle?.name ?? "o cargo escolhido"} em ${
        choices.sector?.name ?? "o setor escolhido"
      }, na propriedade ${choices.property?.name ?? "escolhida"}. O vínculo atual será encerrado e mantido no histórico.${
        jobTitleChanged ? " Os perfis marcados substituem os perfis atuais." : ""
      }`
    : "";
  const doneUser = transferredUser ?? user;
  const warningsDescription = doneUser
    ? describeTransferWarnings(transferWarnings, { name: getDisplayName(doneUser) })
    : "";
  // PROP 13.29: com o aviso do destino cheio, o pop-up é só o aviso.
  const doneDescription = warningsDescription
    ? warningsDescription
    : doneUser
    ? `${getDisplayName(doneUser)} agora trabalha em ${doneUser.officialLink?.sector?.name ?? choices.sector?.name}, na propriedade ${
        doneUser.officialLink?.property?.name ?? choices.property?.name
      }.`
    : "";

  // Sem a permissão de transferir ou de ler perfis, a ação nem é oferecida no
  // detalhe; quem chega aqui por outro caminho vê o pop-up de sem permissão, que
  // volta ao detalhe.
  const activeOutcome =
    !isLoadingPermissions && (!canTransfer || !canReadRoles)
      ? { ...TRANSFER_FORBIDDEN_DIALOG, action: "details" }
      : outcomeDialog;

  const overlays = (
    <>
      <AppModal
        variant="frame"
        description={
          primaryBlocks && user
            ? NEW_PRIMARY_MESSAGES.transferDescription(
                getDisplayName(user),
                choices.property?.name,
                primaryBlocks[0]?.propertyName,
              )
            : confirmDescription
        }
        iconName="alert"
        onRequestClose={() => setDialog(null)}
        primaryAction={{
          closeOnPress: false,
          // PROP 13.27: com a escolha do novo principal, "Sim, transferir".
          label: primaryBlocks ? "Sim, transferir" : "Transferir",
          // Sem devolver a promessa: o andamento aparece no botão da tela
          // ("Transferindo…"), e não no pop-up, que fecha na hora.
          onPress: () => {
            confirmTransfer();
          },
        }}
        secondaryAction={{ label: "Cancelar" }}
        title={primaryBlocks && user ? `Transferir ${getDisplayName(user)}?` : "Transferir colaborador?"}
        visible={dialog === DIALOG.CONFIRM}
      >
        {primaryBlocks ? (
          <NewPrimaryManagersField
            blocks={primaryBlocks}
            choices={primaryChoices}
            compact
            onChoose={choosePrimary}
            showErrors={showPrimaryErrors}
            userName={user ? getDisplayName(user) : ""}
            verb="transferir"
          />
        ) : null}
      </AppModal>

      <DiscardChangesModal
        onClose={() => setDialog(null)}
        onDiscard={backToDetails}
        visible={dialog === DIALOG.DISCARD}
      />

      <AppModal
        variant="frame"
        description={doneDescription}
        // PROP 13.29: com o destino cheio, o ícone é o de atenção.
        iconName={warningsDescription ? "alert" : "confirmed"}
        onRequestClose={() => {
          setDialog(null);
          backToDetails();
        }}
        primaryAction={{ label: warningsDescription ? "Entendi" : "Fechar" }}
        title={warningsDescription ? "Transferência concluída" : "Colaborador transferido"}
        visible={dialog === DIALOG.DONE}
      />

      <AppModal
        variant="frame"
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
      onBack={handleCancel}
      overlays={overlays}
      subtitle="Escolha onde o colaborador vai trabalhar."
      title="Transferir usuário"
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
  currentLink: { gap: 4 },
  fields: { gap: 16 },
  rolesState: { gap: 12 },
  stateText: {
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
