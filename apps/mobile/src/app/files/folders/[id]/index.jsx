import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Breadcrumb from "@/components/ui/Breadcrumb";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import FileCard, { FileCardDivider } from "@/features/files/components/FileCard";
import EmergencyContentList from "@/features/files/components/EmergencyContentList";
import FolderActionsSheet from "@/features/files/components/FolderActionsSheet";
import FolderFormModal, { FOLDER_FORM_MODES } from "@/features/files/components/FolderFormModal";
import FolderSection from "@/features/files/components/FolderSection";
import FolderToast, { TOAST_ABOVE_ACTION_BAR } from "@/features/files/components/FolderToast";
import {
  FOLDER_LOAD_STATES,
  capitalize,
  describeAccessSummary,
  describeDeleteRefusal,
  describeEmergencyRemaining,
  describeParent,
  describeOwnerLong,
  folderErrorState,
} from "@/features/files/folder-model";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import useFolderList from "@/features/files/useFolderList";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { searchFiles } from "@/services/files/files-service";
import {
  createFolder,
  deleteFolder,
  getFolder,
  getFolderAccess,
  renameFolder,
} from "@/services/files/folders-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { isAdmin } from "@/services/permissions/roles";
import { colors, fontVariants, shadows } from "@/theme";

const FILES_PAGE_SIZE = 20;

/**
 * Conteúdo da pasta (SPEC-002, US1, US5 e US6; frames ARQ 02.02 a 02.07, 02.09 a
 * 02.16, 02.35, 02.40 e 02.41): subpastas, arquivos, busca e as ações da pasta.
 *
 * O acesso é do servidor (ADR-054): a tela só escolhe o estado pela resposta. A
 * negação ao `admin` oferece o acesso de emergência (ARQ 02.35).
 */
export default function FolderScreen() {
  const params = useLocalSearchParams();
  const folderId = String(params.id ?? "");
  const context = useFileServiceContext();
  const { permissions } = usePermissionsState();
  // `files.files.create` organiza pastas e envia (FR-003); sem ela, as ações levam
  // ao aviso do ARQ 02.15. O servidor continua decidindo.
  const canOrganize = permissions.includes(PERMISSIONS.FILES_CREATE);
  const adminUser = isAdmin(context.roles);

  const [folder, setFolder] = useState(null);
  const [loadState, setLoadState] = useState(FOLDER_LOAD_STATES.LOADING);
  const [path, setPath] = useState([]);
  const [grants, setGrants] = useState(null);
  const [emergencyEnded, setEmergencyEnded] = useState(false);
  const [, setClock] = useState(0);

  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const folderList = useFolderList({ parentId: folderId, search: debouncedSearch, context });
  const reloadFolders = folderList.reload;
  const [files, setFiles] = useState({ items: [], total: 0, pages: 0, totalPages: 0, state: "loading" });
  const filesRequestRef = useRef(0);

  const [sheetVisible, setSheetVisible] = useState(false);
  const [form, setForm] = useState(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [refusal, setRefusal] = useState(null);
  const [noPermission, setNoPermission] = useState(false);
  const [failure, setFailure] = useState(null);
  const [toast, setToast] = useState(null);

  const displayName = folder?.name ?? (params.name ? String(params.name) : "Pasta");

  const loadFolder = useCallback(() => {
    let isCurrent = true;
    setLoadState(FOLDER_LOAD_STATES.LOADING);
    getFolder(folderId, context)
      .then(async (loaded) => {
        if (!isCurrent) return;
        setFolder(loaded);
        setEmergencyEnded(false);
        setLoadState(FOLDER_LOAD_STATES.READY);
        // Caminho até a raiz; a subpasta compartilhada sem a pasta-mãe não o mostra
        // (`DEC-081` q1). Uma falha no caminho só encurta a trilha.
        const ancestors = [];
        let parentId = loaded.sharedWithoutParent ? null : loaded.parentId;
        while (parentId) {
          try {
            const parent = await getFolder(parentId, context);
            ancestors.unshift(parent);
            parentId = parent.sharedWithoutParent ? null : parent.parentId;
          } catch {
            break;
          }
        }
        if (isCurrent) setPath(ancestors);
        getFolderAccess(folderId, context)
          .then((access) => isCurrent && setGrants(access.grants))
          .catch(() => isCurrent && setGrants(null));
      })
      .catch((error) => {
        if (!isCurrent) return;
        const { state } = folderErrorState(error);
        setLoadState(state);
      });
    return () => {
      isCurrent = false;
    };
  }, [context, folderId]);

  const loadFiles = useCallback(
    (page = 1) => {
      const requestId = page === 1 ? ++filesRequestRef.current : filesRequestRef.current;
      if (page === 1) setFiles((current) => ({ ...current, state: "loading" }));
      searchFiles(
        { folderId, search: debouncedSearch, page, pageSize: FILES_PAGE_SIZE, sortBy: "uploadedAt", sortOrder: "desc" },
        context,
      )
        .then((response) => {
          if (requestId !== filesRequestRef.current) return;
          setFiles((current) => ({
            items: page === 1 ? response.items : [...current.items, ...response.items],
            total: response.pagination.totalItems,
            pages: page,
            totalPages: response.pagination.totalPages,
            state: "ready",
          }));
        })
        .catch(() => {
          if (requestId === filesRequestRef.current) {
            setFiles((current) => ({ ...current, state: page === 1 ? "error" : current.state }));
          }
        });
    },
    [context, debouncedSearch, folderId],
  );

  useFocusEffect(
    useCallback(() => {
      const cancel = loadFolder();
      reloadFolders();
      loadFiles(1);
      return cancel;
    }, [loadFiles, loadFolder, reloadFolders]),
  );

  // O acesso de emergência termina sozinho (FR-015, ARQ 02.41): a tela confere a
  // cada minuto e troca de estado no fim do prazo.
  const emergency = folder?.viewerAccess?.emergencyAccess;
  useEffect(() => {
    if (!emergency) return undefined;
    const timer = setInterval(() => {
      if (!describeEmergencyRemaining(emergency.expiresAt)) setEmergencyEnded(true);
      setClock((tick) => tick + 1);
    }, 30000);
    return () => clearInterval(timer);
  }, [emergency]);

  // Volta da tela de acesso com o aviso "Acesso de … salvo." (ARQ 02.26).
  // O aviso entra no estado durante a renderização, uma vez por chegada, e o
  // parâmetro sai da rota depois.
  const notice = params.notice ? String(params.notice) : null;
  const [shownNotice, setShownNotice] = useState(null);
  if (notice !== shownNotice) {
    setShownNotice(notice);
    if (notice === "accessSaved") {
      setToast({ message: `Acesso de ${params.name ? String(params.name) : "pasta"} salvo.` });
    }
  }
  useEffect(() => {
    if (notice) router.setParams({ notice: undefined });
  }, [notice]);

  const goToFiles = useCallback(() => router.replace("/files"), []);
  const goBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else goToFiles();
    return true;
  }, [goToFiles]);
  useHardwareBack(goBack);

  function openFolder(target) {
    router.push({ pathname: "/files/folders/[id]", params: { id: target.id, name: target.name } });
  }

  function openUpload() {
    router.push({ pathname: "/files/upload", params: { folderId, folderName: displayName } });
  }

  function openFile(file) {
    router.push({ pathname: "/files/[id]", params: { id: file.id, folderName: displayName } });
  }

  function openEmergency() {
    router.push({ pathname: "/files/folders/[id]/emergency", params: { id: folderId, name: displayName } });
  }

  function describeOwnerAccess() {
    if (!grants) return null;
    // ARQ 02.03: a pasta vazia só diz que tem acesso próprio, sem os nomes.
    if (isEmptyFolder && grants.some((grant) => !grant.expired)) return "com acesso próprio";
    return `acesso: ${describeAccessSummary(grants)}`;
  }

  function requireOrganize(next) {
    setSheetVisible(false);
    if (canOrganize) next();
    else setNoPermission(true);
  }

  async function handleCreate(name) {
    const created = await createFolder({ name, parentId: folderId }, context);
    reloadFolders();
    setToast({ message: `Pasta "${created.name}" criada em ${displayName}.`, folder: created });
  }

  async function handleRename(name) {
    const renamed = await renameFolder(folderId, { name }, context);
    setFolder(renamed);
  }

  async function handleDelete() {
    try {
      await deleteFolder(folderId, context);
      setConfirmDelete(false);
      goBack();
    } catch (error) {
      setConfirmDelete(false);
      if (error?.code === "FOLDER_NOT_EMPTY") setRefusal(error.details ?? {});
      else if (error?.code === "FORBIDDEN") setNoPermission(true);
      else setFailure(error);
    }
  }

  const isEmptyFolder =
    !debouncedSearch &&
    folderList.state === "ready" &&
    files.state === "ready" &&
    folderList.folders.length === 0 &&
    files.total === 0;
  const isWithoutResults =
    Boolean(debouncedSearch) &&
    folderList.state === "ready" &&
    files.state === "ready" &&
    folderList.folders.length === 0 &&
    files.total === 0;
  const parentName = describeParent(path);
  const ownerLine = folder
    ? [
        capitalize(describeOwnerLong(folder.ownerUnit)),
        isEmptyFolder ? "pasta vazia" : null,
        describeOwnerAccess(),
      ]
        .filter(Boolean)
        .join(" · ")
    : "";
  const remaining = emergency ? describeEmergencyRemaining(emergency.expiresAt) : null;
  const showsContent = loadState === FOLDER_LOAD_STATES.READY && !emergencyEnded;
  // ARQ 02.40: no acesso de emergência, a tela mostra só o aviso e o conteúdo, sem ações da
  // pasta. A busca sem resultado também não tem a barra (ARQ 02.05).
  const inEmergency = Boolean(remaining);
  const showsActionBar =
    showsContent &&
    !inEmergency &&
    !isEmptyFolder &&
    !isWithoutResults &&
    (canOrganize || folderList.canCreateFolder);

  function renderBlocked() {
    if (loadState === FOLDER_LOAD_STATES.LOADING) {
      return <SkeletonList label="Carregando a pasta…" />;
    }
    if (emergencyEnded) {
      return (
        <StateCard
          action={{ label: "Abrir novo acesso", onPress: openEmergency, primary: true }}
          description="Ele durou 1 hora e não pode ser estendido. Para continuar, abra outro com um novo motivo."
          icon="clock"
          secondaryAction={{ label: "Voltar para Arquivos", onPress: goToFiles }}
          title="O acesso de emergência terminou"
          tone={STATE_CARD_TONES.NEUTRAL}
        />
      );
    }
    if (loadState === FOLDER_LOAD_STATES.DENIED && adminUser) {
      return (
        <StateCard
          action={{ label: "Abrir acesso de emergência", onPress: openEmergency, primary: true }}
          description="Para manutenção, abra um acesso de emergência. Ele vale 1 hora e os responsáveis da unidade são avisados."
          icon="lock"
          iconColor={colors.text.black}
          secondaryAction={{ label: "Voltar para Arquivos", onPress: goToFiles }}
          title="O administrador não acessa o conteúdo das pastas"
          tone={STATE_CARD_TONES.NEUTRAL}
          variant="frame"
        />
      );
    }
    if (loadState === FOLDER_LOAD_STATES.DENIED) {
      return (
        <StateCard
          action={{ label: "Voltar para Arquivos", onPress: goToFiles }}
          description="Quem libera o acesso são os responsáveis pela pasta. Se precisar ver estes arquivos, fale com eles."
          icon="lock"
          title="Você não tem acesso a esta pasta"
          tone={STATE_CARD_TONES.NEUTRAL}
        />
      );
    }
    if (loadState === FOLDER_LOAD_STATES.NOT_FOUND) {
      return (
        <StateCard
          action={{ label: "Voltar para Arquivos", onPress: goToFiles }}
          description="Ela pode ter sido excluída."
          icon="archive"
          title="Pasta não encontrada"
          tone={STATE_CARD_TONES.NEUTRAL}
        />
      );
    }
    return (
      <StateCard
        action={{ label: "Tentar novamente", onPress: loadFolder }}
        description="Confira sua internet e tente novamente. Seus arquivos continuam salvos."
        icon="alert-triangle"
        title="Não foi possível abrir a pasta"
        tone={STATE_CARD_TONES.WARNING}
      />
    );
  }

  function renderContent() {
    if (folderList.state === "loading" || files.state === "loading") {
      return <SkeletonList label="Carregando o conteúdo…" />;
    }
    if (isEmptyFolder) {
      return (
        <StateCard
          action={canOrganize ? { label: "Enviar arquivo", onPress: openUpload, primary: true } : undefined}
          description={canOrganize ? "Envie um arquivo ou crie uma subpasta." : undefined}
          icon="archive"
          secondaryAction={
            folderList.canCreateFolder
              ? { label: "Nova pasta", onPress: () => setForm(FOLDER_FORM_MODES.CREATE) }
              : undefined
          }
          title="Esta pasta está vazia"
          tone={STATE_CARD_TONES.NEUTRAL}
          variant="frame"
        />
      );
    }
    if (isWithoutResults) {
      return (
        <StateCard
          action={{ label: "Limpar busca", onPress: () => setSearch("") }}
          description={`Não encontramos pastas ou arquivos com "${debouncedSearch}". Confira o que digitou ou limpe a busca.`}
          icon="search"
          title={`Nada encontrado em ${displayName}`}
          tone={STATE_CARD_TONES.NEUTRAL}
        />
      );
    }
    const moreFiles =
      files.pages < files.totalPages ? (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label="Mostrar mais arquivos"
          onPress={() => loadFiles(files.pages + 1)}
          size={BUTTON_SIZES.LARGE}
        />
      ) : null;
    // ARQ 02.40: as subpastas e os arquivos num cartão só. Com falha numa das duas
    // listas, valem as seções abaixo, que mostram o erro de cada uma.
    if (inEmergency && folderList.state === "ready" && files.state === "ready") {
      return (
        <View style={styles.section}>
          <EmergencyContentList
            files={files.items}
            folders={folderList.folders}
            onOpenFile={openFile}
            onOpenFolder={openFolder}
          />
          {folderList.hasMore ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Mostrar mais pastas"
              loading={folderList.loadingMore}
              onPress={folderList.loadMore}
              size={BUTTON_SIZES.LARGE}
            />
          ) : null}
          {moreFiles}
        </View>
      );
    }
    return (
      <>
        <FolderSection
          folders={folderList.folders}
          hasMore={folderList.hasMore}
          loadingMore={folderList.loadingMore}
          onLoadMore={folderList.loadMore}
          onOpen={openFolder}
          onRetry={reloadFolders}
          showOwner={false}
          state={folderList.state}
          totalItems={folderList.totalItems}
        />
        {files.state === "error" ? (
          <StateCard
            action={{ label: "Tentar novamente", onPress: () => loadFiles(1) }}
            description="Confira sua internet e tente novamente."
            icon="alert-circle"
            title="Não foi possível carregar os arquivos"
            tone={STATE_CARD_TONES.WARNING}
          />
        ) : files.total > 0 ? (
          <View style={styles.section}>
            <Text accessibilityRole="header" style={styles.sectionTitle}>{`Arquivos · ${files.total}`}</Text>
            <View style={styles.fileList}>
              {files.items.map((file, index) => (
                <Fragment key={file.id}>
                  {index > 0 ? <FileCardDivider /> : null}
                  <FileCard file={file} onPress={() => openFile(file)} />
                </Fragment>
              ))}
            </View>
            {moreFiles}
          </View>
        ) : null}
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        <BackButton onPress={goBack} style={styles.back} variant="frame" />
        <Breadcrumb
          items={[
            { key: "root", label: "Arquivos", onPress: goToFiles },
            ...path.map((ancestor) => ({
              key: ancestor.id,
              label: ancestor.name,
              onPress: () => openFolder(ancestor),
            })),
            { key: folderId, label: displayName },
          ]}
        />
        <View style={styles.titleRow}>
          <Text accessibilityRole="header" numberOfLines={2} style={styles.title}>
            {displayName}
          </Text>
          {showsContent && !inEmergency ? (
            <Pressable
              accessibilityLabel="Ações da pasta"
              accessibilityRole="button"
              hitSlop={6}
              onPress={() => setSheetVisible(true)}
              style={({ pressed }) => [styles.menuButton, pressed && styles.pressed]}
            >
              <Icon color={colors.palette.grey[900]} name="dots-vertical" size={20} />
            </Pressable>
          ) : null}
        </View>

        {showsContent ? (
          <>
            {ownerLine && !inEmergency ? (
              <View style={styles.ownerRow}>
                <Icon color={colors.brand.primary} name="users" size={16} />
                <Text style={styles.ownerText}>{ownerLine}</Text>
              </View>
            ) : null}
            {remaining ? (
              <View accessibilityRole="alert" style={styles.emergencyBanner}>
                <Icon color={colors.wireframe.warningNoticeText} name="clock" size={20} />
                <View style={styles.emergencyTexts}>
                  <Text style={styles.emergencyTitle}>Acesso de emergência aberto</Text>
                  <Text style={styles.emergencyText}>{`${remaining}. Cada arquivo aberto fica registrado.`}</Text>
                </View>
              </View>
            ) : null}
            {isEmptyFolder || inEmergency ? null : (
              // ARQ 02.03 e 02.40: a pasta vazia e o acesso de emergência não mostram a busca.
              <SearchField
                accessibilityLabel={`Buscar em ${displayName}`}
                appearance={SEARCH_FIELD_APPEARANCES.FRAME}
                onChangeText={setSearch}
                onClear={() => setSearch("")}
                placeholder={`Buscar em ${displayName}`}
                value={search}
              />
            )}
            {renderContent()}
          </>
        ) : (
          renderBlocked()
        )}
      </KeyboardAwareScrollView>

      {showsActionBar ? (
        <View style={styles.actionBar}>
          {folderList.canCreateFolder ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Nova pasta"
              onPress={() => setForm(FOLDER_FORM_MODES.CREATE)}
              size={BUTTON_SIZES.LARGE}
              shrinkLabel
              style={styles.newFolderButton}
            />
          ) : null}
          {canOrganize ? (
            <Button
              label="Enviar arquivo"
              onPress={openUpload}
              size={BUTTON_SIZES.LARGE}
              shrinkLabel
              style={styles.uploadButton}
            />
          ) : null}
        </View>
      ) : null}

      <FolderToast
        actionLabel={toast?.folder ? "Abrir" : undefined}
        bottomOffset={showsActionBar ? TOAST_ABOVE_ACTION_BAR : undefined}
        message={toast?.message}
        onAction={() => {
          if (toast?.folder) openFolder(toast.folder);
          setToast(null);
        }}
        onHide={() => setToast(null)}
      />

      <FolderActionsSheet
        actions={[
          {
            key: "rename",
            label: "Renomear pasta",
            icon: "pencil",
            onPress: () => requireOrganize(() => setForm(FOLDER_FORM_MODES.RENAME)),
          },
          {
            key: "access",
            label: "Quem pode acessar",
            description: grants ? describeAccessSummary(grants, { withExceptions: true }) : undefined,
            icon: "users",
            onPress: () => {
              setSheetVisible(false);
              router.push({ pathname: "/files/folders/[id]/access", params: { id: folderId, name: displayName } });
            },
          },
          {
            key: "delete",
            label: "Excluir pasta",
            description: "Só pastas vazias podem ser excluídas",
            icon: "trash",
            danger: true,
            onPress: () => requireOrganize(() => setConfirmDelete(true)),
          },
        ]}
        onClose={() => setSheetVisible(false)}
        subtitle={folder ? `Pasta · ${describeOwnerLong(folder.ownerUnit)}` : undefined}
        title={displayName}
        visible={sheetVisible}
      />

      <FolderFormModal
        initialName={form === FOLDER_FORM_MODES.RENAME ? folder?.name : ""}
        mode={form}
        onClose={() => setForm(null)}
        onFailure={setFailure}
        onSubmit={form === FOLDER_FORM_MODES.RENAME ? handleRename : handleCreate}
        ownerUnit={folder?.ownerUnit}
        path={form === FOLDER_FORM_MODES.RENAME ? path : [...path, { name: displayName }]}
        visible={Boolean(form)}
      />

      <AppModal
        description={`${isEmptyFolder ? "A pasta está vazia. " : ""}Ela sai de ${parentName} e a exclusão fica registrada.`}
        iconBackground={colors.wireframe.dangerNoticeSurface}
        iconColor={colors.wireframe.dangerNoticeText}
        iconName="trash"
        iconSize={32}
        onRequestClose={() => setConfirmDelete(false)}
        primaryAction={{
          label: "Sim, excluir pasta",
          loadingLabel: "Excluindo…",
          buttonStyle: BUTTON_STYLES.DANGER,
          closeOnPress: false,
          onPress: handleDelete,
        }}
        secondaryAction={{ label: "Manter pasta", onPress: () => setConfirmDelete(false) }}
        title={`Excluir a pasta ${displayName}?`}
        variant="frame"
        visible={confirmDelete}
      />

      <AppModal
        description={describeDeleteRefusal(refusal ?? {})}
        iconBackground={colors.wireframe.stateWarningSurface}
        iconColor={colors.wireframe.stateWarningIcon}
        iconName="alert-triangle"
        iconSize={32}
        onRequestClose={() => setRefusal(null)}
        primaryAction={{ label: "Ver conteúdo da pasta", onPress: () => setRefusal(null) }}
        secondaryAction={{ label: "Entendi", onPress: () => setRefusal(null) }}
        title={`${displayName} ainda tem conteúdo`}
        variant="frame"
        visible={Boolean(refusal)}
      />

      <AppModal
        description="Você pode ver esta pasta, mas não pode criar, renomear ou excluir pastas."
        iconName="lock"
        iconSize={28}
        onRequestClose={() => setNoPermission(false)}
        primaryAction={{ label: "Entendi", onPress: () => setNoPermission(false) }}
        title="Sem permissão para organizar"
        variant="frame"
        visible={noPermission}
      />

      <AppModal
        description={
          failure?.code === "FOLDER_ACCESS_DENIED"
            ? "Você não tem acesso a esta pasta."
            : "Confira sua internet e tente novamente."
        }
        iconName="alert-triangle"
        iconSize={28}
        onRequestClose={() => setFailure(null)}
        primaryAction={{ label: "Entendi", onPress: () => setFailure(null) }}
        title="Não foi possível concluir"
        variant="frame"
        visible={Boolean(failure)}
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
    paddingTop: 11,
    gap: 16,
  },
  // "Voltar" do ARQ 02.02: linha de 44, com 13 acima e 8 abaixo do texto.
  back: { minHeight: 44, paddingTop: 13, paddingBottom: 8, gap: 6 },
  titleRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  title: {
    ...fontVariants.inter.bold,
    flex: 1,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
  },
  menuButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  pressed: { opacity: 0.7 },
  ownerRow: { flexDirection: "row", alignItems: "center", gap: 6 },
  ownerText: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  emergencyBanner: {
    flexDirection: "row",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.wireframe.warningNoticeSurface,
  },
  emergencyTexts: { flex: 1, gap: 4 },
  emergencyTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.wireframe.warningNoticeText,
  },
  emergencyText: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.wireframe.warningNoticeText,
  },
  // Linhas num cartão só, com divisores, como no início (ARQ 01.32).
  fileList: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  section: { gap: 16 },
  sectionTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  actionBar: {
    flexDirection: "row",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    ...shadows.actionBar,
  },
  // Com o recuo de 8, dá as larguras do ARQ 02.02 (143 e 203), e o texto cabe em
  // telas estreitas.
  newFolderButton: { flex: 2, paddingHorizontal: 8 },
  uploadButton: { flex: 3, paddingHorizontal: 8 },
});
