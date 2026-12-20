import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FilterChips from "@/components/ui/FilterChips";
import FilterPanel from "@/components/ui/FilterPanel";
import Icon from "@/components/ui/Icon";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchFilterBar from "@/components/ui/SearchFilterBar";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import SectorList from "@/features/sectors/components/SectorList";
import SectorPresenceCard from "@/features/sectors/components/SectorPresenceCard";
import {
  SECTORS_REPORT_DOWNLOADED_DIALOG,
  sectorsReportFailedDialog,
  sectorsReportOfflineDialog,
} from "@/features/sectors/sector-dialogs";
import {
  SECTOR_LIST_DEFAULT_FILTERS,
  buildSectorFilterChips,
  buildSectorListFilterFields,
  formatSectorPreviewLabel,
  hasActiveSectorListFilters,
} from "@/features/sectors/sector-list-filters";
import {
  SECTOR_LIST_PAGE_SIZE,
  SECTOR_SORT_ORDERS,
  formatListTotal,
  formatLoadMoreLabel,
  formatLoadedSummary,
  formatSortLabel,
  hasMoreSectors,
  mergeSectorPages,
  toggleSortOrder,
} from "@/features/sectors/sector-list-pages";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { deliverFile } from "@/services/files/deliver-file";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  SECTOR_PRESENCE_METRICS,
  exportSectorsReport,
  getSectorFormOptions,
  getSectorPresenceRanking,
  listSectors,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants, typography } from "@/theme";

// Quando a resposta não traz `Content-Disposition`.
const SECTORS_REPORT_FALLBACK_FILE_NAME = "relatorio-setores.csv";

// Texto do estado sem conexão aprovado pela UX/UI na DEC-029 q5 (item 7 das
// "Pendências" do plano da SPEC-006; D11).
const OFFLINE_TITLE = "Sem conexão";
const OFFLINE_DESCRIPTION = "Verifique a internet e tente novamente.";

/**
 * Lista de setores (TASK-ORG-006, TASK-ORG-013 e SPEC-006; SET 01 a 01.9).
 *
 * Estados (seção 4.1 da especificação de UX/UI): carregando, preenchido,
 * vazio, nenhum resultado, erro de carregamento, sem conexão e sem permissão.
 * O gráfico de presença some nos estados vazio, nenhum resultado e erro (seção
 * 6.1). A lista abre em "Todas", A–Z, e carrega 10 setores por vez, como a de
 * propriedades (SPEC-006, D6 e D7).
 */
export default function SectorsScreen() {
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useUserPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.SECTORS_READ);
  const canCreate = permissions.includes(PERMISSIONS.SECTORS_CREATE);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(SECTOR_LIST_DEFAULT_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(SECTOR_LIST_DEFAULT_FILTERS);
  const [sortOrder, setSortOrder] = useState(SECTOR_SORT_ORDERS.ASC);
  // Tipos de setor do servidor, para o filtro (D7).
  const [typeOptions, setTypeOptions] = useState([]);
  const filterFields = buildSectorListFilterFields(typeOptions);
  // Total que o painel vai mostrar, para "Ver N setores", guardado com a
  // consulta que o contou: vale só enquanto ela não muda.
  const [preview, setPreview] = useState({ query: null, total: null });
  // Setores carregados até aqui, o total e as páginas da última resposta.
  const [items, setItems] = useState([]);
  const [totalItems, setTotalItems] = useState(0);
  const [pages, setPages] = useState({ loaded: 1, total: 1 });
  const [loadState, setLoadState] = useState("loading");
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState(false);
  const loadedPagesRef = useRef(1);
  const requestIdRef = useRef(0);
  const queryKeyRef = useRef(null);
  const [metric, setMetric] = useState(SECTOR_PRESENCE_METRICS.PROPERTIES);
  const [ranking, setRanking] = useState(null);
  const [rankingError, setRankingError] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const [isExporting, setIsExporting] = useState(false);
  const [exportDialog, setExportDialog] = useState(null);

  // Recarrega a cada foco: ao voltar do cadastro ou da edição, a lista mostra o
  // que foi salvo. As páginas já abertas por "Mostrar mais" são pedidas de
  // novo, para a lista não encolher.
  const loadList = useCallback(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    const requestId = ++requestIdRef.current;
    const queryKey = JSON.stringify({ search: debouncedSearch, filters: appliedFilters, sortOrder });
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
        listSectors({
          page,
          pageSize: SECTOR_LIST_PAGE_SIZE,
          search: debouncedSearch,
          filters: appliedFilters,
          sortOrder,
        }),
      ),
    )
      .then((responses) => {
        if (!isMounted || requestId !== requestIdRef.current) return;

        setItems(responses.reduce((loaded, response) => mergeSectorPages(loaded, response.items), []));
        const { pagination } = responses[responses.length - 1];
        setTotalItems(pagination.totalItems);
        setPages({ loaded: responses.length, total: pagination.totalPages });
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted || requestId !== requestIdRef.current) return;
        if (error?.code === "FORBIDDEN") setLoadState("forbidden");
        else if (error?.code === "NETWORK_ERROR") setLoadState("offline");
        else setLoadState("error");
      });

    return () => {
      isMounted = false;
    };
  }, [appliedFilters, canRead, debouncedSearch, permissionsLoaded, sortOrder]);

  useFocusEffect(loadList);

  useEffect(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    getSectorFormOptions()
      .then((options) => {
        if (isMounted) setTypeOptions(options?.types ?? []);
      })
      .catch(() => {});

    return () => {
      isMounted = false;
    };
  }, [canRead, permissionsLoaded, retryCount]);

  // O gráfico ignora busca e filtros: compara a rede inteira.
  useEffect(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;

    getSectorPresenceRanking({ metric })
      .then((nextRanking) => {
        if (isMounted) setRanking(nextRanking);
      })
      .catch(() => {
        if (isMounted) setRankingError(true);
      });

    return () => {
      isMounted = false;
    };
  }, [canRead, metric, permissionsLoaded, retryCount]);

  const previewQuery = JSON.stringify({ search: debouncedSearch, filters: draftFilters });

  // Com o painel aberto, conta o que as escolhas dele vão mostrar, antes de
  // aplicar. Só o total interessa: pede um item (seção 4.4).
  useEffect(() => {
    if (!filtersVisible || !canRead) return undefined;

    let isCurrent = true;
    const query = previewQuery;

    listSectors({ page: 1, pageSize: 1, search: debouncedSearch, filters: draftFilters, sortOrder })
      .then((response) => {
        if (isCurrent) setPreview({ query, total: response.pagination.totalItems });
      })
      .catch(() => {
        if (isCurrent) setPreview({ query, total: null });
      });

    return () => {
      isCurrent = false;
    };
  }, [canRead, debouncedSearch, draftFilters, filtersVisible, previewQuery, sortOrder]);
  const previewTotal = preview.query === previewQuery ? preview.total : null;

  // "Mostrar mais": pede a página seguinte e a junta às já carregadas.
  function handleLoadMore() {
    const nextPage = loadedPagesRef.current + 1;
    const requestId = requestIdRef.current;
    setLoadingMore(true);
    setLoadMoreFailed(false);

    listSectors({
      page: nextPage,
      pageSize: SECTOR_LIST_PAGE_SIZE,
      search: debouncedSearch,
      filters: appliedFilters,
      sortOrder,
    })
      .then((response) => {
        if (requestId !== requestIdRef.current) return;

        loadedPagesRef.current = nextPage;
        setItems((current) => mergeSectorPages(current, response.items));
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

  // Uma falha da rede ou do serviço atinge também o painel e os tipos de setor,
  // que a lista não pede: "Tentar novamente" repete os três.
  function handleRetry() {
    setRanking(null);
    setRankingError(false);
    setRetryCount((current) => current + 1);
    loadList();
  }

  // Limpa antes de carregar, para não misturar barras e rótulo de métricas.
  function handleMetricChange(nextMetric) {
    setRanking(null);
    setRankingError(false);
    setMetric(nextMetric);
  }

  function applyFilters(nextFilters) {
    setDraftFilters(nextFilters);
    setAppliedFilters(nextFilters);
  }

  function handleClearFilters() {
    applyFilters(SECTOR_LIST_DEFAULT_FILTERS);
  }

  // "Limpar busca" limpa a busca e os filtros (decisão de 2026-10-08, seção
  // 4.1 da especificação).
  function handleClearSearch() {
    setSearch("");
    applyFilters(SECTOR_LIST_DEFAULT_FILTERS);
  }

  // Mesma busca e filtros da lista, sem paginação nem ordem (D2). O CSV vem na
  // resposta da requisição autenticada e é entregue daqui, sem pôr token em URL
  // (ADR-018).
  async function handleExport() {
    if (isExporting) return;

    setIsExporting(true);
    try {
      const report = await exportSectorsReport({
        search: debouncedSearch,
        filters: appliedFilters,
      });
      await deliverFile({
        bytes: report.bytes,
        fileName: report.fileName ?? SECTORS_REPORT_FALLBACK_FILE_NAME,
        mimeType: "text/csv",
        uti: "public.comma-separated-values-text",
        dialogTitle: "Relatório de setores",
      });
      setExportDialog(SECTORS_REPORT_DOWNLOADED_DIALOG);
    } catch (error) {
      // Sessão encerrada: o app já foi para o login. "Tentar novamente" repete
      // com os mesmos filtros (D10); sem conexão, o aviso de D11.
      if (error?.code === "NETWORK_ERROR") {
        setExportDialog(sectorsReportOfflineDialog(handleExport));
      } else if (error?.code !== "SESSION_ENDED") {
        setExportDialog(sectorsReportFailedDialog(handleExport));
      }
    } finally {
      setIsExporting(false);
    }
  }

  // Sem pilha (o menu usa `replace`), o voltar do Android vai para a home.
  const handleHardwareBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/home");
    return true;
  }, []);

  useHardwareBack(handleHardwareBack);

  // A consulta das permissões que falhou é erro, não falta de permissão.
  const isForbidden =
    (permissionsLoaded && !permissionsFailed && !canRead) || loadState === "forbidden";
  const isFiltering = Boolean(debouncedSearch) || hasActiveSectorListFilters(appliedFilters);
  const isEmpty = loadState === "ready" && totalItems === 0 && !isFiltering;
  const isWithoutResults = loadState === "ready" && totalItems === 0 && isFiltering;
  const hasError = permissionsFailed || loadState === "error" || loadState === "offline";
  const hasList = !permissionsFailed && loadState === "ready" && totalItems > 0;
  const showChart = permissionsLoaded && !hasError && !isEmpty && !isWithoutResults;

  function renderContent() {
    if (loadState === "offline") {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: handleRetry }}
          description={OFFLINE_DESCRIPTION}
          icon="offline"
          title={OFFLINE_TITLE}
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (hasError) {
      return (
        <StateCard
          action={{
            label: "Tentar novamente",
            onPress: permissionsFailed ? reloadPermissions : handleRetry,
          }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar os setores"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (!permissionsLoaded || loadState === "loading") {
      return <SkeletonList label="Carregando setores…" />;
    }

    if (isEmpty) {
      return (
        <StateCard
          action={
            canCreate
              ? {
                  label: "Adicionar setor",
                  onPress: () => router.push("/sectors/new"),
                  primary: true,
                }
              : undefined
          }
          description="Cadastre o primeiro setor para começar a organizar a estrutura da rede."
          icon="sector"
          title="Nenhum setor cadastrado ainda"
        />
      );
    }

    if (isWithoutResults) {
      return (
        <StateCard
          action={{ label: "Limpar busca", onPress: handleClearSearch }}
          description={
            debouncedSearch
              ? `Não encontramos setores para “${debouncedSearch}”. Revise a busca ou limpe os filtros.`
              : "Não encontramos setores com esses filtros. Revise a busca ou limpe os filtros."
          }
          icon="search-minus"
          title="Nenhum setor encontrado"
        />
      );
    }

    return (
      <>
        <SectorList onPress={(sector) => router.push(`/sectors/${sector.id}`)} sectors={items} />
        <View style={styles.loadMore}>
          <Text style={styles.loadedSummary}>{formatLoadedSummary(items.length, totalItems)}</Text>
          {loadMoreFailed ? (
            // A carga seguinte falhou: os já carregados ficam, com o erro de
            // carregamento da seção 4.1 da especificação de UX/UI.
            <StateCard
              action={{ label: "Tentar novamente", onPress: handleLoadMore }}
              description="Verifique sua conexão e tente novamente."
              icon="alert-circle"
              title="Não foi possível carregar os setores"
              tone={STATE_CARD_TONES.WARNING}
            />
          ) : hasMoreSectors(pages.loaded, pages.total) ? (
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
        <ScreenHeader
          subtitle="Veja em quantos hotéis ou sedes cada setor está presente."
          title="Setores"
        />

        {isForbidden ? (
          // SET 01.6: sem a permissão de leitura, nem busca nem filtros.
          <StateCard
            action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
            description="Fale com um administrador para liberar a visualização de setores."
            icon="lock"
            title="Você não tem acesso a esta área"
          />
        ) : (
          <>
            {showChart ? (
              <SectorPresenceCard
                hasError={rankingError}
                metric={metric}
                onMetricChange={handleMetricChange}
                ranking={ranking}
              />
            ) : null}

            <SearchFilterBar
              filtersVisible={filtersVisible}
              onChangeText={setSearch}
              onFilterPress={() => setFiltersVisible((visible) => !visible)}
              placeholder="Buscar setor"
              value={search}
            />
            {filtersVisible ? (
              <FilterPanel
                applyLabel={formatSectorPreviewLabel(previewTotal)}
                clearButtonStyle={BUTTON_STYLES.OUTLINE}
                fields={filterFields}
                fillApply
                onApply={() => {
                  applyFilters(draftFilters);
                  setFiltersVisible(false);
                }}
                onChange={(key, value) =>
                  setDraftFilters((current) => ({ ...current, [key]: value }))
                }
                onClear={handleClearFilters}
                title="Filtrar setores"
                values={draftFilters}
              />
            ) : null}
            {/* O total e a ordem ficam acima dos chips, como na lista de
                propriedades (seção 4.4). */}
            {hasList && !filtersVisible ? (
              <View style={styles.listHeader}>
                <Text style={styles.listTotal}>{formatListTotal(totalItems, isFiltering)}</Text>
                <Pressable
                  accessibilityHint="Alterna a ordem dos nomes entre A–Z e Z–A"
                  accessibilityRole="button"
                  hitSlop={4}
                  onPress={() => setSortOrder(toggleSortOrder)}
                  style={({ pressed }) => [styles.sortButton, pressed && styles.pressed]}
                >
                  <Text style={styles.sortText}>{formatSortLabel(sortOrder)}</Text>
                  <Icon color={colors.brand.primary} name="chevron-down" size={16} />
                </Pressable>
              </View>
            ) : null}
            <FilterChips
              chips={buildSectorFilterChips(appliedFilters, filterFields)}
              onClear={handleClearFilters}
              onRemove={(key) =>
                applyFilters({ ...appliedFilters, [key]: SECTOR_LIST_DEFAULT_FILTERS[key] })
              }
            />

            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              iconLeft="download"
              iconSize={18}
              label="Exportar relatório"
              loading={isExporting}
              // Seção 5.3 das Mensagens; o botão fica bloqueado (D10).
              loadingLabel="Gerando relatório…"
              onPress={handleExport}
              size={BUTTON_SIZES.LARGE}
              style={styles.actionButton}
              textStyle={styles.actionText}
            />

            <Text style={styles.sectionTitle}>Todos os setores</Text>

            {renderContent()}
          </>
        )}
      </KeyboardAwareScrollView>

      {/* Barra de ação fixa enquanto a lista rola (SPEC-006, D9). Não aparece no
          vazio, que traz o botão no cartão (SET 01.3), nem sem permissão de
          leitura (SET 01.6). */}
      {canCreate && !isForbidden && !isEmpty ? (
        <View style={styles.actionBar}>
          <Button
            iconLeft="plus"
            iconSize={20}
            label="Adicionar setor"
            onPress={() => router.push("/sectors/new")}
            size={BUTTON_SIZES.LARGE}
            style={styles.addButton}
            textStyle={styles.addButtonText}
          />
        </View>
      ) : null}

      <AppModal
        {...(exportDialog ?? SECTORS_REPORT_DOWNLOADED_DIALOG)}
        onRequestClose={() => setExportDialog(null)}
        visible={Boolean(exportDialog)}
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
  actionButton: { borderRadius: 12 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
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
  addButton: { width: "100%", maxWidth: 720, alignSelf: "center", borderRadius: 12 },
  addButtonText: { ...fontVariants.inter.semiBold, fontSize: 16 },
  sectionTitle: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    marginTop: 8,
    color: colors.text.primary,
  },
  listHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  listTotal: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 14,
    color: colors.palette.grey[900],
  },
  sortButton: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 8, paddingVertical: 12 },
  sortText: { ...fontVariants.inter.medium, fontSize: 14, color: colors.brand.primary },
  pressed: { opacity: 0.7 },
  loadMore: { gap: 12 },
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
