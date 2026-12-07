import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import FilterChips from "@/components/ui/FilterChips";
import FilterPanel from "@/components/ui/FilterPanel";
import PageHeading from "@/components/ui/PageHeading";
import Pagination from "@/components/ui/Pagination";
import SearchFilterBar from "@/components/ui/SearchFilterBar";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import JobTitleCard from "@/features/job-titles/components/JobTitleCard";
import { findPageOutOfRange } from "@/features/properties/property-list-filters";
import useAuth from "@/hooks/useAuth";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { listJobTitles } from "@/services/job-titles/job-titles-service";
import {
  JOB_TITLE_FORM_PERMISSIONS,
  PERMISSIONS,
} from "@/services/permissions/permissions-service";
import { colors, fontVariants } from "@/theme";

// Seis por página, como as demais listas de Estrutura Organizacional.
const PAGE_SIZE = 6;

const EMPTY_FILTERS = Object.freeze({ status: "" });

// "Situação" é o `status` de `listJobTitles` (RN-ORG-168): "Ativas", o padrão,
// omite `status`, e não há "Todas" (seção 4.1, TASK-ORG-027). PENDENTE na
// especificação (seção 7.1): o filtro "Setor" do frame não existe no contrato,
// que tem `sectorType`, sem base definida até a TASK-ORG-017.
const STATUS_FIELD = Object.freeze({
  key: "status",
  label: "Situação",
  placeholder: "Ativas",
  options: [
    { label: "Ativas", value: "" },
    { label: "Inativas", value: "inactive" },
  ],
});

function buildChips(filters) {
  if (!filters.status) return [];

  const option = STATUS_FIELD.options.find((item) => item.value === filters.status);
  return [{ key: "status", label: `Situação: ${option?.label ?? filters.status}` }];
}

/**
 * Catálogo de cargos (TASK-ORG-013; CARG 01 a 01.9). Paginado e ordenado por
 * nome, com busca por trecho do nome (ADR-020).
 *
 * Estados (seção 4.1 da especificação de UX/UI): carregando, preenchido,
 * vazio, nenhum resultado, erro de carregamento e sem permissão. Os
 * indicadores do CARG 01 ficam de fora: o contrato não tem as contagens.
 */
export default function JobTitlesScreen() {
  const { user } = useAuth();
  const roles = user?.roles;
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useUserPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.JOB_TITLES_READ);
  // Só oferece o cadastro a quem consegue concluí-lo: as mesmas permissões do
  // formulário (SPEC-020, pesquisa D11).
  const canCreate = JOB_TITLE_FORM_PERMISSIONS.every((permission) =>
    permissions.includes(permission),
  );
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_FILTERS);
  const [response, setResponse] = useState(null);
  const [loadState, setLoadState] = useState("loading");

  // Recarrega a cada foco: ao voltar do cadastro, a lista mostra o novo.
  // "Tentar novamente" chama o mesmo carregamento.
  const loadList = useCallback(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    setLoadState("loading");

    listJobTitles(
      {
        page,
        pageSize: PAGE_SIZE,
        search: debouncedSearch,
        status: appliedFilters.status || undefined,
      },
      { roles },
    )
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
  }, [appliedFilters, canRead, debouncedSearch, page, permissionsLoaded, roles]);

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
    applyFilters(EMPTY_FILTERS);
  }

  // "Limpar busca" limpa a busca e os filtros (seção 4.1 da especificação).
  function handleClearSearch() {
    setSearch("");
    applyFilters(EMPTY_FILTERS);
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
  const isFiltering = Boolean(debouncedSearch) || Boolean(appliedFilters.status);
  const isEmpty =
    loadState === "ready" && response?.pagination.totalItems === 0 && !isFiltering;
  const isWithoutResults =
    loadState === "ready" && response?.pagination.totalItems === 0 && isFiltering;

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <StateCard
          action={{
            label: "Tentar novamente",
            onPress: permissionsFailed ? reloadPermissions : loadList,
          }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar os cargos"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (!permissionsLoaded || loadState === "loading") {
      return <SkeletonList label="Carregando cargos…" />;
    }

    if (isEmpty) {
      return (
        <StateCard
          action={
            canCreate
              ? {
                  label: "Adicionar cargo",
                  onPress: () => router.push("/job-titles/new"),
                  primary: true,
                }
              : undefined
          }
          description="Cadastre o primeiro cargo para os setores poderem escolhê-lo."
          icon="sector"
          title="Nenhum cargo cadastrado ainda"
        />
      );
    }

    if (isWithoutResults) {
      return (
        <StateCard
          action={{ label: "Limpar busca", onPress: handleClearSearch }}
          description={
            debouncedSearch
              ? `Não encontramos cargos para “${debouncedSearch}”. Revise a busca ou limpe os filtros.`
              : "Não encontramos cargos com esses filtros. Revise a busca ou limpe os filtros."
          }
          icon="search-minus"
          title="Nenhum cargo encontrado"
        />
      );
    }

    return (
      <>
        <View style={styles.list}>
          {response.items.map((jobTitle) => (
            <JobTitleCard
              jobTitle={jobTitle}
              key={jobTitle.id}
              onPress={() => router.push(`/job-titles/${jobTitle.id}`)}
            />
          ))}
        </View>
        <Pagination {...response.pagination} itemLabel="cargos" onPageChange={setPage} />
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
          subtitle="Consulte e mantenha o catálogo de cargos da rede."
          title="Cargos"
        />

        {isForbidden ? (
          // CARG 01.6: sem a permissão de leitura, nem busca nem filtros.
          <StateCard
            action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
            description="Fale com um administrador para liberar a visualização de cargos."
            icon="lock"
            title="Você não tem acesso a esta área"
          />
        ) : (
          <>
            <SearchFilterBar
              filtersVisible={filtersVisible}
              onChangeText={handleSearchChange}
              onFilterPress={() => setFiltersVisible((visible) => !visible)}
              placeholder="Buscar cargo"
              value={search}
            />
            {filtersVisible ? (
              <FilterPanel
                fields={[STATUS_FIELD]}
                onApply={() => {
                  applyFilters(draftFilters);
                  setFiltersVisible(false);
                }}
                onChange={(key, value) =>
                  setDraftFilters((current) => ({ ...current, [key]: value }))
                }
                onClear={handleClearFilters}
                title="Filtrar cargos"
                values={draftFilters}
              />
            ) : null}
            <FilterChips
              chips={buildChips(appliedFilters)}
              onClear={handleClearFilters}
              onRemove={(key) => applyFilters({ ...appliedFilters, [key]: "" })}
            />
            {/* CARG 01.3: no estado vazio o botão fica dentro do cartão. */}
            {canCreate && !isEmpty ? (
              <Button
                iconLeft="plus"
                iconSize={16}
                label="Adicionar cargo"
                onPress={() => router.push("/job-titles/new")}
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
