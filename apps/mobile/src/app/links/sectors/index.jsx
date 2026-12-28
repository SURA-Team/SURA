import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import FilterChips from "@/components/ui/FilterChips";
import FilterPanel from "@/components/ui/FilterPanel";
import PageHeading from "@/components/ui/PageHeading";
import SearchFilterBar, {
  SEARCH_FILTER_APPEARANCES,
  SEARCH_FILTER_VARIANTS,
} from "@/components/ui/SearchFilterBar";
import StateCard from "@/components/ui/StateCard";
import LinkCard, { LINK_CARD_VARIANTS } from "@/features/links/components/LinkCard";
import LinkList from "@/features/links/components/LinkList";
import {
  LIST_SORT_ORDERS,
  LinkListHeader,
  LinkLoadMore,
} from "@/features/links/components/LinkListControls";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import { countLabel, describeSectorTypes } from "@/features/links/link-messages";
import { listStatusBadge } from "@/features/links/link-presentation";
import {
  EMPTY_SECTOR_FILTERS,
  buildSectorFilterChips,
  buildSectorFilterFields,
} from "@/features/sectors/sector-list-filters";
import {
  SECTOR_WITHOUT_PRESENCE_LABEL,
  getSectorStatusPresentation,
  propertyTypesOfPresence,
} from "@/features/sectors/sector-presentation";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import useLoadMoreList from "@/features/links/use-load-more-list";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  SECTOR_STATUS,
  getSectorFormOptions,
  getSectorJobTitles,
  listSectors,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants } from "@/theme";

// Dez por vez, como o "Mostrar mais 10" do VINC 08.23 (D16 da SPEC-008).
const PAGE_SIZE = 10;
const SECTOR_LABELS = ["setor", "setores"];

function leave() {
  if (router.canGoBack()) router.back();
  else router.replace("/links");
}

/** "Setor do tipo Hotéis e Sede", ou o texto do setor sem presença. */
function describePresence(presence) {
  return describeSectorTypes(propertyTypesOfPresence(presence), SECTOR_WITHOUT_PRESENCE_LABEL);
}

/** Quantos cargos cada setor da página tem; a falha de um não derruba a lista. */
async function countJobTitles(sectors) {
  const entries = await Promise.all(
    sectors.map((sector) =>
      getSectorJobTitles(sector.id)
        .then((result) => [sector.id, result.jobTitles.length])
        .catch(() => [sector.id, undefined]),
    ),
  );

  return Object.fromEntries(entries);
}

/**
 * Vínculos → Setores: lista dos setores, com busca e filtros (VINC 08.23 a
 * 08.28). Tocar no cartão abre os cargos do setor.
 *
 * PENDENTE na FEAT-ORG-008: os filtros da lista. A tela usa os do contrato
 * (`presence`, `type` e `status`), os mesmos da lista de setores.
 */
export default function LinkSectorsScreen() {
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useLinkPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.SECTORS_READ);
  const canCreate = permissions.includes(PERMISSIONS.SECTORS_CREATE);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_SECTOR_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_SECTOR_FILTERS);
  const [sortOrder, setSortOrder] = useState(LIST_SORT_ORDERS.ASC);
  // Tipos de setor do servidor, para o filtro (SPEC-006, D7); sem eles, o
  // filtro de tipo fica só com "Todos os tipos".
  const [typeOptions, setTypeOptions] = useState([]);
  const filterFields = buildSectorFilterFields(typeOptions);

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
  }, [canRead, permissionsLoaded]);

  // Cada página traz junto a quantidade de cargos de cada setor dela.
  const fetchPage = useCallback(
    async (page) => {
      const response = await listSectors({
        page,
        pageSize: PAGE_SIZE,
        search: debouncedSearch,
        filters: appliedFilters,
        sortOrder,
      });
      return { ...response, details: await countJobTitles(response.items) };
    },
    [appliedFilters, debouncedSearch, sortOrder],
  );
  const list = useLoadMoreList({
    enabled: permissionsLoaded && canRead,
    pageSize: PAGE_SIZE,
    queryKey: JSON.stringify({ search: debouncedSearch, filters: appliedFilters, sortOrder }),
    fetchPage,
  });
  const { loadState } = list;

  // Recarrega a cada foco: ao voltar da seleção, as contagens mudam.
  useFocusEffect(list.reload);

  useHardwareBack(
    useCallback(() => {
      leave();
      return true;
    }, []),
  );

  function handleSearchChange(value) {
    setSearch(value);
  }

  function applyFilters(nextFilters) {
    setDraftFilters(nextFilters);
    setAppliedFilters(nextFilters);
  }

  function toggleSort() {
    setSortOrder((current) =>
      current === LIST_SORT_ORDERS.DESC ? LIST_SORT_ORDERS.ASC : LIST_SORT_ORDERS.DESC,
    );
  }

  // "Limpar busca" limpa a busca e os filtros (seção 5.1 da especificação).
  function handleClearSearch() {
    setSearch("");
    applyFilters(EMPTY_SECTOR_FILTERS);
  }

  const isForbidden =
    (permissionsLoaded && !permissionsFailed && !canRead) || loadState === "forbidden";
  const isFiltering =
    Boolean(debouncedSearch) || Object.values(appliedFilters).some(Boolean);
  const isEmpty = loadState === "ready" && list.totalItems === 0 && !isFiltering;
  const isWithoutResults = loadState === "ready" && list.totalItems === 0 && isFiltering;
  const hasList = loadState === "ready" && list.totalItems > 0;

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError
          entity="os setores"
          onRetry={permissionsFailed ? reloadPermissions : list.reload}
        />
      );
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading entity="setores" />;

    if (isEmpty) {
      return (
        <StateCard
          description="Cadastre um setor para escolher os cargos dele."
          icon="list"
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
              ? `Nenhum setor corresponde a “${debouncedSearch}”.`
              : "Não encontramos setores com esses filtros. Revise a busca ou limpe os filtros."
          }
          icon="search"
          title="Nenhum setor encontrado"
        />
      );
    }

    return (
      <>
        <LinkList>
          {list.items.map((sector) => {
            const status = getSectorStatusPresentation(sector.status);
            const count = list.details[sector.id];

            // VINC 08.23: tipos sob o nome, "N cargos" embaixo e a situação ao
            // lado do nome.
            return (
              <LinkCard
                badges={[listStatusBadge(status, sector.status === SECTOR_STATUS.ACTIVE)]}
                icon="list"
                key={sector.id}
                lineLimit={2}
                lines={[describePresence(sector.presence)]}
                meta={count === undefined ? undefined : countLabel(count, "cargo", "cargos")}
                onPress={() => router.push(`/links/sectors/${sector.id}`)}
                title={sector.name}
                variant={LINK_CARD_VARIANTS.ROW}
              />
            );
          })}
        </LinkList>
        <LinkLoadMore
          entity="os setores"
          failed={list.loadMoreFailed}
          hasMore={list.hasMore}
          itemLabels={SECTOR_LABELS}
          loaded={list.items.length}
          loadingMore={list.loadingMore}
          nextCount={list.nextCount}
          onLoadMore={list.loadMore}
          total={list.totalItems}
        />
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
          backAccessibilityLabel="Voltar"
          onBack={leave}
          subtitle="Escolha um setor para ver e editar os cargos."
          title="Setores"
          variant="frame"
        />

        {isForbidden ? (
          <LinkNoAccess />
        ) : (
          <>
            <SearchFilterBar
              appearance={SEARCH_FILTER_APPEARANCES.PILL}
              filtersVisible={filtersVisible}
              onChangeText={handleSearchChange}
              onFilterPress={() => setFiltersVisible((visible) => !visible)}
              placeholder="Buscar setor"
              value={search}
              variant={SEARCH_FILTER_VARIANTS.PILL}
            />
            {filtersVisible ? (
              <FilterPanel
                fields={filterFields}
                onApply={() => {
                  applyFilters(draftFilters);
                  setFiltersVisible(false);
                }}
                onChange={(key, value) =>
                  setDraftFilters((current) => ({ ...current, [key]: value }))
                }
                onClear={() => applyFilters(EMPTY_SECTOR_FILTERS)}
                title="Filtrar setores"
                values={draftFilters}
              />
            ) : null}
            {/* VINC 04.1: o total e a ordem ficam acima da lista. */}
            {hasList && !filtersVisible ? (
              <LinkListHeader
                itemLabels={SECTOR_LABELS}
                onToggleSort={toggleSort}
                sortOrder={sortOrder}
                total={list.totalItems}
              />
            ) : null}
            <FilterChips
              chips={buildSectorFilterChips(appliedFilters, filterFields)}
              onClear={() => applyFilters(EMPTY_SECTOR_FILTERS)}
              onRemove={(key) => applyFilters({ ...appliedFilters, [key]: "" })}
            />
            {renderContent()}
          </>
        )}
      </KeyboardAwareScrollView>

      {/* Barra de ação fixa enquanto a lista rola (VINC 08.23; D9 da SPEC-008),
          como em `app/properties/index.jsx`. Aparece também ao carregar, no
          vazio, sem resultados e com erro (VINC 08.24 a 08.27; FR-009), e não
          aparece sem permissão de leitura (08.28). Abre o mesmo cadastro da
          tela de setores, sem `origin` (FR-012). */}
      {canCreate && !isForbidden ? (
        <View style={styles.actionBar}>
          <Button
            label="Adicionar setor"
            onPress={() => router.push("/sectors/new")}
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
    // VINC 08.23: 24 até o "Voltar", contando os 13 da área de toque dele.
    paddingTop: 11,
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
});
