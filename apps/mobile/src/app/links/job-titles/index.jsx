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
import StateCard from "@/components/ui/StateCard";
import { getJobTitleStatusPresentation } from "@/features/job-titles/job-title-presentation";
import LinkCard from "@/features/links/components/LinkCard";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import { countLabel, describeParent } from "@/features/links/link-messages";
import { canCreateJobTitle } from "@/features/links/link-permissions";
import { WITHOUT_ROLES_BADGE } from "@/features/links/link-presentation";
import { findPageOutOfRange } from "@/features/properties/property-list-filters";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { getJobTitleRoles } from "@/services/job-title-roles/job-title-roles-service";
import { getJobTitle, listJobTitles } from "@/services/job-titles/job-titles-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants } from "@/theme";

// Seis por página, como as demais listas de Estrutura Organizacional.
const PAGE_SIZE = 6;

const EMPTY_FILTERS = Object.freeze({ status: "" });

// PENDENTE na FEAT-ORG-008: os filtros da lista. A tela usa a "Situação"
// (`status`), como o catálogo de cargos.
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

function leave() {
  if (router.canGoBack()) router.back();
  else router.replace("/links");
}

/**
 * Nome do cargo superior de cada cargo da página. Os que não estão na página
 * são lidos um a um; a falha de um só omite a linha dele.
 */
async function readParentNames(jobTitles, context) {
  const names = Object.fromEntries(jobTitles.map((jobTitle) => [jobTitle.id, jobTitle.name]));
  const missing = [
    ...new Set(
      jobTitles
        .map((jobTitle) => jobTitle.parentJobTitleId)
        .filter((parentId) => parentId && !(parentId in names)),
    ),
  ];

  const entries = await Promise.all(
    missing.map((parentId) =>
      getJobTitle(parentId, context)
        .then((parent) => [parentId, parent.name])
        .catch(() => [parentId, undefined]),
    ),
  );

  return { ...names, ...Object.fromEntries(entries) };
}

/** Quantos perfis cada cargo da página tem; sem `users.roles.read`, nada. */
async function countRoles(jobTitles, context, canReadRoles) {
  if (!canReadRoles) return {};

  const entries = await Promise.all(
    jobTitles.map((jobTitle) =>
      getJobTitleRoles(jobTitle.id, context)
        .then((result) => [jobTitle.id, result.roles.length])
        .catch(() => [jobTitle.id, undefined]),
    ),
  );

  return Object.fromEntries(entries);
}

/**
 * Vínculos → Cargos: lista dos cargos, com busca e filtro (VINC 05.1 e estados
 * 05.1.1 a 05.1.5). Cada cartão mostra o cargo superior e a quantidade de
 * perfis, ou "Sem perfil". Tocar no cartão abre os perfis e o cargo superior.
 */
export default function LinkJobTitlesScreen() {
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
    sessionPermissions,
    serviceContext,
  } = useLinkPermissionsState();
  const { roles } = serviceContext;
  const canRead = permissions.includes(PERMISSIONS.JOB_TITLES_READ);
  const canReadRoles = permissions.includes(PERMISSIONS.ROLES_READ);
  // Só oferece o cadastro a quem consegue concluí-lo (D13 da SPEC-008).
  const canCreate = canCreateJobTitle(sessionPermissions);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_FILTERS);
  const [response, setResponse] = useState(null);
  const [details, setDetails] = useState({ parentNames: {}, roleCounts: {} });
  const [loadState, setLoadState] = useState("loading");

  // Recarrega a cada foco: ao voltar da seleção, o cargo superior e os perfis mudam.
  const loadList = useCallback(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    const context = { roles };
    setLoadState("loading");

    listJobTitles(
      {
        page,
        pageSize: PAGE_SIZE,
        search: debouncedSearch,
        status: appliedFilters.status || undefined,
      },
      context,
    )
      .then(async (nextResponse) => {
        if (!isMounted) return;

        // A página aberta deixou de existir: pede a última, que recarrega.
        const lastPage = findPageOutOfRange(nextResponse.pagination, page);
        if (lastPage !== null) {
          setPage(lastPage);
          return;
        }

        const [parentNames, roleCounts] = await Promise.all([
          readParentNames(nextResponse.items, context),
          countRoles(nextResponse.items, context, canReadRoles),
        ]);
        if (!isMounted) return;
        setDetails({ parentNames, roleCounts });
        setResponse(nextResponse);
        setLoadState("ready");
      })
      .catch((error) => {
        if (isMounted) setLoadState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [appliedFilters, canRead, canReadRoles, debouncedSearch, page, permissionsLoaded, roles]);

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
    applyFilters(EMPTY_FILTERS);
  }

  const isForbidden =
    (permissionsLoaded && !permissionsFailed && !canRead) || loadState === "forbidden";
  const isFiltering = Boolean(debouncedSearch) || Boolean(appliedFilters.status);
  const isEmpty =
    loadState === "ready" && response?.pagination.totalItems === 0 && !isFiltering;
  const isWithoutResults =
    loadState === "ready" && response?.pagination.totalItems === 0 && isFiltering;

  function cardOf(jobTitle) {
    const status = getJobTitleStatusPresentation(jobTitle.status);
    const rolesCount = details.roleCounts[jobTitle.id];
    const parentName = jobTitle.parentJobTitleId
      ? details.parentNames[jobTitle.parentJobTitleId]
      : null;
    const badges = [{ ...status, accessibilityLabel: `Situação: ${status.label}` }];
    if (rolesCount === 0) badges.push(WITHOUT_ROLES_BADGE);

    return (
      <LinkCard
        badges={badges}
        key={jobTitle.id}
        lines={[
          // Cargo superior que não foi possível ler: a linha fica de fora.
          jobTitle.parentJobTitleId && !parentName ? null : describeParent(parentName),
          rolesCount > 0 ? countLabel(rolesCount, "perfil", "perfis") : null,
        ]}
        onPress={() => router.push(`/links/job-titles/${jobTitle.id}`)}
        title={jobTitle.name}
      />
    );
  }

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError entity="os cargos" onRetry={permissionsFailed ? reloadPermissions : loadList} />
      );
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading entity="cargos" />;

    if (isEmpty) {
      return (
        <StateCard
          action={
            canCreate
              ? { label: "Adicionar cargo", onPress: () => router.push("/job-titles/new"), primary: true }
              : undefined
          }
          description="Cadastre o primeiro cargo para começar a organizar os vínculos."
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
        <View style={styles.list}>{response.items.map(cardOf)}</View>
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
          backAccessibilityLabel="Voltar"
          onBack={leave}
          subtitle="Escolha um cargo para ver e editar os perfis e o cargo superior."
          title="Cargos"
        />

        {isForbidden ? (
          <LinkNoAccess access="a visualização de cargos" />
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
                onClear={() => applyFilters(EMPTY_FILTERS)}
                title="Filtrar cargos"
                values={draftFilters}
              />
            ) : null}
            <FilterChips
              chips={buildChips(appliedFilters)}
              onClear={() => applyFilters(EMPTY_FILTERS)}
              onRemove={(key) => applyFilters({ ...appliedFilters, [key]: "" })}
            />
            {renderContent()}
          </>
        )}
      </KeyboardAwareScrollView>

      {/* Barra de ação fixa enquanto a lista rola (VINC 05.1; D9 da SPEC-008),
          como em `app/properties/index.jsx`. Não aparece no vazio, que traz o
          botão no cartão (seção 5.1), nem sem permissão de leitura. Abre o
          mesmo cadastro da tela de cargos, sem `origin` (FR-012). */}
      {canCreate && !isForbidden && !isEmpty ? (
        <View style={styles.actionBar}>
          <Button
            iconLeft="plus"
            iconSize={20}
            label="Adicionar cargo"
            onPress={() => router.push("/job-titles/new")}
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
  list: { gap: 16 },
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
