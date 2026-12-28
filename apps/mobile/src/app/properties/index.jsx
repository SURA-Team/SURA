import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import ChipGroup from "@/components/ui/ChipGroup";
import FilterChips from "@/components/ui/FilterChips";
import FilterPanel, { FILTER_PANEL_PRESENTATIONS } from "@/components/ui/FilterPanel";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import SearchFilterBar, {
  SEARCH_FILTER_APPEARANCES,
  SEARCH_FILTER_VARIANTS,
} from "@/components/ui/SearchFilterBar";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import PropertyList from "@/features/properties/components/PropertyList";
import {
  EMPTY_PROPERTY_FILTERS,
  PROPERTY_STATUS_CHIP_OPTIONS,
  REGION_OPTIONS_STATE,
  buildFilterChips,
  buildPropertySelectFilterFields,
  clearPanelFilters,
  buildRegionField,
  formatClearFiltersLabel,
  formatStatusPillLabel,
  formatPreviewLabel,
  hasActiveFilters,
  STATUS_ALL_HINT,
  statusChipKey,
  statusFromChipKey,
  toPropertyListFilters,
} from "@/features/properties/property-list-filters";
import {
  PROPERTY_LIST_PAGE_SIZE,
  PROPERTY_SORT_ORDERS,
  formatListTotal,
  formatLoadMoreLabel,
  formatLoadedSummary,
  formatSortLabel,
  hasMoreProperties,
  mergePropertyPages,
  toggleSortOrder,
} from "@/features/properties/property-list-pages";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getPropertyFormOptions,
  listProperties,
} from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Lista de propriedades (TASK-ORG-012 e TASK-ORG-029; PROP 01 a 01.10).
 *
 * Estados (seção 4.1 da especificação de UX/UI): carregando, preenchido,
 * vazio, nenhum resultado, erro de carregamento e sem permissão.
 */
export default function PropertiesScreen() {
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useUserPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.PROPERTIES_READ);
  const canCreate = permissions.includes(PERMISSIONS.PROPERTIES_CREATE);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [statusPillOpen, setStatusPillOpen] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_PROPERTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_PROPERTY_FILTERS);
  const [sortOrder, setSortOrder] = useState(PROPERTY_SORT_ORDERS.ASC);
  // Opções do campo Região, vindas do servidor (SPEC-005, D8). A falha deixa só
  // esse campo indisponível; a lista e os outros filtros seguem.
  const [regionOptions, setRegionOptions] = useState({
    state: REGION_OPTIONS_STATE.LOADING,
    regions: [],
  });
  const regionField = buildRegionField(regionOptions);
  // Total que o painel vai mostrar, para "Ver N propriedades" (PROP 01.1),
  // guardado com a consulta que o contou: vale só enquanto ela não muda.
  const [preview, setPreview] = useState({ query: null, total: null });
  // Propriedades carregadas até aqui e o total da consulta (PROP 01).
  const [items, setItems] = useState([]);
  const [totalItems, setTotalItems] = useState(0);
  // Páginas carregadas e total de páginas da última resposta: decidem o
  // "Mostrar mais".
  const [pages, setPages] = useState({ loaded: 1, total: 1 });
  const [loadState, setLoadState] = useState("loading");
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState(false);
  // Quantas cargas de "Mostrar mais" já foram feitas. Fica em ref para que
  // recarregar ao voltar à tela não dependa dela.
  const loadedPagesRef = useRef(1);
  const requestIdRef = useRef(0);
  // Busca, filtros e ordem da última carga: quando mudam, a lista volta para
  // a primeira página.
  const queryKeyRef = useRef(null);

  useEffect(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    getPropertyFormOptions()
      .then((options) => {
        if (isMounted) {
          setRegionOptions({ state: REGION_OPTIONS_STATE.READY, regions: options?.regions ?? [] });
        }
      })
      .catch(() => {
        if (isMounted) setRegionOptions({ state: REGION_OPTIONS_STATE.ERROR, regions: [] });
      });

    return () => {
      isMounted = false;
    };
  }, [permissionsLoaded, canRead]);

  // Recarrega a cada foco: ao voltar do cadastro, a lista mostra a nova. As
  // páginas já abertas por "Mostrar mais" são pedidas de novo, para a lista
  // não encolher. "Tentar novamente" chama o mesmo carregamento.
  const loadList = useCallback(() => {
      if (!permissionsLoaded || !canRead) return undefined;

      let isMounted = true;
      // Invalida qualquer carga em andamento, inclusive a de "Mostrar mais".
      const requestId = ++requestIdRef.current;
      const queryKey = JSON.stringify({ search: debouncedSearch, filters: appliedFilters, sortOrder });
      if (queryKey !== queryKeyRef.current) {
        queryKeyRef.current = queryKey;
        loadedPagesRef.current = 1;
      }
      const pages = Array.from({ length: loadedPagesRef.current }, (_, index) => index + 1);
      setLoadState("loading");
      setLoadMoreFailed(false);
      setLoadingMore(false);

      Promise.all(
        pages.map((page) =>
          listProperties({
            page,
            pageSize: PROPERTY_LIST_PAGE_SIZE,
            search: debouncedSearch,
            filters: toPropertyListFilters(appliedFilters),
            sortOrder,
          }),
        ),
      )
        .then((responses) => {
          if (!isMounted || requestId !== requestIdRef.current) return;

          setItems(
            responses.reduce((loaded, response) => mergePropertyPages(loaded, response.items), []),
          );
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
  }, [appliedFilters, canRead, debouncedSearch, permissionsLoaded, sortOrder]);

  useFocusEffect(loadList);

  const previewQuery = JSON.stringify({ search: debouncedSearch, filters: draftFilters });

  // Com o painel aberto, conta o que as escolhas dele vão mostrar, com a
  // busca digitada, antes de aplicar. Só o total interessa: pede um item.
  useEffect(() => {
    if (!filtersVisible || !canRead) return undefined;

    let isCurrent = true;
    const query = previewQuery;

    listProperties({
      page: 1,
      pageSize: 1,
      search: debouncedSearch,
      filters: toPropertyListFilters(draftFilters),
      sortOrder,
    })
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

    listProperties({
      page: nextPage,
      pageSize: PROPERTY_LIST_PAGE_SIZE,
      search: debouncedSearch,
      filters: toPropertyListFilters(appliedFilters),
      sortOrder,
    })
      .then((response) => {
        // Uma busca ou um filtro novo começou enquanto esta carga corria.
        if (requestId !== requestIdRef.current) return;

        loadedPagesRef.current = nextPage;
        setItems((current) => mergePropertyPages(current, response.items));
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

  // Busca, ordem e filtros novos voltam para a primeira página no
  // `loadList`, que roda quando a consulta efetiva muda (depois do debounce).
  function handleSearchChange(value) {
    setSearch(value);
  }

  function handleSortPress() {
    setSortOrder(toggleSortOrder);
  }

  function applyFilters(nextFilters) {
    setDraftFilters(nextFilters);
    setAppliedFilters(nextFilters);
  }

  // Limpa tipo e região; a situação fica na pílula (PROP 19.01).
  function handleClearFilters() {
    applyFilters(clearPanelFilters(appliedFilters));
  }

  function handleStatusChange(key) {
    const status = statusFromChipKey(key);
    applyFilters({ ...appliedFilters, status });
    setStatusPillOpen(false);
  }

  // "Limpar busca" limpa a busca e os filtros (decisão de 2026-10-08, seção
  // 4.1 da especificação).
  function handleClearSearch() {
    setSearch("");
    applyFilters(EMPTY_PROPERTY_FILTERS);
  }

  const handleHardwareBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/home");
    return true;
  }, []);

  useHardwareBack(handleHardwareBack);

  // A consulta das permissões que falhou é erro, não falta de permissão.
  const isForbidden =
    (permissionsLoaded && !permissionsFailed && !canRead) || loadState === "forbidden";
  const isFiltering = Boolean(debouncedSearch) || hasActiveFilters(appliedFilters);
  const isEmpty = loadState === "ready" && totalItems === 0 && !isFiltering;
  const isWithoutResults = loadState === "ready" && totalItems === 0 && isFiltering;
  const hasList = !permissionsFailed && loadState === "ready" && totalItems > 0;

  function renderContent() {
    if (!permissionsLoaded) {
      return <SkeletonList label="Carregando propriedades…" />;
    }

    if (permissionsFailed || loadState === "error") {
      return (
        <StateCard
          action={{
            label: "Tentar novamente",
            onPress: permissionsFailed ? reloadPermissions : loadList,
          }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar as propriedades"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (loadState === "loading") {
      return <SkeletonList label="Carregando propriedades…" />;
    }

    if (isEmpty) {
      return (
        <StateCard
          action={
            canCreate
              ? {
                  label: "Cadastrar propriedade",
                  onPress: () => router.push("/properties/new"),
                  primary: true,
                }
              : undefined
          }
          description="Cadastre a primeira propriedade para começar a organizar a estrutura da rede."
          icon="building"
          title="Nenhuma propriedade cadastrada ainda"
        />
      );
    }

    if (isWithoutResults) {
      return (
        <StateCard
          action={{ label: "Limpar busca", onPress: handleClearSearch }}
          description={
            debouncedSearch
              ? `Não encontramos propriedades para “${debouncedSearch}”. Revise a busca ou limpe os filtros.`
              : "Não encontramos propriedades com esses filtros. Revise a busca ou limpe os filtros."
          }
          icon="search-minus"
          title="Nenhuma propriedade encontrada"
        />
      );
    }

    return (
      <>
        <PropertyList
          onPress={(property) => router.push(`/properties/${property.id}`)}
          properties={items}
        />
        <View style={styles.loadMore}>
          <Text style={styles.loadedSummary}>{formatLoadedSummary(items.length, totalItems)}</Text>
          {loadMoreFailed ? (
            // A carga seguinte falhou: as já carregadas ficam, com o erro de
            // carregamento da seção 4.1 da especificação de UX/UI.
            <StateCard
              action={{ label: "Tentar novamente", onPress: handleLoadMore }}
              description="Verifique sua conexão e tente novamente."
              icon="alert-circle"
              title="Não foi possível carregar as propriedades"
              tone={STATE_CARD_TONES.WARNING}
            />
          ) : hasMoreProperties(pages.loaded, pages.total) ? (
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
          subtitle="Gerencie todas as propriedades cadastradas."
          title="Propriedades"
          variant="frame"
        />

        {isForbidden ? (
          // PROP 01.6: sem a permissão de leitura, nem busca nem filtros.
          <StateCard
            action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
            description="Fale com um administrador para liberar a visualização de propriedades."
            icon="lock"
            title="Você não tem acesso a esta área"
          />
        ) : (
          <>
            <SearchFilterBar
              // "Filtros" em pílula e texto da busca cinza (PROP 11.01).
              appearance={SEARCH_FILTER_APPEARANCES.PILL}
              filtersVisible={filtersVisible}
              onChangeText={handleSearchChange}
              onFilterPress={() => setFiltersVisible(true)}
              placeholder="Buscar propriedade"
              value={search}
              variant={SEARCH_FILTER_VARIANTS.PILL}
            />
            {filtersVisible ? (
              // PROP 05.50: folha que sobe do rodapé, com tipo e região; a
              // situação está na pílula da lista (PROP 19.01). "Limpar (n)" volta
              // tipo e região ao padrão e já aplica na lista.
              <FilterPanel
                applyLabel={formatPreviewLabel(previewTotal)}
                clearLabel={formatClearFiltersLabel(draftFilters)}
                fields={buildPropertySelectFilterFields(regionField)}
                onApply={() => {
                  applyFilters(draftFilters);
                  setFiltersVisible(false);
                }}
                onChange={(key, value) =>
                  setDraftFilters((current) => ({ ...current, [key]: value }))
                }
                onClear={handleClearFilters}
                // Fechar sem "Ver N propriedades" descarta a escolha em andamento.
                onClose={() => {
                  setDraftFilters(appliedFilters);
                  setFiltersVisible(false);
                }}
                presentation={FILTER_PANEL_PRESENTATIONS.SCROLL_SHEET}
                title="Filtrar propriedades"
                values={draftFilters}
                visible
              />
            ) : null}
            {/* Pílula "Situação" da lista (PROP 19.01, DEC-114 q3). Aberta, mostra
                os chips de situação; o frame dela está pedido à UX/UI. */}
            <View style={styles.statusPill}>
              <Pressable
                accessibilityHint="Escolhe a situação das propriedades da lista"
                accessibilityRole="button"
                accessibilityState={{ expanded: statusPillOpen }}
                onPress={() => setStatusPillOpen((open) => !open)}
                style={({ pressed }) => [styles.pill, pressed && styles.pressed]}
              >
                <Text style={styles.pillText}>{formatStatusPillLabel(appliedFilters.status)}</Text>
                <Icon
                  color={colors.brand.primary}
                  name={statusPillOpen ? "chevron-up" : "chevron-down"}
                  size={16}
                />
              </Pressable>
              {statusPillOpen ? (
                <ChipGroup
                  label="Situação"
                  onChange={handleStatusChange}
                  options={PROPERTY_STATUS_CHIP_OPTIONS}
                  value={statusChipKey(appliedFilters.status)}
                />
              ) : null}
              {!appliedFilters.status ? <Text style={styles.pillHint}>{STATUS_ALL_HINT}</Text> : null}
            </View>
            {/* PROP 11.03: sem o Serviço de Usuários, o aviso fica acima do total. */}
            {hasList && items.some((property) => property.collaboratorsCount === null) ? (
              <InlineAlert
                icon="alert-triangle"
                style={styles.collaboratorsAlert}
                title="Não foi possível mostrar os colaboradores agora. O resto da lista funciona normalmente."
                titleStyle={styles.collaboratorsAlertText}
                tone={ALERT_TONES.WARNING}
              />
            ) : null}
            {/* PROP 01.8: o total e a ordem ficam acima dos chips dos filtros. */}
            {hasList ? (
              <View style={styles.listHeader}>
                <Text style={styles.listTotal}>{formatListTotal(totalItems, isFiltering)}</Text>
                <Pressable
                  accessibilityHint="Alterna a ordem dos nomes entre A–Z e Z–A"
                  accessibilityRole="button"
                  hitSlop={4}
                  onPress={handleSortPress}
                  style={({ pressed }) => [styles.sortButton, pressed && styles.pressed]}
                >
                  <Text style={styles.sortText}>{formatSortLabel(sortOrder)}</Text>
                  <Icon color={colors.brand.primary} name="chevron-down" size={16} />
                </Pressable>
              </View>
            ) : null}
            <FilterChips
              chips={buildFilterChips(appliedFilters, regionField)}
              onClear={handleClearFilters}
              onRemove={(key) => applyFilters({ ...appliedFilters, [key]: "" })}
            />
            {/* PROP 01.3: no estado vazio o botão fica dentro do cartão. */}
            {renderContent()}
          </>
        )}
      </KeyboardAwareScrollView>

      {/* Barra de ação fixa enquanto a lista rola (PROP 01). Não aparece no
          vazio, que traz o botão no cartão (PROP 01.3), nem sem permissão de
          leitura (PROP 01.6). A área segura inferior fica com o layout. */}
      {canCreate && !isForbidden && !isEmpty ? (
        <View style={styles.actionBar}>
          <Button
            label="Cadastrar propriedade"
            onPress={() => router.push("/properties/new")}
            size={BUTTON_SIZES.LARGE}
            style={styles.addButton}
            textStyle={styles.addButtonText}
          />
        </View>
      ) : null}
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
  addButton: { width: "100%", maxWidth: 720, alignSelf: "center", borderRadius: 12 },
  addButtonText: { ...fontVariants.inter.semiBold, fontSize: 16 },
  // "70 propriedades" e "Ordenar: A–Z" (PROP 01).
  collaboratorsAlert: { borderWidth: 0, borderRadius: 12 },
  collaboratorsAlertText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.status.warningText,
  },
  listHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  listTotal: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 14,
    color: colors.palette.grey[900],
  },
  // PROP 11.01: texto na margem direita e a 16 da lista. As margens negativas
  // tiram do desenho o espaço que serve só para a área de toque.
  sortButton: {
    marginVertical: -12,
    marginRight: -8,
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 13,
  },
  sortText: { ...fontVariants.inter.medium, fontSize: 13, lineHeight: 19, color: colors.brand.primary },
  // "Situação: Todas" (PROP 19.01).
  statusPill: { gap: 8 },
  pill: {
    alignSelf: "flex-start",
    minHeight: 44,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 999,
    backgroundColor: colors.surface.default,
  },
  pillText: { ...fontVariants.inter.medium, fontSize: 14, color: colors.palette.grey[900] },
  pillHint: { ...fontVariants.inter.regular, fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
  pressed: { opacity: 0.7 },
  loadMore: { gap: 12 },
  // "Mostrando X de Y propriedades" e "Mostrar mais N" como no PROP 01.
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
