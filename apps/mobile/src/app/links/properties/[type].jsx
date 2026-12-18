import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import ImpactRecords from "@/components/ui/ImpactRecords";
import ImpactSections from "@/components/ui/ImpactSections";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import PageHeading from "@/components/ui/PageHeading";
import StateCard from "@/components/ui/StateCard";
import { FloatingNotice } from "@/features/chat/components/ChatParts";
import { cancelledInvitationsNotice } from "@/features/impact/impact-messages";
import LinkChecklist from "@/features/links/components/LinkChecklist";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import SelectionActions from "@/features/links/components/SelectionActions";
import {
  forbiddenDialog,
  linkSaveUnavailableDialog,
  savedDialog,
  typeSectorsBlockedDialog,
  typeSectorsScopeDialog,
} from "@/features/links/link-dialogs";
import {
  CONFLICT_TITLE,
  buildChoices,
  conflictDescription,
  describeListChanges,
  getPropertyTypeLinkLabel,
  isSameSelection,
} from "@/features/links/link-messages";
import { listAllActiveSectors } from "@/features/links/link-loaders";
import useLeaveGuard from "@/features/links/use-leave-guard";
import {
  EMPTY_SELECTION_MESSAGE,
  typeSectorsErrorMessage,
} from "@/features/properties/property-type-sectors-model";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getPropertyTypeSectors,
  getPropertyTypeSectorsRemovalImpact,
  replacePropertyTypeSectors,
} from "@/services/sectors/sectors-service";
import { colors } from "@/theme";

const PROPERTY_TYPES = ["hotel", "headquarters"];

/**
 * Vínculos → Propriedades → setores do tipo (VINC 03.2 e estados, 09.1, 10.1,
 * 11.1, 12.1 e 14; seção 6.2 da Especificação de UX/UI — Vínculos; ADR-017).
 * Substitui a tela que ficava no detalhe da propriedade (TASK-ORG-012).
 *
 * Envia sempre a lista completa, depois do aviso de alcance e com o `ETag` da
 * leitura em `If-Match`. Com HTTP 412, nada foi salvo: a seleção fica na tela,
 * o aviso "Esta lista foi alterada" aparece, e "Salvar" vira "Recarregar".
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
  const canCreateSector = permissions.includes(PERMISSIONS.SECTORS_CREATE);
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
  const [checkingRemoval, setCheckingRemoval] = useState(false);
  const [floatingNotice, setFloatingNotice] = useState(null);
  const hasLoaded = useRef(false);

  const savedIds = saved.sectors.map((sector) => sector.id);
  const isDirty = canEdit && !isSameSelection(selectedIds, savedIds);

  const { requestLeave } = useLeaveGuard({
    isDirty,
    fallback: "/links/properties",
    setDialog,
  });

  useEffect(() => {
    if (!isKnownType || !permissionsLoaded || !canRead) return undefined;

    let isMounted = true;

    Promise.all([listAllActiveSectors(), getPropertyTypeSectors(type)])
      .then(([available, current]) => {
        if (!isMounted) return;
        setChoices(buildChoices({ available, current: current.sectors }));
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

  // Ao voltar do cadastro de setor ("+ Adicionar setor"), o setor novo passa a
  // ser oferecido, sem desfazer a seleção em andamento.
  useFocusEffect(
    useCallback(() => {
      if (!hasLoaded.current) return undefined;

      let isMounted = true;
      listAllActiveSectors()
        .then((available) => {
          if (isMounted) setChoices((current) => buildChoices({ available, current }));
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

  /** "Recarregar": a lista atual e o novo `ETag`; a pessoa refaz a seleção sobre ela. */
  async function reloadAfterConflict() {
    const before = saved.sectors;

    try {
      const latest = await getPropertyTypeSectors(type);
      setSaved({ sectors: latest.sectors, etag: latest.etag });
      setSelectedIds(latest.sectors.map((sector) => sector.id));
      setChoices((current) => buildChoices({ available: current, current: latest.sectors }));
      setIsConflict(false);
      setChangesNotice(describeListChanges(before, latest.sectors, "Setores"));
    } catch {
      setSaveError("Não foi possível recarregar a lista. Tente novamente em instantes.");
    }
  }

  async function applyToAll() {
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
      // VINC 10.07: com convites cancelados, o aviso flutuante traz a
      // quantidade; sem eles, o pop-up de sempre (VINC 09.1).
      const notice = cancelledInvitationsNotice(
        "Alterações salvas.",
        result.effects?.cancelledInvitationsCount,
      );

      if (notice) {
        setDialog(null);
        setFloatingNotice(notice);
      } else {
        setDialog(savedDialog());
      }
    } catch (error) {
      switch (error?.code) {
        // Entrou gente entre a consulta e a gravação: o bloqueio (VINC 10.03).
        case "SECTOR_HAS_LINKED_USERS":
          setDialog(typeSectorsBlockedDialog(error.details));
          return;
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
          if (error?.status === 503 || error?.code === "SERVICE_UNAVAILABLE") {
            // VINC 10.08: nada foi alterado e nenhum convite foi cancelado.
            setDialog(linkSaveUnavailableDialog(applyToAll));
          } else if (error?.code === "FORBIDDEN" && error?.details?.requiredPermission) {
            setDialog(forbiddenDialog("os setores do tipo"));
          } else {
            setSaveError(typeSectorsErrorMessage(error));
          }
      }
    } finally {
      setIsSaving(false);
    }
  }

  // Consulta prévia ao salvar (SPEC-010, D16): com setor saindo do tipo, o
  // bloqueio (VINC 10.03) ou o aviso de alcance com os convites a cancelar
  // (VINC 10.01 e 10.02); sem retirada, só o aviso de alcance. Falha da
  // consulta: VINC 10.08, e "Tentar novamente" a repete (DEC-083 q1).
  async function handleSave() {
    clearFeedback();

    if (selectedIds.length === 0) {
      // Seção 4.5 das Mensagens de Estrutura Organizacional: não é enviada.
      setShowEmptyError(true);
      return;
    }

    const removed = saved.sectors.filter((sector) => !selectedIds.includes(sector.id));

    if (removed.length === 0) {
      setDialog(typeSectorsScopeDialog(typeLabel, {}, applyToAll));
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
          ? typeSectorsBlockedDialog(impact.details)
          : typeSectorsScopeDialog(
              typeLabel,
              {
                removedSectorNames: removed.map((sector) => sector.name),
                pendingInvitationsCount: impact.details?.effects?.pendingInvitationsCount,
              },
              applyToAll,
            ),
      );
    } catch (error) {
      if (error?.code === "FORBIDDEN" && error?.details?.requiredPermission) {
        setDialog(forbiddenDialog("os setores do tipo"));
      } else if (error?.code === "SESSION_ENDED") {
        setDialog(null);
      } else {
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

  const addSectorButton = canCreateSector ? (
    <Button
      buttonStyle={BUTTON_STYLES.CLEAR}
      iconLeft="plus"
      iconSize={14}
      label="Adicionar setor"
      onPress={() => router.push("/sectors/new")}
      size={BUTTON_SIZES.SMALL}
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

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading entity="setores" />;

    if (choices.length === 0) {
      return (
        <StateCard
          action={
            canCreateSector
              ? { label: "Adicionar setor", onPress: () => router.push("/sectors/new"), primary: true }
              : undefined
          }
          description={`Cadastre um setor para vincular ao tipo ${typeLabel}.`}
          icon="sector"
          title="Nenhum setor disponível"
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
          headerRight={addSectorButton}
          onToggle={toggle}
          selectedIds={selectedIds}
          title="Setores do tipo"
        />

        {canEdit ? (
          <SelectionActions
            isConflict={isConflict}
            isSaving={isSaving}
            onCancel={requestLeave}
            onReload={reloadAfterConflict}
            onSave={handleSave}
            saveDisabled={!isDirty}
          />
        ) : null}
      </>
    );
  }

  // `sections` e `records` são o conteúdo dos VINC 10.01 a 10.03; o resto vai para o `AppModal`.
  const { sections, records, ...dialogProps } = dialog ?? {};
  const hideFloatingNotice = useCallback(() => setFloatingNotice(null), []);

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

      <AppModal
        {...dialogProps}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      >
        {sections ? <ImpactSections sections={sections} /> : null}
        {records ? <ImpactRecords records={records} /> : null}
      </AppModal>
      <LoadingOverlay accessibilityLabel="Verificando a retirada" visible={checkingRemoval} />
      <FloatingNotice message={floatingNotice} onHide={hideFloatingNotice} />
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
});
