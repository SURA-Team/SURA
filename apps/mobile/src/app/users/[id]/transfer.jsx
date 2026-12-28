import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import CheckboxGroup from "@/components/ui/CheckboxGroup";
import DiscardChangesModal from "@/components/ui/DiscardChangesModal";
import FormSection from "@/components/ui/FormSection";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_APPEARANCES, ALERT_TONES } from "@/components/ui/InlineAlert";
import SelectField from "@/components/ui/SelectField";
import SkeletonList from "@/components/ui/SkeletonList";
import { FIELD_APPEARANCES, frameFieldStyles } from "@/components/ui/TextField";
import { listAllRoles } from "@/features/links/link-loaders";
import { UserUnavailableState } from "@/features/users/components/LoadStates";
import LockedField from "@/features/users/components/LockedField";
import NewPrimaryManagersField from "@/features/users/components/NewPrimaryManagersField";
import OfflineRetryBanner from "@/features/users/components/OfflineRetryBanner";
import OptionsLoadingField from "@/features/users/components/OptionsLoadingField";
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
  getOpeningRefusalDialog,
  getTransferOutcome,
  initialTransferValues,
  isDestinationComplete,
  isJobTitleChanged,
  isSameDestination,
  isUserOutOfReach,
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
import { colors, fontVariants, typography } from "@/theme";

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
  const {
    permissions,
    isLoading: isLoadingPermissions,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = usePermissionsState();
  const canTransfer = permissions.includes(PERMISSIONS.USERS_TRANSFER);
  const canReadRoles = permissions.includes(PERMISSIONS.ROLES_READ);
  const {
    data: user,
    error: loadError,
    isLoading: isLoadingUser,
    reload: reloadUser,
  } = useServiceLoad(useCallback(() => getUser(userId, context), [context, userId]));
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
  // Usuário inativo ou em situação que não se transfere: o pop-up diz o motivo e
  // volta ao detalhe, em vez de "Opções indisponíveis" com "Tentar novamente".
  const openingRefusal = isLoadingOptions ? null : getOpeningRefusalDialog(optionsError, user);
  const lacksPermission = !isLoadingPermissions && (!canTransfer || !canReadRoles);
  // Só o 403 e o 404 dizem que o usuário não existe ou está fora do alcance. As
  // demais falhas ao abrir (503, sem internet) são de disponibilidade e mostram
  // "Opções indisponíveis" (USR 19.17; H4.6 e H4.11). O mesmo vale para as
  // permissões que não carregaram: sem elas, a tela não sabe se a pessoa pode
  // transferir e não mostra o pop-up de sem permissão.
  const userOutOfReach = !isLoadingUser && isUserOutOfReach(loadError);
  const userLoadFailed = !isLoadingUser && Boolean(loadError) && !userOutOfReach;
  const isUnavailable =
    !optionsForbidden &&
    !openingRefusal &&
    ((permissionsFailed && lacksPermission) ||
      userLoadFailed ||
      (!isLoadingOptions && Boolean(optionsError)));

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

  /** "Tentar novamente" do USR 19.17: repete só as leituras que falharam. */
  function reloadUnavailable() {
    if (permissionsFailed) reloadPermissions();
    if (loadError) reloadUser();
    if (optionsError) reloadOptions();
  }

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
    Boolean(user) &&
    Boolean(options) &&
    !isUnavailable &&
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
          <Text style={frameFieldStyles.hintText}>{TRANSFER_MESSAGES.rolesLoadFailed}</Text>
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Tentar novamente"
            onPress={reloadRoles}
            size={BUTTON_SIZES.MEDIUM}
          />
        </View>
      );
    } else if (!rolesReady) {
      content = <Text style={frameFieldStyles.hintText}>Carregando perfis…</Text>;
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
        appearance={FIELD_APPEARANCES.FRAME}
        description="Confira os perfis que o colaborador vai ter no novo cargo."
        title="Perfis do novo cargo"
      >
        <View style={isSubmitting && styles.dimmed} pointerEvents={isSubmitting ? "none" : "auto"}>
          {content}
        </View>
        <Text style={frameFieldStyles.hintText}>{TRANSFER_MESSAGES.rolesNote}</Text>
      </FormSection>
    );
  }

  // USR 19.09: os três campos em esqueleto e a mensagem abaixo do cargo.
  function renderLoadingDestination() {
    return (
      <View style={styles.fields}>
        {["Propriedade", "Setor", "Cargo"].map((label) => (
          <OptionsLoadingField key={label} label={label} />
        ))}
        <Text style={frameFieldStyles.hintText}>{TRANSFER_MESSAGES.loadingOptions}</Text>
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
        appearance={FIELD_APPEARANCES.FRAME}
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
    if (isUnavailable) return renderUnavailableDestination();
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
        <View style={styles.fieldWithHint}>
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
          {scope.propertyId ? (
            <Text style={frameFieldStyles.hintText}>{TRANSFER_MESSAGES.lowerJobTitlesHint}</Text>
          ) : null}
        </View>
        {sameDestination ? (
          <Text style={frameFieldStyles.hintText}>{TRANSFER_MESSAGES.sameDestination}</Text>
        ) : null}
      </View>
    );
  }

  function renderAlerts() {
    if (isUnavailable) {
      return (
        // USR 19.17: "Tentar novamente" dentro do alerta, como no convite.
        <InlineAlert
          action={{ label: "Tentar novamente", onPress: reloadUnavailable }}
          appearance={ALERT_APPEARANCES.USERS}
          description={TRANSFER_ALERTS.optionsUnavailable.description}
          title={TRANSFER_ALERTS.optionsUnavailable.title}
          tone={ALERT_TONES.DANGER}
        />
      );
    }
    if (sendAlert) {
      // USR 19.19: sem internet, a faixa escura do convite (USR 15.30).
      if (sendAlert === SEND_ALERT.OFFLINE) {
        return (
          <OfflineRetryBanner
            message={`${TRANSFER_ALERTS.offline.title} ${TRANSFER_ALERTS.offline.description}`}
            onRetry={isSubmitting ? undefined : submitTransfer}
          />
        );
      }

      return (
        <InlineAlert
          action={isSubmitting ? undefined : { label: "Tentar novamente", onPress: submitTransfer }}
          appearance={ALERT_APPEARANCES.USERS}
          description={TRANSFER_ALERTS.sendFailed.description}
          title={TRANSFER_ALERTS.sendFailed.title}
          tone={ALERT_TONES.DANGER}
        />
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
        {warning ? <InlineAlert description={warning} title="Atenção" tone={ALERT_TONES.WARNING} /> : null}
        <View accessibilityLiveRegion="polite" style={styles.doneCard}>
          <View style={styles.doneIcon}>
            <Icon color={colors.status.successText} name="check-circle" size={32} />
          </View>
          <Text accessibilityRole="header" style={styles.doneTitle}>
            {`Transferência de ${getDisplayName(transferredUser)} concluída`}
          </Text>
          <Text style={styles.doneDescription}>{TRANSFER_MESSAGES.doneDescription}</Text>
          <View style={styles.doneSummary}>
            {[
              ["Propriedade", link.property?.name ?? choices.property?.name],
              ["Setor", link.sector?.name ?? choices.sector?.name],
              ["Cargo", link.jobTitle?.name ?? choices.jobTitle?.name],
            ].map(([label, value]) => (
              <View key={label} style={styles.doneRow}>
                <Text style={styles.doneLabel}>{label}</Text>
                <Text style={styles.doneValue}>{value ?? ""}</Text>
              </View>
            ))}
          </View>
          <Button
            label="Voltar ao usuário"
            onPress={backToDetails}
            size={BUTTON_SIZES.LARGE}
            style={styles.doneButton}
            textStyle={styles.actionText}
          />
        </View>
      </View>
    );
  }

  function renderBody() {
    if (userOutOfReach) return <UserUnavailableState onBack={() => router.replace("/users")} />;

    if (!user && !isUnavailable) return <SkeletonList count={2} label="Carregando usuário…" />;

    if (transferredUser) return renderDone();

    // A origem vem da operação de opções (`currentLink`), e, enquanto ela
    // carrega, do próprio usuário.
    const today = describeCurrentLink(options?.current ?? user?.officialLink);

    return (
      <>
        {renderAlerts()}

        {/* Cartão "Hoje" do USR 19.08: avatar, nome e o vínculo atual. Sem a
            leitura do usuário, não há o que mostrar nele. */}
        {user ? (
          <View style={styles.todayCard}>
            <Avatar colored name={getDisplayName(user)} size={40} />
            <View style={styles.todayText}>
              <Text style={styles.todayName}>{getDisplayName(user)}</Text>
              <Text style={styles.summaryMeta}>{today || "Sem vínculo oficial"}</Text>
            </View>
          </View>
        ) : null}

        <FormSection
          appearance={FIELD_APPEARANCES.FRAME}
          description={TRANSFER_MESSAGES.destinationDescription}
          title={TRANSFER_MESSAGES.destinationTitle}
        >
          {renderDestination()}
        </FormSection>

        {renderRoles()}
      </>
    );
  }

  // Rodapé fixo do USR 19.08, como o do convite: "Cancelar" à esquerda e
  // "Transferir" à direita. Só aparece com o formulário na tela.
  const showsForm = !userOutOfReach && (Boolean(user) || isUnavailable) && !transferredUser;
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
        accessibilityState={{ busy: isSubmitting, disabled: !canSubmit }}
        disabled={!canSubmit}
        label={isSubmitting ? "Transferindo…" : "Transferir"}
        onPress={handleTransferPress}
        size={BUTTON_SIZES.LARGE}
        style={[styles.send, !canSubmit && [styles.disabled, styles.sendDisabled]]}
        textStyle={[styles.actionText, !canSubmit && styles.disabledText]}
      />
    </View>
  ) : null;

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
  // volta ao detalhe. Com a consulta das permissões em falha, não há pop-up.
  const activeOutcome =
    (lacksPermission && !permissionsFailed) || optionsForbidden
      ? TRANSFER_FORBIDDEN_DIALOG
      : (openingRefusal ?? outcomeDialog);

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
        // USR 19.12: setas em círculo lilás; com o novo responsável principal
        // (PROP 13.27), o alerta de antes.
        iconBackgroundColor={primaryBlocks ? undefined : colors.palette.primary[50]}
        iconColor={primaryBlocks ? undefined : colors.brand.primary}
        iconName={primaryBlocks ? "alert-triangle" : "refresh"}
        iconSize={primaryBlocks ? 64 : 32}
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
      footer={footer}
      onBack={transferredUser ? undefined : handleCancel}
      overlays={overlays}
      revised
      subtitle={
        user && !transferredUser
          ? `Escolha onde ${getDisplayName(user)} vai trabalhar.`
          : transferredUser
          ? undefined
          : "Escolha onde o colaborador vai trabalhar."
      }
      title={transferredUser ? undefined : "Transferir usuário"}
    >
      {renderBody()}
    </UsersScreenFrame>
  );
}

const styles = StyleSheet.create({
  todayCard: {
    paddingHorizontal: 14,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  todayText: { flex: 1, gap: 2 },
  todayName: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.primary[900],
  },
  summaryMeta: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.secondary,
  },
  fields: { gap: 16 },
  fieldWithHint: { gap: 6 },
  // Conclusão do USR 19.15: cartão centralizado, como o "Convite enviado!".
  done: { gap: 16 },
  doneCard: {
    padding: 24,
    gap: 14,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  doneIcon: {
    width: 64,
    height: 64,
    alignItems: "center",
    alignSelf: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.status.successBackground,
  },
  doneTitle: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  doneDescription: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  doneSummary: {
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  doneButton: { borderRadius: 12 },
  doneRow: { flexDirection: "row", justifyContent: "space-between", gap: 12 },
  doneLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  doneValue: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[900],
    textAlign: "right",
  },
  rolesState: { gap: 12 },
  dimmed: { opacity: 0.55 },
  actions: { flexDirection: "row", gap: 12 },
  cancel: { paddingHorizontal: 12, borderRadius: 12 },
  send: { flex: 1, borderRadius: 12 },
  actionText: { ...fontVariants.inter.semiBold, lineHeight: 20 },
  // Desabilitado em cinza, como o "Enviar convite" (USR 19.09).
  disabled: { opacity: 1 },
  sendDisabled: {
    backgroundColor: colors.palette.grey[200],
    borderColor: colors.palette.grey[200],
  },
  disabledText: { color: colors.palette.grey[400] },
});
