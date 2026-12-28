import { router, useFocusEffect } from "expo-router";
import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FilterChips from "@/components/ui/FilterChips";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import SearchFilterBar, {
  SEARCH_FILTER_APPEARANCES,
  SEARCH_FILTER_VARIANTS,
} from "@/components/ui/SearchFilterBar";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import AppModal from "@/components/ui/AppModal";
import InlineAlert from "@/components/ui/InlineAlert";
import FileCard, { FileCardDivider } from "@/features/files/components/FileCard";
import FileFilterSheet from "@/features/files/components/FileFilterSheet";
import FolderFormModal, { FOLDER_FORM_MODES } from "@/features/files/components/FolderFormModal";
import FolderSection from "@/features/files/components/FolderSection";
import FolderToast, { TOAST_ABOVE_ACTION_BAR } from "@/features/files/components/FolderToast";
import { describeLocation } from "@/features/files/folder-model";
import useFolderList from "@/features/files/useFolderList";
import {
  DEFAULT_FILE_SORT,
  EMPTY_FILE_FILTERS,
  FILE_LIST_PAGE_SIZE,
  FILE_SORT_ORDERS,
  describeAppliedFilters,
  describeSort,
  findDateRangeErrors,
  formatLoadMoreLabel,
  formatLoadedSummary,
  formatSortFieldLabel,
  hasMoreFiles,
  isListNarrowed,
  mergeFilePages,
  removeAppliedFilter,
  toSearchParams,
  toggleSortField,
  toggleSortOrder,
} from "@/features/files/file-list-model";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import useFileUploaderOptions from "@/features/files/useFileUploaderOptions";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { searchFiles } from "@/services/files/files-service";
import { createFolder } from "@/services/files/folders-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Lista e busca de arquivos (FEAT-ARQ-007; TASK-ARQ-005 e TASK-ARQ-008; frames
 * ARQ 01 a 01.10 da REVIEW TELAS; linhas com "Enviado por", ARQ 01.32 da SPEC-001).
 *
 * Com a SPEC-002, o início mostra as pastas que a pessoa acessa e a lista
 * "Arquivos fora de pastas" (ARQ 02.01, FR-020): a busca de arquivos daqui pede
 * `withoutFolder`. Na visão da Diretoria, as pastas vêm agrupadas pela unidade dona
 * (ARQ 02.08). A subpasta compartilhada sem a pasta-mãe aparece junto das pastas
 * da raiz (ARQ 02.49).
 *
 * Estados (seção 4.3 da especificação de UX/UI de Arquivos): carregando,
 * preenchido, vazio, nenhum resultado, erro de carregamento e sem permissão.
 * Carga de 10 em 10 com "Mostrar mais", "Ordenar" e "Ver N arquivos" seguem a
 * seção 4.4.
 */
function isEmptySearch(value) {
  return value === "";
}

export default function FilesScreen() {
  const context = useFileServiceContext();
  const uploaderOptions = useFileUploaderOptions(context);
  // "Enviar arquivo" só aparece a quem tem `files.files.create`: sem ela, nenhuma
  // requisição de envio é feita (SPEC-020, FR-020). O servidor continua decidindo.
  const { permissions } = usePermissionsState();
  const canUpload = permissions.includes(PERMISSIONS.FILES_CREATE);
  // Só escolhe a apresentação (ARQ 02.08): o servidor é quem devolve todas as pastas.
  const isDirectorView = permissions.includes(PERMISSIONS.FILES_FOLDERS_READ_ALL);
  const [search, setSearch] = useState("");
  // A busca vazia vale na hora: "Limpar busca" recarrega a lista sem esperar o
  // intervalo e sem mostrar de novo o "Nenhum arquivo encontrado".
  const debouncedSearch = useDebouncedValue(search.trim(), undefined, {
    isImmediate: isEmptySearch,
  });
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_FILE_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_FILE_FILTERS);
  // Recusas das datas ao tocar em "Ver N arquivos" (data incompleta).
  const [submitErrors, setSubmitErrors] = useState({});
  // A ordem escolhida vale só enquanto o colaborador está na lista (seção 4.4).
  const [sort, setSort] = useState(DEFAULT_FILE_SORT);
  // Total que o painel vai mostrar, guardado com a consulta que o contou.
  const [preview, setPreview] = useState({ query: null, total: null });
  // Arquivos carregados até aqui e o total da consulta (ARQ 01).
  const [items, setItems] = useState([]);
  const [totalItems, setTotalItems] = useState(0);
  // Páginas carregadas e total de páginas da última resposta: decidem o
  // "Mostrar mais".
  const [pages, setPages] = useState({ loaded: 1, total: 1 });
  const [loadState, setLoadState] = useState("loading");
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState(false);
  // Cargas de "Mostrar mais" já feitas. Fica em ref para que recarregar ao
  // voltar à tela não dependa dela.
  const loadedPagesRef = useRef(1);
  const requestIdRef = useRef(0);
  // Busca, filtros e ordem da última carga: quando mudam, a lista volta para a
  // primeira página.
  const queryKeyRef = useRef(null);

  const queryFor = useCallback(
    (page, pageSize, filters) => ({
      page,
      pageSize,
      search: debouncedSearch,
      ...toSearchParams(filters).params,
      sortBy: sort.sortBy,
      sortOrder: sort.sortOrder,
      withoutFolder: true,
    }),
    [debouncedSearch, sort],
  );

  // Recarrega a cada foco: ao voltar do envio, a lista mostra o arquivo
  // liberado. As páginas já abertas por "Mostrar mais" são pedidas de novo,
  // para a lista não encolher. "Tentar novamente" chama o mesmo carregamento.
  const loadList = useCallback(() => {
    let isMounted = true;
    // Invalida qualquer carga em andamento, inclusive a de "Mostrar mais".
    const requestId = ++requestIdRef.current;
    const queryKey = JSON.stringify({ search: debouncedSearch, filters: appliedFilters, sort });
    if (queryKey !== queryKeyRef.current) {
      queryKeyRef.current = queryKey;
      loadedPagesRef.current = 1;
    }
    const pageNumbers = Array.from({ length: loadedPagesRef.current }, (_, index) => index + 1);
    setLoadState("loading");
    setLoadMoreFailed(false);
    setLoadingMore(false);

    Promise.all(
      pageNumbers.map((page) =>
        searchFiles(queryFor(page, FILE_LIST_PAGE_SIZE, appliedFilters), context),
      ),
    )
      .then((responses) => {
        if (!isMounted || requestId !== requestIdRef.current) return;

        setItems(responses.reduce((loaded, response) => mergeFilePages(loaded, response.items), []));
        const { pagination } = responses[responses.length - 1];
        setTotalItems(pagination.totalItems);
        setPages({ loaded: responses.length, total: pagination.totalPages });
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted || requestId !== requestIdRef.current) return;
        setLoadState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [appliedFilters, context, debouncedSearch, queryFor, sort]);

  const folderList = useFolderList({ search: debouncedSearch, context });
  const reloadFolders = folderList.reload;
  const [folderForm, setFolderForm] = useState(false);
  const [folderFailure, setFolderFailure] = useState(null);
  const [toast, setToast] = useState(null);

  useFocusEffect(
    useCallback(() => {
      reloadFolders();
      return loadList();
    }, [loadList, reloadFolders]),
  );

  function openFolder(folder) {
    router.push({ pathname: "/files/folders/[id]", params: { id: folder.id, name: folder.name } });
  }

  async function handleCreateFolder(name) {
    const folder = await createFolder({ name }, context);
    reloadFolders();
    setToast({
      message: `Pasta "${folder.name}" criada em ${describeLocation([])}.`,
      onAction: () => openFolder(folder),
    });
  }

  // Período inválido aparece enquanto as datas são escolhidas e bloqueia
  // "Ver N arquivos" (ARQ 01.9).
  const rangeErrors = findDateRangeErrors(draftFilters);
  const hasRangeError = Boolean(rangeErrors.uploadedFrom);
  const draftIsValid = !toSearchParams(draftFilters).errors;
  const previewQuery = draftIsValid
    ? JSON.stringify({ search: debouncedSearch, filters: draftFilters })
    : null;

  // Com o painel aberto, conta o que as escolhas dele vão mostrar, com a busca
  // digitada, antes de aplicar. Só o total interessa: pede um item. Com uma
  // data incompleta ou um período inválido, não consulta (o servidor recusaria).
  useEffect(() => {
    if (!filtersVisible || !previewQuery) return undefined;

    let isCurrent = true;
    const query = previewQuery;

    searchFiles(queryFor(1, 1, draftFilters), context)
      .then((response) => {
        if (isCurrent) setPreview({ query, total: response.pagination.totalItems });
      })
      .catch(() => {
        if (isCurrent) setPreview({ query, total: null });
      });

    return () => {
      isCurrent = false;
    };
  }, [context, draftFilters, filtersVisible, previewQuery, queryFor]);
  // Enquanto o rascunho é inválido, o botão mantém o último total contado,
  // como o "Ver 48 arquivos" bloqueado do ARQ 01.9.
  const previewTotal = !previewQuery
    ? preview.total
    : preview.query === previewQuery
      ? preview.total
      : null;

  // "Mostrar mais": pede a página seguinte e a junta às já carregadas.
  function handleLoadMore() {
    const nextPage = loadedPagesRef.current + 1;
    const requestId = requestIdRef.current;
    setLoadingMore(true);
    setLoadMoreFailed(false);

    searchFiles(queryFor(nextPage, FILE_LIST_PAGE_SIZE, appliedFilters), context)
      .then((response) => {
        // Uma busca, um filtro ou uma ordem nova começou enquanto esta carga corria.
        if (requestId !== requestIdRef.current) return;

        loadedPagesRef.current = nextPage;
        setItems((current) => mergeFilePages(current, response.items));
        setTotalItems(response.pagination.totalItems);
        setPages({ loaded: nextPage, total: response.pagination.totalPages });
      })
      .catch(() => {
        if (requestId === requestIdRef.current) setLoadMoreFailed(true);
      })
      .finally(() => {
        if (requestId === requestIdRef.current) setLoadingMore(false);
      });
  }

  function handleFilterChange(key, value) {
    setDraftFilters((current) => ({ ...current, [key]: value }));
    if (key === "uploadedFrom" || key === "uploadedTo") setSubmitErrors({});
  }

  function applyFilters(nextFilters) {
    setDraftFilters(nextFilters);
    setAppliedFilters(nextFilters);
    setSubmitErrors({});
  }

  function handleApplyFilters() {
    const result = toSearchParams(draftFilters);
    if (result.errors) {
      setSubmitErrors(result.errors);
      return;
    }
    applyFilters({ ...draftFilters });
    setFiltersVisible(false);
  }

  function handleClearFilters() {
    applyFilters(EMPTY_FILE_FILTERS);
  }

  // "Limpar busca" limpa a busca e os filtros aplicados (ARQ 01.2).
  function handleClearSearch() {
    setSearch("");
    applyFilters(EMPTY_FILE_FILTERS);
  }

  function openUpload() {
    router.push("/files/upload");
  }

  const handleHardwareBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/home");
    return true;
  }, []);

  useHardwareBack(handleHardwareBack);

  const isForbidden = loadState === "forbidden";
  const isNarrowed = isListNarrowed(debouncedSearch, appliedFilters);
  const hasFolders = folderList.state === "ready" && folderList.folders.length > 0;
  // O vazio é sem pastas e sem arquivos fora delas (ARQ 01.3).
  const isEmpty =
    loadState === "ready" && totalItems === 0 && !isNarrowed && !hasFolders &&
    folderList.state !== "loading";
  const onlyFolders = loadState === "ready" && totalItems === 0 && !isNarrowed && hasFolders;
  const isWithoutResults = loadState === "ready" && totalItems === 0 && isNarrowed;
  const hasList = loadState === "ready" && totalItems > 0;

  function renderContent() {
    if (loadState === "loading") {
      return <SkeletonList label="Carregando arquivos…" />;
    }

    if (loadState === "error") {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: loadList }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar os arquivos"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (onlyFolders) return null;

    if (isEmpty) {
      return (
        <StateCard
          action={canUpload ? { label: "Enviar arquivo", onPress: openUpload, primary: true } : undefined}
          description={
            canUpload ? "Envie o primeiro documento para que ele fique disponível para a rede." : undefined
          }
          icon="folder"
          title="Nenhum arquivo enviado ainda"
        />
      );
    }

    if (isWithoutResults) {
      return (
        <StateCard
          action={{ label: "Limpar busca", onPress: handleClearSearch }}
          description={
            debouncedSearch
              ? `Não encontramos arquivos para “${debouncedSearch}”. Revise a busca ou limpe os filtros.`
              : "Não encontramos arquivos com os filtros aplicados. Revise a busca ou limpe os filtros."
          }
          icon="search"
          title="Nenhum arquivo encontrado"
        />
      );
    }

    return (
      <>
        <View style={styles.list}>
          {items.map((file, index) => (
            <Fragment key={file.id}>
              {index > 0 ? <FileCardDivider /> : null}
              <FileCard
                file={file}
                onPress={() => router.push(`/files/${encodeURIComponent(file.id)}`)}
              />
            </Fragment>
          ))}
        </View>
        <View style={styles.loadMore}>
          <Text style={styles.loadedSummary}>{formatLoadedSummary(items.length, totalItems)}</Text>
          {loadMoreFailed ? (
            // A carga seguinte falhou: as já carregadas ficam, com o erro de
            // carregamento da seção 4.3 da especificação de UX/UI.
            <StateCard
              action={{ label: "Tentar novamente", onPress: handleLoadMore }}
              description="Verifique sua conexão e tente novamente."
              icon="alert-circle"
              title="Não foi possível carregar os arquivos"
              tone={STATE_CARD_TONES.WARNING}
            />
          ) : hasMoreFiles(pages.loaded, pages.total) ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label={formatLoadMoreLabel(pages.loaded, totalItems)}
              loading={loadingMore}
              onPress={handleLoadMore}
              size={BUTTON_SIZES.LARGE}
              style={styles.loadMoreButton}
              textStyle={styles.loadMoreButtonText}
            />
          ) : null}
        </View>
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
        <PageHeading
          subtitle={
            isDirectorView
              ? "Você tem acesso às pastas de todos os setores e propriedades."
              : "Organize os documentos da rede em pastas. Você só vê as pastas que pode acessar."
          }
          title="Arquivos"
          variant="frame"
        />
        {isDirectorView && !isForbidden ? (
          <InlineAlert title="Acesso da Diretoria: vale para todas as unidades." />
        ) : null}

        {isForbidden ? (
          // ARQ 01.6: sem `files.files.read`, nem busca nem filtros.
          <StateCard
            action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
            description="Fale com um administrador para liberar a consulta de arquivos da rede."
            icon="lock"
            title="Você não tem acesso a esta área"
          />
        ) : (
          <>
            <SearchFilterBar
              appearance={SEARCH_FILTER_APPEARANCES.PILL}
              filtersVisible={filtersVisible}
              variant={SEARCH_FILTER_VARIANTS.PILL}
              onChangeText={setSearch}
              onFilterPress={() => setFiltersVisible((visible) => !visible)}
              placeholder="Buscar arquivo ou pasta"
              value={search}
            />
            <FileFilterSheet
              applyDisabled={hasRangeError}
              errors={{ ...submitErrors, ...rangeErrors }}
              onApply={handleApplyFilters}
              onChange={handleFilterChange}
              onClear={handleClearFilters}
              onClose={() => setFiltersVisible(false)}
              previewTotal={previewTotal}
              uploaderOptions={uploaderOptions}
              values={draftFilters}
              visible={filtersVisible}
            />
            <FilterChips
              chips={describeAppliedFilters(appliedFilters, uploaderOptions)}
              onClear={handleClearFilters}
              onRemove={(key) => applyFilters(removeAppliedFilter(appliedFilters, key))}
            />
            <FolderSection
              folders={folderList.folders}
              groupByOwner={isDirectorView}
              hasMore={folderList.hasMore}
              loadingMore={folderList.loadingMore}
              onLoadMore={folderList.loadMore}
              onOpen={openFolder}
              onRetry={reloadFolders}
              state={folderList.state}
              totalItems={folderList.totalItems}
            />
            {/* "48 arquivos" e "Ordenar" (ARQ 01), também com o painel aberto
                (ARQ 01.1) e abaixo dos chips dos filtros (ARQ 01.8). */}
            {hasList ? (
              <View style={styles.listHeader}>
                <Text style={styles.listTotal}>{`Arquivos fora de pastas · ${totalItems}`}</Text>
                <View style={styles.sortControl}>
                  <Pressable
                    accessibilityHint="Troca o critério entre data e nome"
                    accessibilityLabel={`Ordenar por ${formatSortFieldLabel(sort).toLowerCase()}`}
                    accessibilityRole="button"
                    hitSlop={4}
                    onPress={() => setSort(toggleSortField)}
                    style={({ pressed }) => [styles.sortButton, pressed && styles.pressed]}
                  >
                    <Text style={styles.sortText}>{formatSortFieldLabel(sort)}</Text>
                  </Pressable>
                  <Pressable
                    accessibilityHint="Inverte a ordem da lista"
                    accessibilityLabel={`Ordem: ${describeSort(sort)}`}
                    accessibilityRole="button"
                    hitSlop={4}
                    onPress={() => setSort(toggleSortOrder)}
                    style={({ pressed }) => [styles.sortButton, pressed && styles.pressed]}
                  >
                    <Icon
                      color={colors.brand.primary}
                      name={sort.sortOrder === FILE_SORT_ORDERS.DESC ? "chevron-down" : "chevron-up"}
                      size={16}
                    />
                  </Pressable>
                </View>
              </View>
            ) : null}
            {/* ARQ 01.3: no estado vazio o botão fica dentro do cartão. */}
            {renderContent()}
          </>
        )}
      </KeyboardAwareScrollView>

      {/* Barra de ação fixa enquanto a lista rola (ARQ 01). Não aparece no
          vazio, que traz o botão no cartão (ARQ 01.3), nem sem permissão
          (ARQ 01.6), nem a quem não tem `files.files.create`: a ação sem
          permissão some (DOC-075 q2; SPEC-020, FR-020). Se a permissão for
          retirada depois, o servidor recusa e o envio mostra o pop-up "Sem
          permissão para enviar". */}
      {(canUpload || folderList.canCreateFolder) && !isForbidden && !isEmpty ? (
        <View style={styles.actionBar}>
          <View style={styles.actionRow}>
            {/* "Nova pasta" só para quem o servidor diz que pode criar aqui (M1;
                FR-001, US1-c10). */}
            {folderList.canCreateFolder ? (
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label="Nova pasta"
                onPress={() => setFolderForm(true)}
                shrinkLabel
                size={BUTTON_SIZES.LARGE}
                style={styles.newFolderButton}
                textStyle={styles.uploadButtonText}
              />
            ) : null}
            {canUpload ? (
              <Button
                iconLeft={folderList.canCreateFolder ? undefined : "upload"}
                iconSize={20}
                label="Enviar arquivo"
                testID="enviar-arquivo-fixo"
                onPress={openUpload}
                shrinkLabel
                size={BUTTON_SIZES.LARGE}
                style={styles.uploadButton}
                textStyle={styles.uploadButtonText}
              />
            ) : null}
          </View>
        </View>
      ) : null}

      <FolderToast
        actionLabel={toast ? "Abrir" : undefined}
        bottomOffset={TOAST_ABOVE_ACTION_BAR}
        message={toast?.message}
        onAction={() => {
          toast?.onAction();
          setToast(null);
        }}
        onHide={() => setToast(null)}
      />

      <FolderFormModal
        mode={FOLDER_FORM_MODES.CREATE}
        onClose={() => setFolderForm(false)}
        onFailure={setFolderFailure}
        onSubmit={handleCreateFolder}
        visible={folderForm}
      />
      <AppModal
        description={
          folderFailure?.code === "FOLDER_ACCESS_DENIED"
            ? "Só os responsáveis da unidade criam pastas nela."
            : "Confira sua internet e tente novamente."
        }
        iconName="alert-triangle"
        onRequestClose={() => setFolderFailure(null)}
        primaryAction={{ label: "Entendi", onPress: () => setFolderFailure(null) }}
        title="Não foi possível criar a pasta"
        variant="frame"
        visible={Boolean(folderFailure)}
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
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -4 },
    shadowOpacity: 0.08,
    shadowRadius: 16,
    elevation: 8,
  },
  actionRow: { flexDirection: "row", gap: 12, width: "100%", maxWidth: 720, alignSelf: "center" },
  // Com o recuo de 8, dá as larguras do ARQ 02.01 (143 e 203), e o texto cabe em
  // telas estreitas.
  newFolderButton: { flex: 2, paddingHorizontal: 8 },
  uploadButton: { flex: 3, paddingHorizontal: 8 },
  uploadButtonText: { ...fontVariants.inter.semiBold, fontSize: 16 },
  // A margem desconta a área de toque da ordenação: a linha ocupa os 20 do texto (ARQ 02.01).
  listHeader: {
    marginVertical: -10,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  listTotal: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 14,
    color: colors.palette.grey[900],
  },
  // "Data ↓" do ARQ 01: o critério e a seta são toques separados.
  sortControl: { flexDirection: "row", alignItems: "center" },
  sortButton: { flexDirection: "row", alignItems: "center", paddingHorizontal: 4, paddingVertical: 12 },
  sortText: { ...fontVariants.inter.medium, fontSize: 14, color: colors.brand.primary },
  pressed: { opacity: 0.7 },
  // Linhas num cartão só, com divisores (ARQ 01.32).
  list: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  loadMore: { gap: 12 },
  // "Mostrando X de Y arquivos" e "Mostrar mais N", como no ARQ 01.
  loadedSummary: {
    ...typography.body,
    ...fontVariants.inter.regular,
    textAlign: "center",
    color: colors.palette.grey[600],
  },
  loadMoreButton: {
    borderRadius: 8,
    borderColor: colors.palette.primary[50],
    backgroundColor: colors.palette.primary[50],
  },
  loadMoreButtonText: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    color: colors.brand.primary,
  },
});
