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
import LockedField from "@/features/users/components/LockedField";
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
import { getDisplayName } from "@/features/users/user-presentation";
import {
  TRANSFER_ALERTS,
  TRANSFER_FORBIDDEN_DIALOG,
  TRANSFER_MESSAGES,
  TRANSFER_OUTCOME,
  describeCurrentLink,
  describeTransferConfirmation,
  describeTransferLock,
  describeTransferWarnings,
  getTransferOutcome,
  initialTransferValues,
  isDestinationComplete,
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

// Transferência de usuário (TASK-USER-018), pelos frames USR 19.08 a 19.19 da
// SPEC-019 (FR-017, DEC-114 q1): cartão "Hoje", bloco "Onde vai trabalhar",
// confirmação "Transferir <nome>?" e conclusão em tela cheia. Os perfis do novo
// cargo e a escolha do novo principal da SPEC-013 continuam abaixo do destino
// (DEC-114 q2). Só um pop-up fica aberto por vez; o desfecho de uma recusa fica
// em `outcomeDialog`.
const DIALOG = Object.freeze({
  CONFIRM: "confirm",
  DISCARD: "discard",
});

// Alerta de envio: o servidor respondeu sem transferir (USR 19.16) ou não houve
// resposta (USR 19.19).
const SEND_ALERT = Object.freeze({
  FAILED: "failed",
  OFFLINE: "offline",
});

/** O campo escolhido antes deste: sem ele, a lista vazia ainda não diz nada. */
function previousField(field) {
  if (field === INVITATION_FIELDS.JOB_TITLE) return INVITATION_FIELDS.SECTOR;
  if (field === INVITATION_FIELDS.SECTOR) return INVITATION_FIELDS.PROPERTY;

  return null;
}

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
  } = useServiceLoad(useCallback(() => getTransferOptions(userId, context), [context, userId]));
  const scope = options?.scope ?? {};
  // Sem a permissão de transferir, a operação de opções responde 403: o pop-up
  // do USR 19.18 aparece ao abrir a tela (DEC-114 q9).
  const optionsForbidden = optionsError?.code === "FORBIDDEN";

  // `null` até a primeira alteração: o destino começa vazio, com o que o escopo
  // trava já preenchido (USR 19.08 e 19.11).
  const [editedValues, setEditedValues] = useState(null);
  // Perfis marcados para um cargo; sem marcação para o cargo atual, vale a
  // sugestão dele.
  const [roleSelection, setRoleSelection] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});
  const [rolesError, setRolesError] = useState("");
  const [sendAlert, setSendAlert] = useState(null);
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

  const values = editedValues ?? initialTransferValues(scope);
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
    setEditedValues(changeInvitationField(values, field, value, scope));
    setFieldErrors({});
    setRolesError("");
    setSendAlert(null);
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
    setSendAlert(null);

    try {
      const primaryManagers = primaryBlocks ? toPrimaryManagers(primaryBlocks, primaryChoices) : null;
      const result = await transferUser(
        userId,
        toTransferInput(user, values, selectedRoles, primaryManagers),
        context,
      );
      setTransferWarnings(result.warnings ?? []);
      setTransferredUser(result.user);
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
      else if (outcome.type === TRANSFER_OUTCOME.SEND_FAILED) setSendAlert(SEND_ALERT.FAILED);
      else setSendAlert(SEND_ALERT.OFFLINE);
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
  // "Transferir" só com os três campos escolhidos (DEC-114 q6), o que já cobre o
  // campo sem opção no alcance (q7), e desabilitado sem internet (USR 19.19).
  const canSubmit =
    canTransfer &&
    canReadRoles &&
    Boolean(options) &&
    !isSubmitting &&
    isDestinationComplete(values) &&
    !sameDestination &&
    !rolesBlockTransfer &&
    sendAlert !== SEND_ALERT.OFFLINE;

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

  function renderLoadingDestination() {
    return (
      <View style={styles.fields}>
        <SkeletonList count={3} label={TRANSFER_MESSAGES.loadingOptions} lines={1} />
        <Text style={styles.stateText}>{TRANSFER_MESSAGES.loadingOptions}</Text>
      </View>
    );
  }

  // USR 19.17: os três campos bloqueados, "Indisponível", até as opções voltarem.
  function renderUnavailableDestination() {
    return (
      <View style={styles.fields}>
        {["Propriedade", "Setor", "Cargo"].map((label) => (
          <LockedField
            key={label}
            label={label}
            value={TRANSFER_MESSAGES.unavailableValue}
          />
        ))}
      </View>
    );
  }

  function selectOrLocked({
    field,
    label,
    placeholder,
    options: fieldOptions,
    locked,
    lockedName,
    lockedNote = TRANSFER_MESSAGES.lockedNote,
    emptyNote,
  }) {
    if (locked) {
      return <LockedField label={label} note={lockedNote} value={lockedName ?? ""} />;
    }
    // DEC-070 q2: o campo sem opção no alcance aparece desabilitado.
    if (!fieldOptions.length && (field === INVITATION_FIELDS.PROPERTY || values[previousField(field)])) {
      return (
        <LockedField label={label} note={emptyNote} value={TRANSFER_MESSAGES.noOptions} />
      );
    }

    return (
      <SelectField
        error={fieldErrors[field]}
        label={label}
        onChange={(value) => changeField(field, value)}
        options={fieldOptions}
        placeholder={placeholder}
        value={values[field]}
      />
    );
  }

  function renderDestination() {
    if (isLoadingOptions && !options) return renderLoadingDestination();
    if (optionsError && !optionsForbidden) return renderUnavailableDestination();
    if (!options) return renderLoadingDestination();

    // USR 19.13: enquanto envia, os campos não esmaecem; só não recebem toque.
    return (
      <View style={styles.fields} pointerEvents={isSubmitting ? "none" : "auto"}>
        {selectOrLocked({
          field: INVITATION_FIELDS.PROPERTY,
          label: "Propriedade",
          placeholder: "Selecione a propriedade",
          options: choices.properties,
          locked: Boolean(scope.propertyId),
          lockedName: choices.property?.name,
        })}
        {selectOrLocked({
          field: INVITATION_FIELDS.SECTOR,
          label: "Setor",
          placeholder: "Selecione o setor",
          options: choices.sectors,
          locked: Boolean(scope.sectorId),
          lockedName: choices.sector?.name,
          lockedNote: TRANSFER_MESSAGES.lockedSectorNote,
        })}
        {selectOrLocked({
          field: INVITATION_FIELDS.JOB_TITLE,
          label: "Cargo",
          placeholder: "Selecione o cargo",
          options: choices.jobTitles,
          locked: false,
          emptyNote: TRANSFER_MESSAGES.noLowerJobTitles,
        })}
        {/* O ADR-030 só corta os cargos de quem tem escopo; para os demais, a
            dica do USR 19.08 não seria verdadeira. */}
        {scope.propertyId ? <Text style={styles.footnote}>{TRANSFER_MESSAGES.lowerJobTitlesHint}</Text> : null}
        {sameDestination ? <Text style={styles.footnote}>{TRANSFER_MESSAGES.sameDestination}</Text> : null}
      </View>
    );
  }

  function renderAlerts() {
    if (optionsError && !optionsForbidden && !isLoadingOptions) {
      return (
        <View style={styles.alert}>
          <InlineAlert
            description={TRANSFER_ALERTS.optionsUnavailable.description}
            title={TRANSFER_ALERTS.optionsUnavailable.title}
            tone={ALERT_TONES.DANGER}
          />
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Tentar novamente"
            onPress={reloadOptions}
            size={BUTTON_SIZES.MEDIUM}
          />
        </View>
      );
    }
    if (sendAlert) {
      const alert = sendAlert === SEND_ALERT.OFFLINE ? TRANSFER_ALERTS.offline : TRANSFER_ALERTS.sendFailed;

      return (
        <View style={styles.alert}>
          <InlineAlert
            description={alert.description}
            title={alert.title}
            tone={sendAlert === SEND_ALERT.OFFLINE ? ALERT_TONES.INFO : ALERT_TONES.DANGER}
          />
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            disabled={isSubmitting}
            label="Tentar novamente"
            onPress={submitTransfer}
            size={BUTTON_SIZES.MEDIUM}
          />
        </View>
      );
    }
    if (options && scope.propertyId) {
      return (
        <InlineAlert
          description={describeTransferLock(scope)}
          title={TRANSFER_ALERTS.lockedTitle}
          tone={ALERT_TONES.INFO}
        />
      );
    }

    return null;
  }

  // USR 19.15: a conclusão ocupa a tela, com o resumo do novo vínculo. Com o
  // destino cheio (SPEC-013, PROP 13.29), o aviso aparece acima do resumo.
  function renderDone() {
    const link = transferredUser.officialLink ?? {};
    const warning = describeTransferWarnings(transferWarnings, { name: getDisplayName(transferredUser) });

    return (
      <View style={styles.done}>
        <Text accessibilityRole="header" style={styles.doneTitle}>
          {`Transferência de ${getDisplayName(transferredUser)} concluída`}
        </Text>
        <Text style={styles.stateText}>{TRANSFER_MESSAGES.doneDescription}</Text>
        {warning ? <InlineAlert description={warning} title="Atenção" tone={ALERT_TONES.WARNING} /> : null}
        <View style={styles.summaryCard}>
          <Text style={styles.summaryMeta}>{`Propriedade: ${link.property?.name ?? choices.property?.name ?? ""}`}</Text>
          <Text style={styles.summaryMeta}>{`Setor: ${link.sector?.name ?? choices.sector?.name ?? ""}`}</Text>
          <Text style={styles.summaryMeta}>{`Cargo: ${link.jobTitle?.name ?? choices.jobTitle?.name ?? ""}`}</Text>
        </View>
        <Button label="Voltar ao usuário" onPress={backToDetails} size={BUTTON_SIZES.LARGE} style={styles.actionButton} />
      </View>
    );
  }

  function renderBody() {
    if (loadError) return <UserUnavailableState onBack={() => router.replace("/users")} />;

    if (!user) return <SkeletonList count={2} label="Carregando usuário…" />;

    if (transferredUser) return renderDone();

    // A origem vem da operação de opções (`currentLink`), e, enquanto ela
    // carrega, do próprio usuário.
    const today = describeCurrentLink(options?.current ?? user.officialLink);

    return (
      <>
        {renderAlerts()}

        <View style={styles.summaryCard}>
          <Text style={styles.summaryName}>{getDisplayName(user)}</Text>
          <Text style={styles.summaryMeta}>{today || "Sem vínculo oficial"}</Text>
        </View>

        <FormSection
          description={TRANSFER_MESSAGES.destinationDescription}
          title={TRANSFER_MESSAGES.destinationTitle}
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
    ? describeTransferConfirmation(
        getDisplayName(user),
        {
          jobTitleName: choices.jobTitle?.name ?? "o cargo escolhido",
          sectorName: choices.sector?.name ?? "o setor escolhido",
          propertyName: choices.property?.name ?? "escolhida",
        },
        { jobTitleChanged },
      )
    : "";

  // Sem a permissão de transferir ou de ler perfis, a ação nem é oferecida no
  // detalhe; quem chega aqui por outro caminho vê o pop-up de sem permissão, que
  // volta ao detalhe.
  const activeOutcome =
    (!isLoadingPermissions && (!canTransfer || !canReadRoles)) || optionsForbidden
      ? TRANSFER_FORBIDDEN_DIALOG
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
          // USR 19.12 e PROP 13.27: "Sim, transferir".
          label: "Sim, transferir",
          // Sem devolver a promessa: o andamento aparece no botão da tela
          // ("Transferindo…"), e não no pop-up, que fecha na hora.
          onPress: () => {
            confirmTransfer();
          },
        }}
        secondaryAction={{ label: "Revisar" }}
        title={user ? `Transferir ${getDisplayName(user)}?` : "Transferir usuário?"}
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
      subtitle={
        user && !transferredUser
          ? `Escolha onde ${getDisplayName(user)} vai trabalhar.`
          : transferredUser
          ? undefined
          : "Escolha onde o colaborador vai trabalhar."
      }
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
  fields: { gap: 16 },
  alert: { gap: 12 },
  done: { gap: 16 },
  doneTitle: {
    ...typography.h5,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
  },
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
