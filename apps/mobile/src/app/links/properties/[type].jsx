import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import StateCard from "@/components/ui/StateCard";
import LinkChecklist from "@/features/links/components/LinkChecklist";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import SelectionActions from "@/features/links/components/SelectionActions";
import {
  BLOCKED_SECTOR_REMOVAL_TITLE,
  EMPTY_SELECTION_MESSAGE,
  collaboratorsFilterOf,
  describeBlockedRemoval,
  typeSectorsErrorMessage,
} from "@/features/links/link-blocked-removal";
import {
  blockedRemovalWithCollaboratorsDialog,
  forbiddenDialog,
  savedDialog,
  typeSectorsReachDialog,
} from "@/features/links/link-dialogs";
import {
  CONFLICT_TITLE,
  buildChoices,
  conflictDescription,
  countSelectionChanges,
  describeListChanges,
  getPropertyTypeLinkLabel,
} from "@/features/links/link-messages";
import {
  HANDOFF_KINDS,
  startItemHandoff,
  takeItemHandoff,
} from "@/features/links/item-handoff";
import useLeaveGuard from "@/features/links/use-leave-guard";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getPropertyTypeSectors,
  replacePropertyTypeSectors,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants } from "@/theme";

const PROPERTY_TYPES = ["hotel", "headquarters"];

/**
 * Lista completa de setores (VINC 15), que volta com os setores escolhidos
 * marcados, sem gravar (DEC-045; D15). Os setores que já estão na seleção
 * aparecem nela como "já vinculado".
 */
function openAddSectors(type, lockedIds) {
  startItemHandoff(HANDOFF_KINDS.SECTORS_TO_ADD, { lockedIds });
  router.push({ pathname: "/links/properties/add-sectors", params: { type } });
}

/**
 * Vínculos → Propriedades → setores do tipo (VINC 03.2 e estados, 09.1, 10.1,
 * 11.1, 12.1 e 14; seção 6.2 da Especificação de UX/UI — Vínculos; ADR-017).
 * É a fonte única da edição dos setores do tipo: a tela PROP 06.x não vale
 * (FR-019 da SPEC-008; DOC-071 q5).
 *
 * Mostra só os setores do tipo e os acrescentados pela lista completa, que o
 * "+ Adicionar setor" abre (DEC-045; D14 e D15 da pesquisa da SPEC-008).
 *
 * Envia sempre a lista completa, depois do aviso de alcance (VINC 14) e com o
 * `ETag` da leitura em `If-Match`. A barra fixa mostra "Salvar alterações (N)",
 * com N mudanças em relação à lista carregada. Com HTTP 412, nada foi salvo: a
 * seleção fica na tela, o aviso "Esta lista foi alterada" aparece, e o salvar
 * vira "Recarregar e revisar".
 */
export default function LinkPropertyTypeSectorsScreen() {
  const params = useLocalSearchParams();
  const type = Array.isArray(params.type) ? params.type[0] : params.type;
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
    serviceContext,
  } = useLinkPermissionsState();
  const { roles } = serviceContext;
  const canRead = permissions.includes(PERMISSIONS.SECTORS_READ);
  const canEdit = permissions.includes(PERMISSIONS.PROPERTY_TYPE_SECTORS_UPDATE);
  const typeLabel = getPropertyTypeLinkLabel(type);
  const isKnownType = PROPERTY_TYPES.includes(type);

  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [choices, setChoices] = useState([]);
  const [saved, setSaved] = useState({ sectors: [], etag: null });
  const [selectedIds, setSelectedIds] = useState([]);
  const [isSaving, setIsSaving] = useState(false);
  const [showEmptyError, setShowEmptyError] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [isConflict, setIsConflict] = useState(false);
  const [changesNotice, setChangesNotice] = useState(null);
  const [dialog, setDialog] = useState(null);
  const hasLoaded = useRef(false);

  const savedIds = saved.sectors.map((sector) => sector.id);
  const changesCount = countSelectionChanges(savedIds, selectedIds);
  const isDirty = canEdit && changesCount > 0;

  const { requestLeave } = useLeaveGuard({
    isDirty,
    fallback: "/links/properties",
    setDialog,
  });

  useEffect(() => {
    if (!isKnownType || !permissionsLoaded || !canRead) return undefined;

    let isMounted = true;

    getPropertyTypeSectors(type)
      .then((current) => {
        if (!isMounted) return;
        setChoices(buildChoices({ current: current.sectors }));
        setSaved({ sectors: current.sectors, etag: current.etag });
        setSelectedIds(current.sectors.map((sector) => sector.id));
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

  // Ao voltar da lista completa ("Adicionar N setores"), os setores escolhidos
  // entram na lista marcados, sem desfazer a seleção em andamento nem gravar
  // nada (FR-018 da SPEC-008; DEC-045).
  useFocusEffect(
    useCallback(() => {
      if (!hasLoaded.current) return;

      const picked = takeItemHandoff(HANDOFF_KINDS.SECTORS_TO_ADD);
      if (!picked?.length) return;

      setChoices((current) => buildChoices({ available: picked, current }));
      setSelectedIds((current) => [
        ...current,
        ...picked.map((sector) => sector.id).filter((id) => !current.includes(id)),
      ]);
    }, []),
  );

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  function clearFeedback() {
    setSaveError(null);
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

  /**
   * "Recarregar e revisar": a lista atual e o novo `ETag`; a pessoa refaz a
   * seleção sobre ela. Os setores acrescentados e não gravados saem (D14).
   */
  async function reloadAfterConflict() {
    const before = saved.sectors;

    try {
      const latest = await getPropertyTypeSectors(type);
      setSaved({ sectors: latest.sectors, etag: latest.etag });
      setSelectedIds(latest.sectors.map((sector) => sector.id));
      setChoices(buildChoices({ current: latest.sectors }));
      setIsConflict(false);
      setChangesNotice(describeListChanges(before, latest.sectors, "Setores"));
    } catch {
      setSaveError("Não foi possível recarregar a lista. Tente novamente em instantes.");
    }
  }

  async function saveToType() {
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
      setDialog(savedDialog());
    } catch (error) {
      switch (error?.code) {
        case "SECTOR_HAS_LINKED_USERS": {
          const filter = collaboratorsFilterOf(error.details);
          setDialog(
            blockedRemovalWithCollaboratorsDialog({
              title: BLOCKED_SECTOR_REMOVAL_TITLE,
              description: describeBlockedRemoval(error.details, typeLabel),
              onShowCollaborators: filter
                ? () => router.push({ pathname: "/users", params: filter })
                : undefined,
            }),
          );
          return;
        }
        // 428 chega quando a leitura não trouxe `ETag` (ADR-017): recarregar
        // também resolve.
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED":
          setDialog(null);
          setIsConflict(true);
          return;
        case "SESSION_ENDED":
          setDialog(null);
          return;
        default:
          // Nada foi alterado; a seleção continua na tela (seção 5.2).
          setDialog(null);
          if (error?.code === "FORBIDDEN" && error?.details?.requiredPermission) {
            setDialog(forbiddenDialog("os setores do tipo"));
          } else {
            setSaveError(typeSectorsErrorMessage(error));
          }
      }
    } finally {
      setIsSaving(false);
    }
  }

  function handleSave() {
    clearFeedback();

    if (selectedIds.length === 0) {
      // Seção 4.5 das Mensagens de Estrutura Organizacional: não é enviada.
      setShowEmptyError(true);
      return;
    }

    setDialog(typeSectorsReachDialog(typeLabel, saveToType));
  }

  const openAddList = () => openAddSectors(type, choices.map((sector) => sector.id));

  // VINC 03.2: botão de contorno no fim da lista do bloco (D5), que abre a
  // lista completa (DEC-045).
  const addSectorButton = canEdit ? (
    <Button
      buttonStyle={BUTTON_STYLES.OUTLINE}
      iconLeft="plus"
      iconSize={14}
      label="Adicionar setor"
      onPress={openAddList}
      size={BUTTON_SIZES.LARGE}
      style={styles.addButton}
      textStyle={styles.addButtonText}
    />
  ) : null;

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

    if ((permissionsLoaded && !canRead) || loadState === "forbidden") {
      return <LinkNoAccess access="a visualização de setores" />;
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading count={5} entity="setores" />;

    if (choices.length === 0) {
      // Seleção vazia: texto da DEC-046 q3 (UX/UI, 2026-12-07).
      return (
        <StateCard
          action={
            canEdit ? { label: "Adicionar setor", onPress: openAddList, primary: true } : undefined
          }
          description={`Adicione os setores usados nas propriedades do tipo ${typeLabel}.`}
          icon="sector"
          title="Nenhum setor no tipo"
        />
      );
    }

    return (
      <>
        {isConflict ? (
          <InlineAlert
            description={conflictDescription("os setores do tipo")}
            title={CONFLICT_TITLE}
            tone={ALERT_TONES.WARNING}
          />
        ) : null}
        {changesNotice ? (
          <InlineNotice message={changesNotice} tone={NOTICE_TONES.SUCCESS} />
        ) : null}
        {saveError ? <InlineNotice message={saveError} tone={NOTICE_TONES.ERROR} /> : null}

        <LinkChecklist
          choices={choices}
          description={`Os setores marcados ficam disponíveis nas propriedades do tipo ${typeLabel}.`}
          disabled={!canEdit || isSaving}
          error={showEmptyError ? EMPTY_SELECTION_MESSAGE : null}
          footer={addSectorButton}
          onClear={canEdit ? clearSelection : undefined}
          onToggle={toggle}
          selectedIds={selectedIds}
          title="Setores do tipo"
        />
      </>
    );
  }

  // A barra fixa só aparece com a seleção na tela e a quem pode editar (FR-013).
  const showActionBar =
    canEdit &&
    isKnownType &&
    permissionsLoaded &&
    !permissionsFailed &&
    loadState === "ready" &&
    choices.length > 0;

  return (
    <View style={styles.screen}>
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

      {showActionBar ? (
        <SelectionActions
          changesCount={changesCount}
          fixed
          isConflict={isConflict}
          isSaving={isSaving}
          onCancel={requestLeave}
          onReload={reloadAfterConflict}
          onSave={handleSave}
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
  // 48 de altura, raio 12, contorno de 1,5 e texto Inter de 16 (VINC 03.2 e 04.2).
  addButton: {
    width: "100%",
    borderRadius: 12,
    borderWidth: 1.5,
    borderColor: colors.palette.primary[500],
  },
  addButtonText: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.brand.primary },
});
