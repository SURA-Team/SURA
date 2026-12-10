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
  HANDOFF_KINDS,
  startItemHandoff,
  takeItemHandoff,
} from "@/features/links/item-handoff";
import {
  collaboratorsFilterOf,
  describeBlockedJobTitles,
} from "@/features/links/link-blocked-removal";
import {
  blockedRemovalWithCollaboratorsDialog,
  forbiddenDialog,
  savedDialog,
} from "@/features/links/link-dialogs";
import {
  CONFLICT_TITLE,
  buildChoices,
  conflictDescription,
  countSelectionChanges,
  describeListChanges,
  sectorJobTitlesErrorMessage,
} from "@/features/links/link-messages";
import useLeaveGuard from "@/features/links/use-leave-guard";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getSector,
  getSectorJobTitles,
  replaceSectorJobTitles,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants } from "@/theme";

/**
 * Lista completa de cargos (VINC 16), que volta com os cargos escolhidos
 * marcados, sem gravar (DEC-045; D15). Os cargos que já estão na seleção
 * aparecem nela como "já vinculado".
 */
function openAddJobTitles(sectorId, context) {
  startItemHandoff(HANDOFF_KINDS.JOB_TITLES_TO_ADD, context);
  router.push({ pathname: "/links/sectors/add-job-titles", params: { sectorId } });
}

/**
 * Vínculos → Setores → cargos do setor (VINC 04.2 e estados, 09.2, 10.2, 11.2
 * e 12.2; seção 6.3 da Especificação de UX/UI — Vínculos; FEAT-ORG-004).
 *
 * Mostra só os cargos do setor e os acrescentados pela lista completa, que o
 * "+ Adicionar cargo" abre (DEC-045; D14 e D15 da pesquisa da SPEC-008).
 *
 * Envia a lista completa, que pode ser vazia, com o `ETag` da leitura em
 * `If-Match`. A barra fixa mostra "Salvar alterações (N)" (SPEC-008). Com
 * HTTP 412, nada foi salvo: a seleção fica na tela, o aviso "Esta lista foi
 * alterada" aparece, e o salvar vira "Recarregar e revisar".
 */
export default function LinkSectorJobTitlesScreen() {
  const params = useLocalSearchParams();
  const id = Array.isArray(params.id) ? params.id[0] : params.id;
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
    serviceContext,
  } = useLinkPermissionsState();
  const { roles } = serviceContext;
  const canRead = permissions.includes(PERMISSIONS.SECTORS_READ);
  const canEdit = permissions.includes(PERMISSIONS.SECTOR_JOB_TITLES_UPDATE);
  // PENDENTE na especificação (seção 4): a Matriz não diz se quem edita os
  // cargos do setor também lê o catálogo. Sem `structures.jobTitles.read`, a
  // lista completa não abre, e a seleção fica só com os cargos já vinculados.
  const canAdd = canEdit && permissions.includes(PERMISSIONS.JOB_TITLES_READ);

  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [sectorName, setSectorName] = useState("");
  const [choices, setChoices] = useState([]);
  const [saved, setSaved] = useState({ jobTitles: [], etag: null });
  const [selectedIds, setSelectedIds] = useState([]);
  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [isConflict, setIsConflict] = useState(false);
  const [changesNotice, setChangesNotice] = useState(null);
  const [dialog, setDialog] = useState(null);
  const hasLoaded = useRef(false);

  const savedIds = saved.jobTitles.map((jobTitle) => jobTitle.id);
  const changesCount = countSelectionChanges(savedIds, selectedIds);
  const isDirty = canEdit && changesCount > 0;

  const { requestLeave } = useLeaveGuard({ isDirty, fallback: "/links/sectors", setDialog });

  useEffect(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;

    Promise.all([getSector(id), getSectorJobTitles(id)])
      .then(([{ sector }, current]) => {
        if (!isMounted) return;
        setSectorName(sector.name);
        setChoices(buildChoices({ current: current.jobTitles }));
        setSaved({ jobTitles: current.jobTitles, etag: current.etag });
        setSelectedIds(current.jobTitles.map((jobTitle) => jobTitle.id));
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
  }, [canRead, id, permissionsLoaded, reloadKey]);

  // Ao voltar da lista completa ("Adicionar N cargos"), os cargos escolhidos
  // entram na lista marcados, sem desfazer a seleção em andamento nem gravar
  // nada (FR-018 da SPEC-008; DEC-045).
  useFocusEffect(
    useCallback(() => {
      if (!hasLoaded.current) return;

      const picked = takeItemHandoff(HANDOFF_KINDS.JOB_TITLES_TO_ADD);
      if (!picked?.length) return;

      setChoices((current) => buildChoices({ available: picked, current }));
      setSelectedIds((current) => [
        ...current,
        ...picked.map((jobTitle) => jobTitle.id).filter((item) => !current.includes(item)),
      ]);
    }, []),
  );

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  function toggle(jobTitleId) {
    setSaveError(null);
    setChangesNotice(null);
    setSelectedIds((current) =>
      current.includes(jobTitleId)
        ? current.filter((item) => item !== jobTitleId)
        : [...current, jobTitleId],
    );
  }

  /**
   * "Recarregar e revisar": a lista atual e o novo `ETag`; a pessoa refaz a
   * seleção sobre ela. Os cargos acrescentados e não gravados saem (D14).
   */
  async function reloadAfterConflict() {
    const before = saved.jobTitles;

    try {
      const latest = await getSectorJobTitles(id);
      setSaved({ jobTitles: latest.jobTitles, etag: latest.etag });
      setSelectedIds(latest.jobTitles.map((jobTitle) => jobTitle.id));
      setChoices(buildChoices({ current: latest.jobTitles }));
      setIsConflict(false);
      setChangesNotice(describeListChanges(before, latest.jobTitles, "Cargos"));
    } catch {
      setSaveError("Não foi possível recarregar a lista. Tente novamente em instantes.");
    }
  }

  async function handleSave() {
    setIsSaving(true);
    setSaveError(null);
    setChangesNotice(null);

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
      setDialog(savedDialog());
    } catch (error) {
      switch (error?.code) {
        case "JOB_TITLE_HAS_LINKED_USERS": {
          const filter = collaboratorsFilterOf(error.details);
          setDialog(
            blockedRemovalWithCollaboratorsDialog({
              ...describeBlockedJobTitles(error.details),
              onShowCollaborators: filter
                ? () => router.push({ pathname: "/users", params: filter })
                : undefined,
            }),
          );
          return;
        }
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED":
          setIsConflict(true);
          return;
        case "FORBIDDEN":
          setDialog(forbiddenDialog("os cargos do setor"));
          return;
        case "SESSION_ENDED":
          return;
        default:
          // Nada foi alterado; a seleção continua na tela (seção 5.2).
          setSaveError(sectorJobTitlesErrorMessage(error));
      }
    } finally {
      setIsSaving(false);
    }
  }

  const openAddList = () =>
    openAddJobTitles(id, { lockedIds: choices.map((jobTitle) => jobTitle.id), name: sectorName });

  // VINC 04.2: botão de contorno no fim da lista do bloco (D5), que abre a
  // lista completa (DEC-045).
  const addJobTitleButton = canAdd ? (
    <Button
      buttonStyle={BUTTON_STYLES.OUTLINE}
      iconLeft="plus"
      iconSize={14}
      label="Adicionar cargo"
      onPress={openAddList}
      size={BUTTON_SIZES.LARGE}
      style={styles.addButton}
      textStyle={styles.addButtonText}
    />
  ) : null;

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError
          entity="os cargos do setor"
          onRetry={permissionsFailed ? reloadPermissions : retryLoad}
        />
      );
    }

    if ((permissionsLoaded && !canRead) || loadState === "forbidden") {
      return <LinkNoAccess access="a visualização de setores" />;
    }

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar", onPress: requestLeave }}
          description="Este setor não existe mais. Volte à lista e tente de novo."
          icon="sector"
          title="Setor não encontrado"
        />
      );
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading count={5} entity="cargos" />;

    if (choices.length === 0) {
      // Seleção vazia: texto da DEC-046 q3 (UX/UI, 2026-12-07).
      return (
        <StateCard
          action={canAdd ? { label: "Adicionar cargo", onPress: openAddList, primary: true } : undefined}
          description="Adicione os cargos que existem neste setor."
          icon="sector"
          title="Nenhum cargo no setor"
        />
      );
    }

    return (
      <>
        {isConflict ? (
          <InlineAlert
            description={conflictDescription("os cargos do setor")}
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
          description="Os cargos marcados ficam disponíveis para as pessoas deste setor."
          disabled={!canEdit || isSaving}
          footer={addJobTitleButton}
          onToggle={toggle}
          selectedIds={selectedIds}
          title="Cargos do setor"
        />
      </>
    );
  }

  // A barra fixa só aparece com a seleção na tela e a quem pode editar (FR-013).
  const showActionBar =
    canEdit && permissionsLoaded && !permissionsFailed && loadState === "ready" && choices.length > 0;

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar"
          onBack={requestLeave}
          subtitle="Marque os cargos que existem neste setor."
          title={sectorName ? `Cargos — ${sectorName}` : "Cargos do setor"}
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
