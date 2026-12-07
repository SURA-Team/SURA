import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import FilterChips from "@/components/ui/FilterChips";
import FilterPanel from "@/components/ui/FilterPanel";
import PageHeading from "@/components/ui/PageHeading";
import Pagination from "@/components/ui/Pagination";
import SearchFilterBar from "@/components/ui/SearchFilterBar";
import StateCard from "@/components/ui/StateCard";
import LinkCard from "@/features/links/components/LinkCard";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import { countLabel } from "@/features/links/link-messages";
import { findPageOutOfRange } from "@/features/properties/property-list-filters";
import {
  EMPTY_SECTOR_FILTERS,
  buildSectorFilterChips,
  buildSectorFilterFields,
} from "@/features/sectors/sector-list-filters";
import {
  SECTOR_WITHOUT_PRESENCE_LABEL,
  getSectorPresenceLabel,
  getSectorStatusPresentation,
} from "@/features/sectors/sector-presentation";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getSectorFormOptions,
  getSectorJobTitles,
  listSectors,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants } from "@/theme";

// Seis por página, como as demais listas de Estrutura Organizacional.
const PAGE_SIZE = 6;

function leave() {
  if (router.canGoBack()) router.back();
  else router.replace("/links");
}

/** "Setor do tipo Hotéis e sedes", ou o texto do setor sem presença. */
function describePresence(presence) {
  const label = getSectorPresenceLabel(presence);
  return label === SECTOR_WITHOUT_PRESENCE_LABEL ? label : `Setor do tipo ${label}`;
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
 * Vínculos → Setores: lista dos setores, com busca e filtros (VINC 04.1 e
 * estados 04.1.1 a 04.1.5). Tocar no cartão abre os cargos do setor.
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
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_SECTOR_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_SECTOR_FILTERS);
  const [response, setResponse] = useState(null);
  const [jobTitleCounts, setJobTitleCounts] = useState({});
  const [loadState, setLoadState] = useState("loading");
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

  // Recarrega a cada foco: ao voltar da seleção, as contagens mudam.
  const loadList = useCallback(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    setLoadState("loading");

    listSectors({ page, pageSize: PAGE_SIZE, search: debouncedSearch, filters: appliedFilters })
      .then(async (nextResponse) => {
        if (!isMounted) return;

        // A página aberta deixou de existir: pede a última, que recarrega.
        const lastPage = findPageOutOfRange(nextResponse.pagination, page);
        if (lastPage !== null) {
          setPage(lastPage);
          return;
        }

        const counts = await countJobTitles(nextResponse.items);
        if (!isMounted) return;
        setJobTitleCounts(counts);
        setResponse(nextResponse);
        setLoadState("ready");
      })
      .catch((error) => {
        if (isMounted) setLoadState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [appliedFilters, canRead, debouncedSearch, page, permissionsLoaded]);

  useFocusEffect(loadList);

  useHardwareBack(
    useCallback(() => {
      leave();
      return true;
    }, []),
  );

  function handleSearchChange(value) {
    setSearch(value);
    setPage(1);
  }

  function applyFilters(nextFilters) {
    setDraftFilters(nextFilters);
    setAppliedFilters(nextFilters);
    setPage(1);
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
  const isEmpty =
    loadState === "ready" && response?.pagination.totalItems === 0 && !isFiltering;
  const isWithoutResults =
    loadState === "ready" && response?.pagination.totalItems === 0 && isFiltering;

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError
          entity="os setores"
          onRetry={permissionsFailed ? reloadPermissions : loadList}
        />
      );
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading entity="setores" />;

    if (isEmpty) {
      return (
        <StateCard
          action={
            canCreate
              ? { label: "Adicionar setor", onPress: () => router.push("/sectors/new"), primary: true }
              : undefined
          }
          description="Cadastre o primeiro setor para começar a organizar os vínculos."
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
        <View style={styles.list}>
          {response.items.map((sector) => {
            const status = getSectorStatusPresentation(sector.status);
            const count = jobTitleCounts[sector.id];

            return (
              <LinkCard
                badges={[{ ...status, accessibilityLabel: `Situação: ${status.label}` }]}
                key={sector.id}
                lines={[
                  describePresence(sector.presence),
                  count === undefined ? null : countLabel(count, "cargo", "cargos"),
                ]}
                onPress={() => router.push(`/links/sectors/${sector.id}`)}
                title={sector.name}
              />
            );
          })}
        </View>
        <Pagination {...response.pagination} itemLabel="setores" onPageChange={setPage} />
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
        />

        {isForbidden ? (
          <LinkNoAccess access="a visualização de setores" />
        ) : (
          <>
            <SearchFilterBar
              filtersVisible={filtersVisible}
              onChangeText={handleSearchChange}
              onFilterPress={() => setFiltersVisible((visible) => !visible)}
              placeholder="Buscar setor"
              value={search}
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
            <FilterChips
              chips={buildSectorFilterChips(appliedFilters, filterFields)}
              onClear={() => applyFilters(EMPTY_SECTOR_FILTERS)}
              onRemove={(key) => applyFilters({ ...appliedFilters, [key]: "" })}
            />
            {/* No estado vazio o botão fica dentro do cartão (seção 5.1). */}
            {canCreate && !isEmpty ? (
              <Button
                iconLeft="plus"
                iconSize={16}
                label="Adicionar setor"
                onPress={() => router.push("/sectors/new")}
                size={BUTTON_SIZES.LARGE}
                style={styles.addButton}
                textStyle={styles.addButtonText}
              />
            ) : null}
            {renderContent()}
          </>
        )}
      </KeyboardAwareScrollView>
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
  list: { gap: 16 },
  addButton: { borderRadius: 8 },
  addButtonText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
});
