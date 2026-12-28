import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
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
import { getJobTitleStatusPresentation } from "@/features/job-titles/job-title-presentation";
import LinkCard, { LINK_CARD_VARIANTS } from "@/features/links/components/LinkCard";
import LinkList from "@/features/links/components/LinkList";
import {
  LIST_SORT_ORDERS,
  LinkListHeader,
  LinkLoadMore,
} from "@/features/links/components/LinkListControls";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import { countLabel, describeParent } from "@/features/links/link-messages";
import { canCreateJobTitle } from "@/features/links/link-permissions";
import { WITHOUT_ROLES_BADGE, listStatusBadge } from "@/features/links/link-presentation";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import useLoadMoreList from "@/features/links/use-load-more-list";
import { getJobTitleRoles } from "@/services/job-title-roles/job-title-roles-service";
import {
  JOB_TITLE_STATUS,
  getJobTitle,
  listJobTitles,
} from "@/services/job-titles/job-titles-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants } from "@/theme";

// Dez por vez, como o "Mostrar mais 10" do VINC 08.44 (D16 da SPEC-008).
const PAGE_SIZE = 10;
const JOB_TITLE_LABELS = ["cargo", "cargos"];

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
 * Vínculos → Cargos: lista dos cargos, com busca e filtro (VINC 08.44 a
 * 08.49). Cada cartão mostra o cargo superior e a quantidade de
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
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_FILTERS);
  const [sortOrder, setSortOrder] = useState(LIST_SORT_ORDERS.ASC);

  // Cada página traz junto, por cargo, o nome do cargo superior e a
  // quantidade de perfis.
  const fetchPage = useCallback(
    async (page) => {
      const context = { roles };
      const response = await listJobTitles(
        {
          page,
          pageSize: PAGE_SIZE,
          search: debouncedSearch,
          status: appliedFilters.status || undefined,
          sortOrder,
        },
        context,
      );
      const [parentNames, roleCounts] = await Promise.all([
        readParentNames(response.items, context),
        countRoles(response.items, context, canReadRoles),
      ]);
      const details = Object.fromEntries(
        response.items.map((jobTitle) => [
          jobTitle.id,
          {
            parentName: jobTitle.parentJobTitleId ? parentNames[jobTitle.parentJobTitleId] : null,
            rolesCount: roleCounts[jobTitle.id],
          },
        ]),
      );
      return { ...response, details };
    },
    [appliedFilters, canReadRoles, debouncedSearch, roles, sortOrder],
  );
  const list = useLoadMoreList({
    enabled: permissionsLoaded && canRead,
    pageSize: PAGE_SIZE,
    queryKey: JSON.stringify({ search: debouncedSearch, filters: appliedFilters, sortOrder }),
    fetchPage,
  });
  const { loadState } = list;

  // Recarrega a cada foco: ao voltar da seleção, o cargo superior e os perfis mudam.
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
    applyFilters(EMPTY_FILTERS);
  }

  const isForbidden =
    (permissionsLoaded && !permissionsFailed && !canRead) || loadState === "forbidden";
  const isFiltering = Boolean(debouncedSearch) || Boolean(appliedFilters.status);
  const isEmpty = loadState === "ready" && list.totalItems === 0 && !isFiltering;
  const isWithoutResults = loadState === "ready" && list.totalItems === 0 && isFiltering;
  const hasList = loadState === "ready" && list.totalItems > 0;

  function cardOf(jobTitle) {
    const status = getJobTitleStatusPresentation(jobTitle.status);
    const { rolesCount, parentName = null } = list.details[jobTitle.id] ?? {};
    const badges = [listStatusBadge(status, jobTitle.status === JOB_TITLE_STATUS.ACTIVE)];
    if (rolesCount === 0) badges.push(WITHOUT_ROLES_BADGE);

    return (
      // VINC 08.44: cargo superior sob o nome, "N perfis" embaixo e a situação ao
      // lado do nome. "Sem perfil" fica no lugar da quantidade.
      <LinkCard
        badges={badges}
        icon="user"
        key={jobTitle.id}
        lines={[
          // Cargo superior que não foi possível ler: a linha fica de fora.
          jobTitle.parentJobTitleId && !parentName ? null : describeParent(parentName),
        ]}
        meta={rolesCount > 0 ? countLabel(rolesCount, "perfil", "perfis") : undefined}
        onPress={() => router.push(`/links/job-titles/${jobTitle.id}`)}
        title={jobTitle.name}
        variant={LINK_CARD_VARIANTS.ROW}
      />
    );
  }

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError entity="os cargos" onRetry={permissionsFailed ? reloadPermissions : list.reload} />
      );
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading entity="cargos" />;

    if (isEmpty) {
      return (
        <StateCard
          description="Cadastre um cargo para definir a árvore de cargos."
          icon="user"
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
              ? `Não encontramos cargos com “${debouncedSearch}”.`
              : "Não encontramos cargos com esses filtros. Revise a busca ou limpe os filtros."
          }
          icon="search"
          title="Nenhum cargo encontrado"
        />
      );
    }

    return (
      <>
        <LinkList>{list.items.map(cardOf)}</LinkList>
        <LinkLoadMore
          entity="os cargos"
          failed={list.loadMoreFailed}
          hasMore={list.hasMore}
          itemLabels={JOB_TITLE_LABELS}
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
          subtitle="Escolha um cargo para definir o cargo superior."
          title="Cargos"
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
              placeholder="Buscar cargo"
              value={search}
              variant={SEARCH_FILTER_VARIANTS.PILL}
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
            {/* VINC 08.44: o total e a ordem ficam acima da lista. */}
            {hasList && !filtersVisible ? (
              <LinkListHeader
                itemLabels={JOB_TITLE_LABELS}
                onToggleSort={toggleSort}
                sortOrder={sortOrder}
                total={list.totalItems}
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

      {/* Barra de ação fixa enquanto a lista rola (VINC 08.44; D9 da SPEC-008),
          como em `app/properties/index.jsx`. Aparece também ao carregar, no
          vazio, sem resultados e com erro (VINC 08.45 a 08.48; FR-009), e não
          aparece sem permissão de leitura (08.49). Abre o mesmo cadastro da
          tela de cargos, sem `origin` (FR-012). */}
      {canCreate && !isForbidden ? (
        <View style={styles.actionBar}>
          <Button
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
    // VINC 08.44: 24 até o "Voltar", contando os 13 da área de toque dele.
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
