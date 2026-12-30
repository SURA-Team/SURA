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
import {
  EMPTY_SELECTION_MESSAGE,
  describeBlockedRemoval,
  typeSectorsErrorMessage,
} from "@/features/links/link-blocked-removal";
import {
  blockedRemovalDialog,
  forbiddenDialog,
  linkSaveUnavailableDialog,
  typeSectorsScopeDialog,
} from "@/features/links/link-dialogs";
import { listAllActiveSectors } from "@/features/links/link-loaders";
import {
  CONFLICT_TITLE,
  CREATED_SECTOR_TOAST,
  OFFLINE_SELECTION_MESSAGE,
  SAVED_TOAST,
  buildChoices,
  conflictDescription,
  countSelectionChanges,
  describeListChanges,
  describeSelectionPropertyTypes,
  getPropertyTypeLinkLabel,
  readOnlyNotice,
  saveFailureKind,
  selectionBadges,
} from "@/features/links/link-messages";
import useLeaveGuard from "@/features/links/use-leave-guard";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { propertyTypesOfPresence } from "@/features/sectors/sector-presentation";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getPropertyTypeSectors,
  getPropertyTypeSectorsRemovalImpact,
  replacePropertyTypeSectors,
} from "@/services/sectors/sectors-service";
import { colors } from "@/theme";

const PROPERTY_TYPES = ["hotel", "headquarters"];
const RETRY_LABEL = "Tentar novamente";

/**
 * Setores ativos do catálogo, com a linha secundária dos tipos de propriedade
 * em que o setor existe, como "Hotéis e Sede" (VINC 08.06; D16 da SPEC-008).
 */
async function loadActiveSectorChoices() {
  const sectors = await listAllActiveSectors();

  return sectors.map((sector) => {
    const description = describeSelectionPropertyTypes(propertyTypesOfPresence(sector.presence));
    return description ? { id: sector.id, name: sector.name, description } : sector;
  });
}

/**
 * Vínculos → Propriedades → setores do tipo (VINC 08.06 a 08.22; seção 6.2 da
 * Especificação de UX/UI — Vínculos; ADR-017). É a fonte única da edição dos
 * setores do tipo: a tela PROP 06.x não vale (FR-019 da SPEC-008; DOC-071 q5).
 *
 * Oferece todos os setores ativos, com os do tipo já marcados, e o
 * "+ Adicionar setor", que abre o cadastro de setor e volta com o setor novo
 * marcado, sem gravar (FR-018; D14 e D16 da pesquisa da SPEC-008). Cada linha
 * mudada mostra o selo "Adicionado", "Retirado" ou "Novo" (FR-021; DEC-064 q1).
 *
 * Com setor saindo do tipo, a consulta prévia ao salvar decide entre o bloqueio
 * (VINC 10.03) e o aviso de alcance com os convites a cancelar (VINC 10.01 e
 * 10.02; SPEC-010, D16). Envia sempre a lista completa, depois do aviso de
 * alcance e com o `ETag` da leitura em `If-Match`. Com HTTP 412, nada foi salvo: a seleção
 * fica na tela, o aviso "Esta lista foi alterada" aparece, e o salvar vira
 * "Atualizar e revisar" (VINC 08.19).
 */
export default function LinkPropertyTypeSectorsScreen() {
  const params = useLocalSearchParams();
  const type = Array.isArray(params.type) ? params.type[0] : params.type;
  const {
    permissions,
    sessionPermissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
    serviceContext,
  } = useLinkPermissionsState();
  const { roles } = serviceContext;
  const canRead = permissions.includes(PERMISSIONS.SECTORS_READ);
  const canEdit = permissions.includes(PERMISSIONS.PROPERTY_TYPE_SECTORS_UPDATE);
  const canCreateSector = canEdit && sessionPermissions.includes(PERMISSIONS.SECTORS_CREATE);
  const typeLabel = getPropertyTypeLinkLabel(type);
  const isKnownType = PROPERTY_TYPES.includes(type);

  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [choices, setChoices] = useState([]);
  const [saved, setSaved] = useState({ sectors: [], etag: null });
  const [propertiesCount, setPropertiesCount] = useState(undefined);
  const [selectedIds, setSelectedIds] = useState([]);
  const [createdIds, setCreatedIds] = useState([]);
  const [isSaving, setIsSaving] = useState(false);
  const [checkingRemoval, setCheckingRemoval] = useState(false);
  const [showEmptyError, setShowEmptyError] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [isOffline, setIsOffline] = useState(false);
  const [isConflict, setIsConflict] = useState(false);
  const [changesNotice, setChangesNotice] = useState(null);
  const [toast, setToast] = useState(null);
  const [dialog, setDialog] = useState(null);
  const hasLoaded = useRef(false);

  const savedIds = saved.sectors.map((sector) => sector.id);
  const changesCount = countSelectionChanges(savedIds, selectedIds);
  const isDirty = canEdit && changesCount > 0;
  const hideToast = useCallback(() => setToast(null), []);

  const { requestLeave } = useLeaveGuard({
    isDirty,
    fallback: "/links/properties",
    setDialog,
  });

  useEffect(() => {
    if (!isKnownType || !permissionsLoaded || !canRead) return undefined;

    let isMounted = true;

    Promise.all([loadActiveSectorChoices(), getPropertyTypeSectors(type)])
      .then(([available, current]) => {
        if (!isMounted) return;
        setChoices(buildChoices({ available, current: current.sectors }));
        setSaved({ sectors: current.sectors, etag: current.etag });
        setPropertiesCount(current.propertiesCount);
        setSelectedIds(current.sectors.map((sector) => sector.id));
        setCreatedIds([]);
        setLoadState("ready");
        hasLoaded.current = true;
      })
      .catch((error) => {
        if (isMounted) setLoadState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [canRead, isKnownType, permissionsLoaded, reloadKey, type]);

  // Ao voltar do cadastro de setor ("+ Adicionar setor"), o setor novo passa a
  // ser oferecido e volta marcado, com o selo "Novo" e o aviso "Setor
  // cadastrado e marcado. Salve para aplicar.", sem desfazer a seleção em
  // andamento nem gravar nada (FR-018 da SPEC-008; VINC 08.13).
  useFocusEffect(
    useCallback(() => {
      if (!hasLoaded.current) return undefined;

      const created = takeItemHandoff(HANDOFF_KINDS.CREATED_SECTOR);
      if (!created) return undefined;

      let isMounted = true;
      loadActiveSectorChoices()
        .then((available) => {
          if (!isMounted) return;
          setChoices((current) => buildChoices({ available, current }));
          if (!available.some((sector) => sector.id === created.id)) return;

          setSelectedIds((current) =>
            current.includes(created.id) ? current : [...current, created.id],
          );
          setCreatedIds((current) =>
            current.includes(created.id) ? current : [...current, created.id],
          );
          setToast(CREATED_SECTOR_TOAST);
        })
        .catch(() => {});

      return () => {
        isMounted = false;
      };
    }, []),
  );

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  function clearFeedback() {
    setSaveError(null);
    setIsOffline(false);
    setShowEmptyError(false);
    setChangesNotice(null);
  }

  function toggle(sectorId) {
    clearFeedback();
    setSelectedIds((current) =>
      current.includes(sectorId)
        ? current.filter((id) => id !== sectorId)
        : [...current, sectorId],
    );
  }

  /** "Limpar seleção": desmarca todos, sem gravar (FR-005; DEC-033 q2). */
  function clearSelection() {
    clearFeedback();
    setSelectedIds([]);
  }

  /** Abre o cadastro de setor; a volta é tratada no foco (FR-018). */
  function openNewSector() {
    startItemHandoff(HANDOFF_KINDS.CREATED_SECTOR);
    router.push({ pathname: "/sectors/new", params: { origin: LINKS_ORIGIN } });
  }

  /**
   * "Atualizar e revisar": a lista atual e o novo `ETag`; a pessoa refaz a
   * seleção sobre ela. Os setores marcados e não gravados saem (D14).
   */
  async function reloadAfterConflict() {
    const before = saved.sectors;

    try {
      const [available, latest] = await Promise.all([
        loadActiveSectorChoices(),
        getPropertyTypeSectors(type),
      ]);
      setSaved({ sectors: latest.sectors, etag: latest.etag });
      setSelectedIds(latest.sectors.map((sector) => sector.id));
      setChoices(buildChoices({ available, current: latest.sectors }));
      setCreatedIds([]);
      setIsConflict(false);
      setChangesNotice(describeListChanges(before, latest.sectors, "Setores"));
    } catch {
      setSaveError("Não foi possível recarregar a lista. Tente novamente em instantes.");
    }
  }

  async function saveToType() {
    // Fecha a confirmação: a barra mostra "Salvando…" (VINC 08.09).
    setDialog(null);
    setIsSaving(true);
    clearFeedback();

    // A ordem das opções, sem repetidos: a lista enviada é a completa (ADR-017).
    const sectorIds = choices
      .map((sector) => sector.id)
      .filter((id) => selectedIds.includes(id));

    try {
      const result = await replacePropertyTypeSectors(
        type,
        { sectorIds },
        { etag: saved.etag, roles },
      );

      setSaved({ sectors: result.sectors, etag: result.etag });
      setSelectedIds(result.sectors.map((sector) => sector.id));
      setCreatedIds([]);
      // VINC 10.07: com convites cancelados, o aviso traz a quantidade.
      setToast(
        cancelledInvitationsNotice(SAVED_TOAST, result.effects?.cancelledInvitationsCount) ??
          SAVED_TOAST,
      );
    } catch (error) {
      switch (error?.code) {
        case "SECTOR_HAS_LINKED_USERS":
          setDialog(blockedRemovalDialog(describeBlockedRemoval(error.details), "building"));
          return;
        // 428 chega quando a leitura não trouxe `ETag` (ADR-017): recarregar
        // também resolve.
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED":
          setIsConflict(true);
          return;
        case "SESSION_ENDED":
          return;
        default: {
          // Nada foi alterado; a seleção continua na tela: 503 no VINC 10.08 e
          // sem internet no VINC 08.22.
          const failure = saveFailureKind(error);
          if (failure === "unavailable") {
            setDialog(linkSaveUnavailableDialog(saveToType));
          } else if (failure === "offline") {
            setIsOffline(true);
          } else if (error?.code === "FORBIDDEN" && error?.details?.requiredPermission) {
            setDialog(forbiddenDialog("os setores do tipo"));
          } else {
            setSaveError(typeSectorsErrorMessage(error));
          }
        }
      }
    } finally {
      setIsSaving(false);
    }
  }

  // Consulta prévia ao salvar (SPEC-010, D16): com setor saindo do tipo, o
  // bloqueio (VINC 10.03) ou o aviso de alcance com os convites a cancelar
  // (VINC 10.01); sem retirada, o aviso direto (VINC 10.02). Falha da consulta:
  // VINC 10.08, e "Tentar novamente" a repete (DEC-083 q1).
  async function handleSave() {
    clearFeedback();

    if (selectedIds.length === 0) {
      // VINC 08.11: não é enviada.
      setShowEmptyError(true);
      return;
    }

    const removed = saved.sectors.filter((sector) => !selectedIds.includes(sector.id));

    if (removed.length === 0) {
      setDialog(typeSectorsScopeDialog(typeLabel, { propertiesCount }, saveToType));
      return;
    }

    setCheckingRemoval(true);

    try {
      const impact = await getPropertyTypeSectorsRemovalImpact(
        type,
        { sectorIds: removed.map((sector) => sector.id) },
        { roles },
      );

      setDialog(
        impact.blocked
          ? blockedRemovalDialog(describeBlockedRemoval(impact.details), "building")
          : typeSectorsScopeDialog(
              typeLabel,
              {
                removedSectorNames: removed.map((sector) => sector.name),
                pendingInvitationsCount: impact.details?.effects?.pendingInvitationsCount,
                propertiesCount,
              },
              saveToType,
            ),
      );
    } catch (error) {
      if (error?.code === "SESSION_ENDED") return;
      setDialog(
        error?.code === "FORBIDDEN" && error?.details?.requiredPermission
          ? forbiddenDialog("os setores do tipo")
          : linkSaveUnavailableDialog(retryCheck),
      );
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
        action={{ label: RETRY_LABEL, onPress: saveToType }}
        title={OFFLINE_SELECTION_MESSAGE}
        tone={ALERT_TONES.WARNING}
      />
    );
  }

  const hasNoAccess = (permissionsLoaded && !canRead) || loadState === "forbidden";

  function renderContent() {
    if (!isKnownType) {
      return (
        <StateCard
          action={{ label: "Voltar", onPress: requestLeave }}
          description="Não encontramos este tipo de propriedade. Volte e tente de novo."
          icon="building"
          title="Tipo de propriedade não encontrado"
        />
      );
    }

    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError
          entity="os setores do tipo"
          onRetry={permissionsFailed ? reloadPermissions : retryLoad}
        />
      );
    }

    if (hasNoAccess) return <LinkNoAccess />;

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading count={5} entity="setores" />;

    if (choices.length === 0) {
      return (
        <StateCard
          action={
            canCreateSector
              ? { label: "Adicionar setor", onPress: openNewSector, primary: true }
              : undefined
          }
          description="Cadastre um setor para vinculá-lo a este tipo de propriedade."
          icon="list"
          title="Nenhum setor ativo cadastrado"
        />
      );
    }

    return (
      <>
        {canEdit ? null : (
          <InlineAlert title={readOnlyNotice("os setores deste tipo")} tone={ALERT_TONES.INFO} />
        )}
        {isConflict ? (
          <InlineAlert
            description={conflictDescription("os setores")}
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
          description={`Os setores marcados ficam disponíveis nas propriedades do tipo ${typeLabel}.`}
          disabled={!canEdit || isSaving}
          error={showEmptyError ? EMPTY_SELECTION_MESSAGE : null}
          footer={
            canCreateSector ? (
              <ChecklistAddLink label="Adicionar setor" onPress={openNewSector} />
            ) : null
          }
          onClear={canEdit ? clearSelection : undefined}
          onToggle={toggle}
          selectedIds={selectedIds}
          title="Setores do tipo"
        />
      </>
    );
  }

  // `sections`, `records` e `more` são o conteúdo dos VINC 10.x; o resto vai para o `AppModal`.
  const { sections, records, more, ...dialogProps } = dialog ?? {};

  // A barra fixa aparece a quem pode editar também enquanto carrega, sem
  // setores e com erro de carga, com o salvar desabilitado (VINC 08.14 a
  // 08.16; FR-013). Sem acesso ou só para ver, não aparece (08.12 e 08.17).
  const showActionBar = isKnownType && permissionsLoaded && canEdit && !hasNoAccess;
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
            subtitle="Marque os setores usados nas propriedades deste tipo."
            title={`Setores — ${typeLabel}`}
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
    // VINC 08.06: 24 até o "Voltar", contando os 13 da área de toque dele.
    paddingTop: 11,
    gap: 16,
  },
});
