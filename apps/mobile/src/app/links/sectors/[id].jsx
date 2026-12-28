import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import ImpactRecords from "@/components/ui/ImpactRecords";
import ImpactSections from "@/components/ui/ImpactSections";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import PageHeading from "@/components/ui/PageHeading";
import StateCard from "@/components/ui/StateCard";
import { cancelledInvitationsNotice } from "@/features/impact/impact-messages";
import LinkChecklist, { ChecklistAddLink } from "@/features/links/components/LinkChecklist";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import LinkToast from "@/features/links/components/LinkToast";
import SelectionActions from "@/features/links/components/SelectionActions";
import {
  HANDOFF_KINDS,
  LINKS_ORIGIN,
  startItemHandoff,
  takeItemHandoff,
} from "@/features/links/item-handoff";
import { describeBlockedJobTitles } from "@/features/links/link-blocked-removal";
import {
  blockedRemovalDialog,
  emptySectorJobTitlesDialog,
  forbiddenDialog,
  inactiveSectorDialog,
  linkSaveUnavailableDialog,
  sectorJobTitlesRemovalDialog,
} from "@/features/links/link-dialogs";
import { listAllActiveJobTitles } from "@/features/links/link-loaders";
import {
  CONFLICT_TITLE,
  CREATED_JOB_TITLE_TOAST,
  OFFLINE_SELECTION_MESSAGE,
  SAVED_TOAST,
  buildChoices,
  conflictDescription,
  countSelectionChanges,
  describeListChanges,
  readOnlyNotice,
  saveFailureKind,
  sectorJobTitlesErrorMessage,
  selectionBadges,
} from "@/features/links/link-messages";
import { canCreateJobTitle } from "@/features/links/link-permissions";
import useLeaveGuard from "@/features/links/use-leave-guard";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getSector,
  getSectorJobTitles,
  getSectorJobTitlesRemovalImpact,
  replaceSectorJobTitles,
} from "@/services/sectors/sectors-service";
import { colors } from "@/theme";

const RETRY_LABEL = "Tentar novamente";

/** As linhas dos cargos mostram só o nome (VINC 08.29). */
function toNameOnly(items = []) {
  return items.map(({ id, name }) => ({ id, name }));
}

/**
 * Cargos oferecidos: os ativos do catálogo. PENDENTE na especificação (seção 4):
 * a Matriz não diz se quem edita os cargos do setor também lê o catálogo. Sem
 * `structures.jobTitles.read`, a tela oferece só os cargos já vinculados.
 */
async function loadAvailableJobTitles(permissions, context) {
  if (!permissions.includes(PERMISSIONS.JOB_TITLES_READ)) return [];

  return toNameOnly(await listAllActiveJobTitles(context));
}

/**
 * Vínculos → Setores → cargos do setor (VINC 08.29 a 08.43; seção 6.3 da
 * Especificação de UX/UI — Vínculos; FEAT-ORG-004).
 *
 * Oferece todos os cargos ativos, com os do setor já marcados, e o
 * "+ Adicionar cargo", que abre o cadastro de cargo e volta com o cargo novo
 * marcado, sem gravar (FR-018; D14 e D16 da pesquisa da SPEC-008). Cada linha
 * mudada mostra o selo "Adicionado", "Retirado" ou "Novo" (FR-021; DEC-064 q1).
 *
 * Com cargo saindo do setor, a consulta prévia ao salvar decide entre o bloqueio
 * (VINC 10.06) e a confirmação com os convites a cancelar (VINC 10.04 e 10.05;
 * SPEC-010, D16).
 *
 * Envia a lista completa, que pode ser vazia depois da confirmação "O setor vai
 * ficar sem cargos" (FR-022; DEC-064 q2), com o `ETag` da leitura em
 * `If-Match`. Com HTTP 412, nada foi salvo: a seleção fica na tela, o aviso
 * "Esta lista foi alterada" aparece, e o salvar vira "Atualizar e revisar"
 * (VINC 08.40).
 */
export default function LinkSectorJobTitlesScreen() {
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
  const canRead = permissions.includes(PERMISSIONS.SECTORS_READ);
  const canEdit = permissions.includes(PERMISSIONS.SECTOR_JOB_TITLES_UPDATE);
  // As permissões do cadastro de cargo, sobre as da sessão (D13 da SPEC-008).
  const canAddJobTitle = canEdit && canCreateJobTitle(sessionPermissions);

  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [sectorName, setSectorName] = useState("");
  const [choices, setChoices] = useState([]);
  const [saved, setSaved] = useState({ jobTitles: [], etag: null });
  const [selectedIds, setSelectedIds] = useState([]);
  const [createdIds, setCreatedIds] = useState([]);
  const [isSaving, setIsSaving] = useState(false);
  const [checkingRemoval, setCheckingRemoval] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [isOffline, setIsOffline] = useState(false);
  const [isConflict, setIsConflict] = useState(false);
  const [changesNotice, setChangesNotice] = useState(null);
  const [toast, setToast] = useState(null);
  const [dialog, setDialog] = useState(null);
  const hasLoaded = useRef(false);

  const savedIds = saved.jobTitles.map((jobTitle) => jobTitle.id);
  const changesCount = countSelectionChanges(savedIds, selectedIds);
  const isDirty = canEdit && changesCount > 0;
  const hideToast = useCallback(() => setToast(null), []);

  const { requestLeave } = useLeaveGuard({ isDirty, fallback: "/links/sectors", setDialog });

  useEffect(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;

    Promise.all([
      getSector(id),
      getSectorJobTitles(id),
      loadAvailableJobTitles(permissions, { roles }),
    ])
      .then(([{ sector }, current, available]) => {
        if (!isMounted) return;
        setSectorName(sector.name);
        setChoices(buildChoices({ available, current: toNameOnly(current.jobTitles) }));
        setSaved({ jobTitles: current.jobTitles, etag: current.etag });
        setSelectedIds(current.jobTitles.map((jobTitle) => jobTitle.id));
        setCreatedIds([]);
        setLoadState("ready");
        hasLoaded.current = true;
      })
      .catch((error) => {
        if (!isMounted) return;
        if (error?.code === "FORBIDDEN") setLoadState("forbidden");
        else if (error?.code === "SECTOR_NOT_FOUND") setLoadState("not-found");
        else setLoadState("error");
      });

    return () => {
      isMounted = false;
    };
  }, [canRead, id, permissions, permissionsLoaded, reloadKey, roles]);

  // Ao voltar do cadastro de cargo ("+ Adicionar cargo"), o cargo novo passa a
  // ser oferecido e volta marcado, com o selo "Novo" e o aviso "Cargo
  // cadastrado e marcado. Salve para aplicar.", sem desfazer a seleção em
  // andamento nem gravar nada (FR-018 da SPEC-008; VINC 08.34).
  useFocusEffect(
    useCallback(() => {
      if (!hasLoaded.current) return undefined;

      const created = takeItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE);
      if (!created) return undefined;

      let isMounted = true;
      loadAvailableJobTitles(permissions, { roles })
        .then((available) => {
          if (!isMounted) return;
          setChoices((current) => buildChoices({ available, current }));
          if (!available.some((jobTitle) => jobTitle.id === created.id)) return;

          setSelectedIds((current) =>
            current.includes(created.id) ? current : [...current, created.id],
          );
          setCreatedIds((current) =>
            current.includes(created.id) ? current : [...current, created.id],
          );
          setToast(CREATED_JOB_TITLE_TOAST);
        })
        .catch(() => {});

      return () => {
        isMounted = false;
      };
    }, [permissions, roles]),
  );

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  function clearFeedback() {
    setSaveError(null);
    setIsOffline(false);
    setChangesNotice(null);
  }

  function toggle(jobTitleId) {
    clearFeedback();
    setSelectedIds((current) =>
      current.includes(jobTitleId)
        ? current.filter((item) => item !== jobTitleId)
        : [...current, jobTitleId],
    );
  }

  /** Abre o cadastro de cargo; a volta é tratada no foco (FR-018). */
  function openNewJobTitle() {
    startItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE);
    router.push({ pathname: "/job-titles/new", params: { origin: LINKS_ORIGIN } });
  }

  /**
   * "Atualizar e revisar": a lista atual e o novo `ETag`; a pessoa refaz a
   * seleção sobre ela. Os cargos marcados e não gravados saem (D14).
   */
  async function reloadAfterConflict() {
    const before = saved.jobTitles;

    try {
      const [latest, available] = await Promise.all([
        getSectorJobTitles(id),
        loadAvailableJobTitles(permissions, { roles }),
      ]);
      setSaved({ jobTitles: latest.jobTitles, etag: latest.etag });
      setSelectedIds(latest.jobTitles.map((jobTitle) => jobTitle.id));
      setChoices(buildChoices({ available, current: toNameOnly(latest.jobTitles) }));
      setCreatedIds([]);
      setIsConflict(false);
      setChangesNotice(describeListChanges(before, latest.jobTitles, "Cargos"));
    } catch {
      setSaveError("Não foi possível recarregar a lista. Tente novamente em instantes.");
    }
  }

  async function saveToSector() {
    // Fecha a confirmação: a barra mostra "Salvando…" (VINC 08.09).
    setDialog(null);
    setIsSaving(true);
    clearFeedback();

    // A ordem das opções, sem repetidos: a lista enviada é a completa.
    const jobTitleIds = choices.map((item) => item.id).filter((item) => selectedIds.includes(item));

    try {
      const result = await replaceSectorJobTitles(
        id,
        { jobTitleIds },
        { etag: saved.etag, roles },
      );

      setSaved({ jobTitles: result.jobTitles, etag: result.etag });
      setSelectedIds(result.jobTitles.map((jobTitle) => jobTitle.id));
      setCreatedIds([]);
      // VINC 10.07: com convites cancelados, o aviso traz a quantidade.
      setToast(
        cancelledInvitationsNotice(SAVED_TOAST, result.effects?.cancelledInvitationsCount) ??
          SAVED_TOAST,
      );
    } catch (error) {
      switch (error?.code) {
        case "JOB_TITLE_HAS_LINKED_USERS":
          setDialog(
            blockedRemovalDialog(describeBlockedJobTitles(error.details, sectorName), "user"),
          );
          return;
        case "SECTOR_ALREADY_INACTIVE":
          setDialog(inactiveSectorDialog());
          return;
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED":
          setIsConflict(true);
          return;
        case "FORBIDDEN":
          setDialog(forbiddenDialog("os cargos do setor"));
          return;
        case "SESSION_ENDED":
          return;
        default: {
          // Nada foi alterado; a seleção continua na tela: 503 no VINC 10.08 e
          // sem internet no VINC 08.43.
          const failure = saveFailureKind(error);
          if (failure === "unavailable") setDialog(linkSaveUnavailableDialog(saveToSector));
          else if (failure === "offline") setIsOffline(true);
          else setSaveError(sectorJobTitlesErrorMessage(error));
        }
      }
    } finally {
      setIsSaving(false);
    }
  }

  // A lista vazia é permitida, depois da confirmação (FR-022; DEC-064 q2).
  function confirmSelection() {
    if (selectedIds.length === 0) {
      setDialog(emptySectorJobTitlesDialog(saveToSector));
      return undefined;
    }

    return saveToSector();
  }

  // Consulta prévia ao salvar (SPEC-010, D16): com cargo saindo do setor, o
  // bloqueio (VINC 10.06) ou a confirmação com os convites a cancelar (VINC
  // 10.04 e 10.05); sem retirada, grava direto. Falha da consulta: VINC 10.08, e
  // "Tentar novamente" a repete (DEC-083 q1).
  async function handleSave() {
    clearFeedback();

    const removed = saved.jobTitles.filter((jobTitle) => !selectedIds.includes(jobTitle.id));

    if (removed.length === 0) {
      await confirmSelection();
      return;
    }

    setCheckingRemoval(true);

    try {
      const impact = await getSectorJobTitlesRemovalImpact(
        id,
        { jobTitleIds: removed.map((jobTitle) => jobTitle.id) },
        { roles },
      );

      setDialog(
        impact.blocked
          ? blockedRemovalDialog(describeBlockedJobTitles(impact.details, sectorName), "user")
          : sectorJobTitlesRemovalDialog(
              sectorName,
              removed.map((jobTitle) => jobTitle.name),
              { pendingInvitationsCount: impact.details?.effects?.pendingInvitationsCount },
              confirmSelection,
            ),
      );
    } catch (error) {
      switch (error?.code) {
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED":
          setIsConflict(true);
          return;
        case "FORBIDDEN":
          setDialog(forbiddenDialog("os cargos do setor"));
          return;
        case "SECTOR_ALREADY_INACTIVE":
          setDialog(inactiveSectorDialog());
          return;
        case "SESSION_ENDED":
          return;
        default:
          setDialog(linkSaveUnavailableDialog(retryCheck));
      }
    } finally {
      setCheckingRemoval(false);
    }
  }

  // "Tentar novamente" da consulta prévia: fecha o aviso e consulta de novo.
  function retryCheck() {
    setDialog(null);
    return handleSave();
  }

  function renderSaveFailure() {
    if (!isOffline) return null;

    return (
      <InlineAlert
        action={{ label: RETRY_LABEL, onPress: saveToSector }}
        title={OFFLINE_SELECTION_MESSAGE}
        tone={ALERT_TONES.WARNING}
      />
    );
  }

  const hasNoAccess = (permissionsLoaded && !canRead) || loadState === "forbidden";

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError
          entity="os cargos do setor"
          onRetry={permissionsFailed ? reloadPermissions : retryLoad}
        />
      );
    }

    if (hasNoAccess) return <LinkNoAccess />;

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar", onPress: requestLeave }}
          description="Este setor não existe mais. Volte à lista e tente de novo."
          icon="list"
          title="Setor não encontrado"
        />
      );
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading count={5} entity="cargos" />;

    if (choices.length === 0) {
      return (
        <StateCard
          action={
            canAddJobTitle
              ? { label: "Adicionar cargo", onPress: openNewJobTitle, primary: true }
              : undefined
          }
          description="Cadastre um cargo para incluí-lo neste setor."
          icon="user"
          title="Nenhum cargo ativo no catálogo"
        />
      );
    }

    return (
      <>
        {canEdit ? null : (
          <InlineAlert title={readOnlyNotice("os cargos deste setor")} tone={ALERT_TONES.INFO} />
        )}
        {isConflict ? (
          <InlineAlert
            description={conflictDescription("os cargos do setor")}
            title={CONFLICT_TITLE}
            tone={ALERT_TONES.WARNING}
          />
        ) : null}
        {renderSaveFailure()}
        {changesNotice ? (
          <InlineNotice message={changesNotice} tone={NOTICE_TONES.SUCCESS} />
        ) : null}
        {saveError ? <InlineNotice message={saveError} tone={NOTICE_TONES.ERROR} /> : null}

        <LinkChecklist
          badges={canEdit ? selectionBadges(savedIds, selectedIds, createdIds) : {}}
          choices={choices}
          description="Os cargos marcados ficam disponíveis para as pessoas deste setor."
          disabled={!canEdit || isSaving}
          footer={
            canAddJobTitle ? (
              <ChecklistAddLink label="Adicionar cargo" onPress={openNewJobTitle} />
            ) : null
          }
          onToggle={toggle}
          selectedIds={selectedIds}
          title="Cargos do setor"
        />
      </>
    );
  }

  // `sections`, `records` e `more` são o conteúdo dos VINC 10.x; o resto vai para o `AppModal`.
  const { sections, records, more, ...dialogProps } = dialog ?? {};

  // A barra fixa aparece a quem pode editar também enquanto carrega, sem
  // cargos e com erro de carga, com o salvar desabilitado (VINC 08.35 a
  // 08.37; FR-013). Sem acesso ou só para ver, não aparece (08.33 e 08.38).
  const showActionBar =
    permissionsLoaded && canEdit && !hasNoAccess && loadState !== "not-found";
  const canSave = loadState === "ready" && !permissionsFailed && choices.length > 0;

  return (
    <View style={styles.screen}>
      <View style={styles.body}>
        <ScrollView
          contentContainerStyle={styles.content}
          showsVerticalScrollIndicator={false}
        >
          <PageHeading
            backAccessibilityLabel="Voltar"
            onBack={requestLeave}
            subtitle="Marque os cargos que existem neste setor."
            title={sectorName ? `Cargos — ${sectorName}` : "Cargos do setor"}
            variant="frame"
          />
          {renderContent()}
        </ScrollView>
        <LinkToast message={toast} onHide={hideToast} />
      </View>

      {showActionBar ? (
        <SelectionActions
          changesCount={changesCount}
          fixed
          isConflict={isConflict}
          isSaving={isSaving}
          onCancel={requestLeave}
          onReload={reloadAfterConflict}
          onSave={handleSave}
          saveDisabled={!canSave}
        />
      ) : null}

      <AppModal
        {...dialogProps}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      >
        {sections ? <ImpactSections sections={sections} /> : null}
        {records ? <ImpactRecords more={more} records={records} /> : null}
      </AppModal>
      <LoadingOverlay accessibilityLabel="Verificando a retirada" visible={checkingRemoval} />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  body: { flex: 1 },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    // VINC 08.29: 24 até o "Voltar", contando os 13 da área de toque dele.
    paddingTop: 11,
    gap: 16,
  },
});
