import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import StateCard from "@/components/ui/StateCard";
import LinkChecklist from "@/features/links/components/LinkChecklist";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import SelectionActions from "@/features/links/components/SelectionActions";
import { blockedRemovalDialog, forbiddenDialog, savedDialog } from "@/features/links/link-dialogs";
import { listAllActiveJobTitles } from "@/features/links/link-loaders";
import {
  CONFLICT_TITLE,
  buildChoices,
  conflictDescription,
  describeBlockedJobTitles,
  describeListChanges,
  isSameSelection,
  sectorJobTitlesErrorMessage,
} from "@/features/links/link-messages";
import useLeaveGuard from "@/features/links/use-leave-guard";
import useAuth from "@/hooks/useAuth";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getSector,
  getSectorJobTitles,
  replaceSectorJobTitles,
} from "@/services/sectors/sectors-service";
import { colors } from "@/theme";

/**
 * Cargos oferecidos: os ativos do catálogo. PENDENTE na especificação (seção 4):
 * a Matriz não diz se quem edita os cargos do setor também lê o catálogo. Sem
 * `structures.jobTitles.read`, a tela oferece só os cargos já vinculados.
 */
function loadAvailableJobTitles(permissions, context) {
  if (!permissions.includes(PERMISSIONS.JOB_TITLES_READ)) return Promise.resolve([]);

  return listAllActiveJobTitles(context);
}

/**
 * Vínculos → Setores → cargos do setor (VINC 04.2 e estados, 09.2, 10.2, 11.2,
 * 12.2 e 16; seção 6.3 da Especificação de UX/UI — Vínculos; FEAT-ORG-004).
 *
 * Envia a lista completa, que pode ser vazia, com o `ETag` da leitura em
 * `If-Match`. Com HTTP 412, nada foi salvo: a seleção fica na tela, o aviso
 * "Esta lista foi alterada" aparece, e "Salvar" vira "Recarregar".
 */
export default function LinkSectorJobTitlesScreen() {
  const params = useLocalSearchParams();
  const id = Array.isArray(params.id) ? params.id[0] : params.id;
  const insets = useSafeAreaInsets();
  const { user } = useAuth();
  const roles = user?.roles;
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useLinkPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.SECTORS_READ);
  const canEdit = permissions.includes(PERMISSIONS.SECTOR_JOB_TITLES_UPDATE);
  const canCreateJobTitle = permissions.includes(PERMISSIONS.JOB_TITLES_CREATE);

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
  const isDirty = canEdit && !isSameSelection(selectedIds, savedIds);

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
        setChoices(buildChoices({ available, current: current.jobTitles }));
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
  }, [canRead, id, permissions, permissionsLoaded, reloadKey, roles]);

  // Ao voltar do cadastro de cargo ("+ Adicionar cargo"), o cargo novo passa a
  // ser oferecido, sem desfazer a seleção em andamento.
  useFocusEffect(
    useCallback(() => {
      if (!hasLoaded.current) return undefined;

      let isMounted = true;
      loadAvailableJobTitles(permissions, { roles })
        .then((available) => {
          if (isMounted) setChoices((current) => buildChoices({ available, current }));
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

  function toggle(jobTitleId) {
    setSaveError(null);
    setChangesNotice(null);
    setSelectedIds((current) =>
      current.includes(jobTitleId)
        ? current.filter((item) => item !== jobTitleId)
        : [...current, jobTitleId],
    );
  }

  /** "Recarregar": a lista atual e o novo `ETag`; a pessoa refaz a seleção sobre ela. */
  async function reloadAfterConflict() {
    const before = saved.jobTitles;

    try {
      const latest = await getSectorJobTitles(id);
      setSaved({ jobTitles: latest.jobTitles, etag: latest.etag });
      setSelectedIds(latest.jobTitles.map((jobTitle) => jobTitle.id));
      setChoices((current) => buildChoices({ available: current, current: latest.jobTitles }));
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
        case "JOB_TITLE_HAS_LINKED_USERS":
          setDialog(blockedRemovalDialog(describeBlockedJobTitles(error.details)));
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
        default:
          // Nada foi alterado; a seleção continua na tela (seção 5.2).
          setSaveError(sectorJobTitlesErrorMessage(error));
      }
    } finally {
      setIsSaving(false);
    }
  }

  const addJobTitleButton = canCreateJobTitle ? (
    <Button
      buttonStyle={BUTTON_STYLES.CLEAR}
      iconLeft="plus"
      iconSize={14}
      label="Adicionar cargo"
      onPress={() => router.push("/job-titles/new")}
      size={BUTTON_SIZES.SMALL}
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

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading entity="cargos" />;

    if (choices.length === 0) {
      return (
        <StateCard
          action={
            canCreateJobTitle
              ? {
                  label: "Adicionar cargo",
                  onPress: () => router.push("/job-titles/new"),
                  primary: true,
                }
              : undefined
          }
          description="Cadastre um cargo para vincular a este setor."
          icon="sector"
          title="Nenhum cargo disponível"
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
          headerRight={addJobTitleButton}
          onToggle={toggle}
          selectedIds={selectedIds}
          title="Cargos do setor"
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

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 24 }]}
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
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
});
