import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SelectField from "@/components/ui/SelectField";
import StateCard from "@/components/ui/StateCard";
import LinkChecklist from "@/features/links/components/LinkChecklist";
import LinkSection from "@/features/links/components/LinkSection";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import SelectionActions from "@/features/links/components/SelectionActions";
import {
  discardChangesDialog,
  forbiddenDialog,
  replaceMultipleRolesDialog,
  savedDialog,
} from "@/features/links/link-dialogs";
import {
  listAllActiveJobTitles,
  listAllDescendantJobTitleIds,
  listAllRoles,
} from "@/features/links/link-loaders";
import {
  JOB_TITLE_HAS_NO_ROLES_NOTICE,
  describeMultipleRoles,
  JOB_TITLE_ROLES_NOTE,
  JOB_TITLE_WITHOUT_ROLES_MESSAGE,
  NO_PARENT_LABEL,
  PARENT_IS_SELF_MESSAGE,
  SAVE_ERROR_MESSAGES,
  isSameSelection,
  jobTitleRolesErrorMessage,
  parentFieldError,
} from "@/features/links/link-messages";
import { canCreateJobTitle } from "@/features/links/link-permissions";
import useLeaveGuard from "@/features/links/use-leave-guard";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import {
  getJobTitleRoles,
  replaceJobTitleRoles,
} from "@/services/job-title-roles/job-title-roles-service";
import { getJobTitle, updateJobTitleParent } from "@/services/job-titles/job-titles-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants, typography } from "@/theme";

// Valor da opção "Sem cargo superior" no seletor; vai como `null` no contrato.
const NO_PARENT = "";

function byName(a, b) {
  return a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" });
}

/**
 * Opções do cargo superior: "Sem cargo superior" e os cargos ativos, sem os de
 * `excludedIds` — o próprio cargo e os que estão abaixo dele, que formariam
 * ciclo (TASK-ORG-067, ADR-030). O cargo superior atual também aparece, mesmo
 * inativo, para o seletor mostrá-lo.
 *
 * Ocultar esses cargos foi decidido pela UX/UI na DEC-014, de 2026-11-16
 * (especificação de Vínculos, 6.4, no docs-sura#255). Sem eles, as recusas da
 * seção 6.2 das Mensagens só ocorrem se a árvore mudar depois que a tela
 * carregou.
 */
function buildParentOptions(activeJobTitles, currentParent, excludedIds) {
  const items = activeJobTitles.filter((item) => !excludedIds.has(item.id));
  if (currentParent && !items.some((item) => item.id === currentParent.id)) items.push(currentParent);

  return [
    { label: NO_PARENT_LABEL, value: NO_PARENT },
    ...items.sort(byName).map((item) => ({ label: item.name, value: item.id })),
  ];
}

/**
 * Vínculos → Cargos → cargo superior e perfis (VINC 05.2 e estados, 09.3, 10.3,
 * 13.1, 13.2 e 17; seção 6.4 da Especificação de UX/UI — Vínculos; ADR-030;
 * D7 da pesquisa da SPEC-008).
 *
 * Dois blocos independentes: o bloco "Árvore de cargos" grava o cargo superior
 * em `updateJobTitleParent`, em Estrutura Organizacional, pela barra fixa com
 * "Salvar alterações (N)"; abaixo dele, o bloco de perfis grava em
 * `replaceJobTitleRoles`, no Serviço de Usuários, com os próprios "Cancelar" e
 * "Salvar perfil" (DEC-033 q3). Uma gravação não envia nada da outra, e a
 * falha de uma não desfaz a outra.
 *
 * A recusa do cargo superior (ciclo, o próprio cargo ou cargo inativo) mantém a
 * escolha no campo, com a mensagem, e desabilita o salvar até outra escolha
 * (VINC 13.1 e 13.2; FR-011).
 *
 * O bloco de perfis só aparece ao `admin` (`linkPermissionsOf`) e escolhe um
 * único perfil, enviado como lista de um item, por decisão de Eduardo Kipper de
 * 2026-10-22. PENDENTE: a FEAT-ORG-008 e o ADR-030 falam em perfis do cargo,
 * "ao menos um"; a decisão ainda precisa ser registrada no docs-sura.
 * PENDENTE: "+ Adicionar perfil" (VINC 17) não aparece, porque o cadastro de
 * perfil não tem tela nem Task de frontend.
 */
export default function LinkJobTitleScreen() {
  const params = useLocalSearchParams();
  const id = Array.isArray(params.id) ? params.id[0] : params.id;
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
    sessionPermissions,
    serviceContext,
  } = useLinkPermissionsState();
  const { roles } = serviceContext;
  const canRead = permissions.includes(PERMISSIONS.JOB_TITLES_READ);
  const canReadRoles = permissions.includes(PERMISSIONS.ROLES_READ);
  const canEditRoles = permissions.includes(PERMISSIONS.JOB_TITLE_ROLES_UPDATE);
  const canEditParent = permissions.includes(PERMISSIONS.JOB_TITLES_UPDATE);

  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [jobTitle, setJobTitle] = useState(null);
  const [dialog, setDialog] = useState(null);

  // Perfis do cargo.
  const [roleChoices, setRoleChoices] = useState([]);
  const [savedRoles, setSavedRoles] = useState([]);
  const [selectedRoles, setSelectedRoles] = useState([]);
  const [isSavingRoles, setIsSavingRoles] = useState(false);
  const [rolesFieldError, setRolesFieldError] = useState(null);
  const [rolesSaveError, setRolesSaveError] = useState(null);

  // Cargo superior.
  const [parentOptions, setParentOptions] = useState([]);
  const [savedParent, setSavedParent] = useState(NO_PARENT);
  const [selectedParent, setSelectedParent] = useState(NO_PARENT);
  const [isSavingParent, setIsSavingParent] = useState(false);
  // Cargos recusados pelo servidor nesta tela, com a mensagem do campo (D7).
  const [rejectedParents, setRejectedParents] = useState({});
  const [parentSaveError, setParentSaveError] = useState(null);

  const isRolesDirty = canEditRoles && !isSameSelection(selectedRoles, savedRoles);
  const parentChangesCount = selectedParent !== savedParent ? 1 : 0;
  const isParentDirty = canEditParent && parentChangesCount > 0;
  const parentFieldMessage = rejectedParents[selectedParent] ?? null;

  // A confirmação de descartar considera os dois blocos (seção 6.4).
  const { requestLeave } = useLeaveGuard({
    isDirty: isRolesDirty || isParentDirty,
    fallback: "/links/job-titles",
    setDialog,
  });

  useEffect(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    const context = { roles };

    Promise.all([
      getJobTitle(id, context),
      listAllActiveJobTitles(context),
      canReadRoles ? getJobTitleRoles(id, context) : Promise.resolve(null),
      canReadRoles ? listAllRoles(context) : Promise.resolve([]),
      // Só quem escolhe o cargo superior precisa saber quais cargos estão abaixo.
      canEditParent ? listAllDescendantJobTitleIds(id, context) : Promise.resolve(new Set()),
    ])
      .then(async ([current, activeJobTitles, jobTitleRoles, allRoles, descendantIds]) => {
        const currentParent = current.parentJobTitleId
          ? activeJobTitles.find((item) => item.id === current.parentJobTitleId) ??
            (await getJobTitle(current.parentJobTitleId, context).catch(() => null))
          : null;
        if (!isMounted) return;

        setJobTitle(current);
        setParentOptions(
          buildParentOptions(activeJobTitles, currentParent, new Set([id, ...descendantIds])),
        );
        setSavedParent(current.parentJobTitleId ?? NO_PARENT);
        setSelectedParent(current.parentJobTitleId ?? NO_PARENT);

        // O `admin` não é oferecido aos cargos (ADR-030).
        const codes = (jobTitleRoles?.roles ?? []).map((role) => role.code);
        setRoleChoices(
          allRoles
            .filter((role) => !role.protected)
            .map((role) => ({ id: role.code, name: role.name }))
            .sort(byName),
        );
        setSavedRoles(codes);
        setSelectedRoles(codes);
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted) return;
        if (error?.code === "FORBIDDEN") setLoadState("forbidden");
        else if (error?.code === "JOB_TITLE_NOT_FOUND") setLoadState("not-found");
        else setLoadState("error");
      });

    return () => {
      isMounted = false;
    };
  }, [canEditParent, canRead, canReadRoles, id, permissionsLoaded, reloadKey, roles]);

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  /** Um único perfil: marcar outro troca a escolha. */
  function chooseRole(code) {
    setRolesFieldError(null);
    setRolesSaveError(null);
    setSelectedRoles([code]);
  }

  function changeParent(value) {
    setParentSaveError(null);
    setSelectedParent(value);
  }

  function rejectParent(parentId, message) {
    setRejectedParents((current) => ({ ...current, [parentId]: message }));
  }

  function cancelRoles() {
    const reset = () => {
      setSelectedRoles(savedRoles);
      setRolesFieldError(null);
      setRolesSaveError(null);
    };
    if (isRolesDirty) setDialog(discardChangesDialog(reset));
    else reset();
  }

  /** "Salvar perfil": só o perfil, sem o cargo superior. */
  function saveRoles() {
    setRolesSaveError(null);

    if (selectedRoles.length === 0) {
      // O cargo nunca fica sem perfil (ADR-030): a gravação não é enviada.
      setRolesFieldError(JOB_TITLE_WITHOUT_ROLES_MESSAGE);
      return undefined;
    }

    // Um cargo gravado com mais de um perfil (o ADR-030 permite) ficaria só com
    // o escolhido: a gravação pede confirmação antes (revisão do sura-app#39).
    if (savedRoles.length > 1) {
      setDialog(replaceMultipleRolesDialog(savedRoles.length, sendRoles));
      return undefined;
    }

    return sendRoles();
  }

  async function sendRoles() {
    setDialog(null);
    setIsSavingRoles(true);
    // A ordem das opções: a lista enviada é a completa.
    const codes = roleChoices.map((role) => role.id).filter((code) => selectedRoles.includes(code));

    try {
      const result = await replaceJobTitleRoles(id, { roles: codes }, { roles });
      const savedCodes = result.roles.map((role) => role.code);
      setSavedRoles(savedCodes);
      setSelectedRoles(savedCodes);
      setDialog(savedDialog("O perfil do cargo foi salvo e registrado."));
    } catch (error) {
      if (error?.code === "SESSION_ENDED") return;
      if (error?.code === "FORBIDDEN") setDialog(forbiddenDialog("os perfis do cargo"));
      else setRolesSaveError(jobTitleRolesErrorMessage(error));
    } finally {
      setIsSavingRoles(false);
    }
  }

  /** "Salvar alterações (1)": só `parentJobTitleId`, sem perfis, nome nem descrição. */
  async function saveParent() {
    setParentSaveError(null);

    if (selectedParent === id) {
      // A recusa não depende do servidor: nada é enviado.
      rejectParent(id, PARENT_IS_SELF_MESSAGE);
      return;
    }

    setIsSavingParent(true);
    const parentJobTitleId = selectedParent === NO_PARENT ? null : selectedParent;

    try {
      const result = await updateJobTitleParent(id, { parentJobTitleId }, { roles });
      setJobTitle(result);
      setSavedParent(result.parentJobTitleId ?? NO_PARENT);
      setSelectedParent(result.parentJobTitleId ?? NO_PARENT);
      setDialog(savedDialog("O cargo superior foi salvo e registrado."));
    } catch (error) {
      if (error?.code === "SESSION_ENDED") return;

      // A árvore ou a situação do cargo escolhido mudou depois que a tela
      // carregou: a escolha fica no campo, com a mensagem, e o salvar fica
      // desabilitado até outra escolha (VINC 13.1 e 13.2).
      const fieldMessage = parentFieldError(error, { jobTitleId: id, parentJobTitleId });
      if (fieldMessage) rejectParent(selectedParent, fieldMessage);
      else if (error?.code === "FORBIDDEN") setDialog(forbiddenDialog("o cargo superior"));
      else setParentSaveError(SAVE_ERROR_MESSAGES.jobTitleParent);
    } finally {
      setIsSavingParent(false);
    }
  }

  function renderRolesBlock() {
    if (!canReadRoles) return null;

    return (
      <>
        {rolesSaveError ? (
          <InlineNotice message={rolesSaveError} tone={NOTICE_TONES.ERROR} />
        ) : null}
        <LinkChecklist
          choices={roleChoices}
          disabled={!canEditRoles || isSavingRoles}
          error={rolesFieldError}
          onToggle={chooseRole}
          selectedIds={selectedRoles}
          single
          title="Perfil do cargo"
        >
          {savedRoles.length === 0 ? (
            <InlineNotice message={JOB_TITLE_HAS_NO_ROLES_NOTICE} tone={NOTICE_TONES.ERROR} />
          ) : null}
          {savedRoles.length > 1 ? (
            <InlineNotice
              message={describeMultipleRoles(savedRoles.length)}
              tone={NOTICE_TONES.ERROR}
            />
          ) : null}
          <Text style={styles.note}>{JOB_TITLE_ROLES_NOTE}</Text>
        </LinkChecklist>
        {canEditRoles ? (
          <SelectionActions
            isSaving={isSavingRoles}
            onCancel={cancelRoles}
            onSave={saveRoles}
            saveDisabled={!isRolesDirty}
            saveLabel="Salvar perfil"
          />
        ) : null}
      </>
    );
  }

  function renderParentBlock() {
    // VINC 05.2.2: nenhum cargo pode ficar acima deste, só "Sem cargo superior".
    // O próprio cargo e os que estão abaixo dele já saíram das opções.
    const hasOtherJobTitles = parentOptions.some((option) => option.value !== NO_PARENT);

    return (
      <>
        {parentSaveError ? (
          <InlineNotice message={parentSaveError} tone={NOTICE_TONES.ERROR} />
        ) : null}
        <LinkSection title="Árvore de cargos">
          {hasOtherJobTitles ? (
            <>
              {canEditParent ? (
                <SelectField
                  error={parentFieldMessage}
                  fieldStyle={styles.parentField}
                  label="Cargo superior"
                  labelStyle={styles.parentLabel}
                  onChange={changeParent}
                  options={parentOptions}
                  placeholder={NO_PARENT_LABEL}
                  value={selectedParent}
                  valueStyle={styles.parentValue}
                />
              ) : (
                <Text style={styles.value}>
                  {parentOptions.find((option) => option.value === savedParent)?.label ??
                    NO_PARENT_LABEL}
                </Text>
              )}
              <Text style={styles.note}>Quem fica acima deste cargo na árvore de cargos.</Text>
            </>
          ) : (
            <StateCard
              action={
                // As permissões do cadastro de cargo (D13 da SPEC-008); abre o
                // mesmo cadastro da tela de cargos, sem `origin` (FR-012).
                canCreateJobTitle(sessionPermissions)
                  ? { label: "Adicionar cargo", onPress: () => router.push("/job-titles/new") }
                  : undefined
              }
              description="Cadastre um cargo para escolher o cargo superior."
              icon="sector"
              title="Nenhum cargo disponível"
            />
          )}
        </LinkSection>
      </>
    );
  }

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError entity="o cargo" onRetry={permissionsFailed ? reloadPermissions : retryLoad} />
      );
    }

    if ((permissionsLoaded && !canRead) || loadState === "forbidden") {
      return <LinkNoAccess access="a visualização de cargos" />;
    }

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar", onPress: requestLeave }}
          description="Este cargo não existe mais. Volte à lista e tente de novo."
          icon="sector"
          title="Cargo não encontrado"
        />
      );
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading count={5} entity="o cargo" />;

    // O bloco de perfis fica abaixo da "Árvore de cargos" (DEC-033 q3).
    return (
      <>
        {renderParentBlock()}
        {renderRolesBlock()}
      </>
    );
  }

  // A barra fixa é só do cargo superior (DEC-033 q3), a quem pode editá-lo.
  const hasOtherJobTitles = parentOptions.some((option) => option.value !== NO_PARENT);
  const showActionBar =
    canEditParent &&
    hasOtherJobTitles &&
    permissionsLoaded &&
    !permissionsFailed &&
    loadState === "ready";

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar"
          onBack={requestLeave}
          subtitle="Defina quem fica acima deste cargo."
          title={jobTitle?.name ? `Cargo superior — ${jobTitle.name}` : "Cargo superior"}
        />
        {renderContent()}
      </ScrollView>

      {showActionBar ? (
        <SelectionActions
          changesCount={parentChangesCount}
          fixed
          isSaving={isSavingParent}
          onCancel={requestLeave}
          onSave={saveParent}
          saveDisabled={selectedParent in rejectedParents}
        />
      ) : null}

      <AppModal
        {...(dialog ?? {})}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  // VINC 05.2: rótulo de 16 em caixa normal, caixa de 40 com borda de 1,5 e
  // raio 8, valor de 14 e ajuda de 14 em grey 400.
  parentLabel: {
    fontSize: 16,
    lineHeight: 24,
    letterSpacing: 0,
    textTransform: "none",
    ...fontVariants.inter.medium,
    color: colors.palette.grey[900],
  },
  parentField: {
    height: 40,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderWidth: 1.5,
    borderRadius: 8,
  },
  parentValue: { fontSize: 14, lineHeight: 20, color: colors.palette.grey[900] },
  note: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[400],
  },
  value: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.primary,
  },
});
