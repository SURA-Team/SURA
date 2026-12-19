import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import StateCard from "@/components/ui/StateCard";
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
  typeSectorsReachDialog,
} from "@/features/links/link-dialogs";
import { listAllActiveSectors } from "@/features/links/link-loaders";
import {
  CONFLICT_TITLE,
  CREATED_SECTOR_TOAST,
  OFFLINE_SELECTION_MESSAGE,
  SAVED_TOAST,
  SERVICE_UNAVAILABLE_MESSAGE,
  SERVICE_UNAVAILABLE_TITLE,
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
 * Envia sempre a lista completa, depois do aviso de alcance (VINC 08.08) e com
 * o `ETag` da leitura em `If-Match`. Com HTTP 412, nada foi salvo: a seleção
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
  const [showEmptyError, setShowEmptyError] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [saveFailure, setSaveFailure] = useState(null);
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
    setSaveFailure(null);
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
      setToast(SAVED_TOAST);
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
          // Nada foi alterado; a seleção continua na tela (VINC 08.21 e 08.22).
          const failure = saveFailureKind(error);
          if (failure) {
            setSaveFailure(failure);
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

  function handleSave() {
    clearFeedback();

    if (selectedIds.length === 0) {
      // VINC 08.11: não é enviada.
      setShowEmptyError(true);
      return;
    }

    setDialog(typeSectorsReachDialog(typeLabel, saveToType, propertiesCount));
  }

  function renderSaveFailure() {
    if (saveFailure === "unavailable") {
      return (
        <InlineAlert
          action={{ label: RETRY_LABEL, onPress: saveToType }}
          description={SERVICE_UNAVAILABLE_MESSAGE}
          title={SERVICE_UNAVAILABLE_TITLE}
          tone={ALERT_TONES.DANGER}
        />
      );
    }

    if (saveFailure === "offline") {
      return (
        <InlineAlert
          action={{ label: RETRY_LABEL, onPress: saveToType }}
          title={OFFLINE_SELECTION_MESSAGE}
          tone={ALERT_TONES.WARNING}
        />
      );
    }

    return null;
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
          icon="sector"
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
        {...(dialog ?? {})}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      />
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
    paddingTop: 24,
    gap: 16,
  },
});
