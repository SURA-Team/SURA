import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import FilterChips from "@/components/ui/FilterChips";
import FilterPanel from "@/components/ui/FilterPanel";
import PageHeading from "@/components/ui/PageHeading";
import Pagination from "@/components/ui/Pagination";
import SearchFilterBar from "@/components/ui/SearchFilterBar";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import PropertyList from "@/features/properties/components/PropertyList";
import {
  EMPTY_PROPERTY_FILTERS,
  PROPERTY_FILTER_FIELDS,
  buildFilterChips,
  findPageOutOfRange,
  hasActiveFilters,
} from "@/features/properties/property-list-filters";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { listProperties } from "@/services/properties/properties-service";
import { colors, fontVariants } from "@/theme";

// Seis por página, como o PROP 01 ("Mostrando 1–6 de 70 propriedades").
const PAGE_SIZE = 6;

/**
 * Lista de propriedades (TASK-ORG-012; PROP 01 a 01.9).
 *
 * Estados (seção 4.1 da especificação de UX/UI): carregando, preenchido,
 * vazio, nenhum resultado, erro de carregamento e sem permissão.
 */
export default function PropertiesScreen() {
  const insets = useSafeAreaInsets();
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useUserPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.PROPERTIES_READ);
  const canCreate = permissions.includes(PERMISSIONS.PROPERTIES_CREATE);
  const canUpdate = permissions.includes(PERMISSIONS.PROPERTIES_UPDATE);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_PROPERTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_PROPERTY_FILTERS);
  const [response, setResponse] = useState(null);
  const [loadState, setLoadState] = useState("loading");

  // Recarrega a cada foco: ao voltar do cadastro, a lista mostra a nova.
  // "Tentar novamente" chama o mesmo carregamento.
  const loadList = useCallback(() => {
      if (!permissionsLoaded || !canRead) return undefined;

      let isMounted = true;
      setLoadState("loading");

      listProperties({
        page,
        pageSize: PAGE_SIZE,
        search: debouncedSearch,
        filters: appliedFilters,
      })
        .then((nextResponse) => {
          if (!isMounted) return;

          // A página aberta deixou de existir: pede a última, que recarrega.
          const lastPage = findPageOutOfRange(nextResponse.pagination, page);
          if (lastPage !== null) {
            setPage(lastPage);
            return;
          }

          setResponse(nextResponse);
          setLoadState("ready");
        })
        .catch((error) => {
          if (!isMounted) return;
          setLoadState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
        });

      return () => {
        isMounted = false;
      };
  }, [appliedFilters, canRead, debouncedSearch, page, permissionsLoaded]);

  useFocusEffect(loadList);

  function handleSearchChange(value) {
    setSearch(value);
    setPage(1);
  }

  function applyFilters(nextFilters) {
    setDraftFilters(nextFilters);
    setAppliedFilters(nextFilters);
    setPage(1);
  }

  function handleClearFilters() {
    applyFilters(EMPTY_PROPERTY_FILTERS);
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
  const isEmpty =
    loadState === "ready" && response?.pagination.totalItems === 0 && !isFiltering;
  const isWithoutResults =
    loadState === "ready" && response?.pagination.totalItems === 0 && isFiltering;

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
                  label: "Adicionar propriedade",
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
          onEdit={
            canUpdate
              ? (property) => router.push(`/properties/${property.id}/edit`)
              : undefined
          }
          onPress={(property) => router.push(`/properties/${property.id}`)}
          properties={response.items}
        />
        <Pagination
          {...response.pagination}
          itemLabel="propriedades"
          onPageChange={setPage}
        />
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={insets.bottom}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          subtitle="Gerencie todas as propriedades cadastradas."
          title="Propriedades"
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
              filtersVisible={filtersVisible}
              onChangeText={handleSearchChange}
              onFilterPress={() => setFiltersVisible((visible) => !visible)}
              placeholder="Buscar propriedade"
              value={search}
            />
            {filtersVisible ? (
              <FilterPanel
                fields={PROPERTY_FILTER_FIELDS}
                onApply={() => {
                  applyFilters(draftFilters);
                  setFiltersVisible(false);
                }}
                onChange={(key, value) =>
                  setDraftFilters((current) => ({ ...current, [key]: value }))
                }
                onClear={handleClearFilters}
                title="Filtrar propriedades"
                values={draftFilters}
              />
            ) : null}
            <FilterChips
              chips={buildFilterChips(appliedFilters)}
              onClear={handleClearFilters}
              onRemove={(key) => applyFilters({ ...appliedFilters, [key]: "" })}
            />
            {/* PROP 01.3: no estado vazio o botão fica dentro do cartão. */}
            {canCreate && !isEmpty ? (
              <Button
                iconLeft="plus"
                iconSize={16}
                label="Adicionar propriedade"
                onPress={() => router.push("/properties/new")}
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
  addButton: { borderRadius: 8 },
  addButtonText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
});
