import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useMemo, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_APPEARANCES, ALERT_TONES } from "@/components/ui/InlineAlert";
import {
  UserListEmptyState,
  UserListErrorState,
  UserListNoAccessState,
  UserListNoResultsState,
  UserListSkeleton,
} from "@/features/users/components/LoadStates";
import UserActionButton from "@/features/users/components/UserActionButton";
import UserAppliedFilters from "@/features/users/components/UserAppliedFilters";
import UserCard from "@/features/users/components/UserCard";
import UserFilterPanel from "@/features/users/components/UserFilterPanel";
import UserListCard from "@/features/users/components/UserListCard";
import UserSearchBar from "@/features/users/components/UserSearchBar";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import { getOptionsState } from "@/features/users/structure-options-state";
import useServiceContext from "@/features/users/useServiceContext";
import useUserList, { LOAD_MORE_STATUS } from "@/features/users/useUserList";
import {
  DEFAULT_USER_SORT,
  EMPTY_USER_FILTERS,
  buildUserFilterChips,
  describeSort,
  formatFiltersButtonLabel,
  formatSortFieldLabel,
  initialUserFilters,
  isListNarrowed,
  isSortReversed,
  removeUserFilter,
  toServiceFilters,
  toggleSortField,
  toggleSortOrder,
} from "@/features/users/user-list-model";
import {
  formatLoadMoreLabel,
  formatLoadedUsers,
  formatUserTotal,
} from "@/features/users/user-list-pages";
import useBackTo from "@/hooks/useBackTo";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useServiceLoad from "@/hooks/useServiceLoad";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getUserFilterOptions, listUsers } from "@/services/users/users-service";
import { colors, fontVariants } from "@/theme";

const HEADING = {
  title: "Usuários",
  subtitle: "Veja, busque e gerencie os usuários da rede.",
  revised: true,
};

const isEmptySearch = (value) => value === "";

function openInvite() {
  router.push("/users/invite");
}

/**
 * Critério, "Nome" ou "Data", e a seta da direção (DOC-056; SPEC-015, D8): "⌄" na
 * ordem inicial do critério, como no USR 15.09, e "⌃" na inversa.
 */
function SortControl({ sort, onChange }) {
  return (
    <View style={styles.sort}>
      <Pressable
        accessibilityHint="Troca o critério entre nome e data"
        accessibilityLabel={`Ordenar por ${formatSortFieldLabel(sort).toLowerCase()}`}
        accessibilityRole="button"
        hitSlop={{ top: 12, bottom: 12, left: 12 }}
        onPress={() => onChange(toggleSortField)}
        style={({ pressed }) => pressed && styles.pressed}
      >
        <Text style={styles.sortText}>{formatSortFieldLabel(sort)}</Text>
      </Pressable>
      <Pressable
        accessibilityHint="Inverte a ordem da lista"
        accessibilityLabel={`Ordem: ${describeSort(sort)}`}
        accessibilityRole="button"
        hitSlop={{ top: 14, bottom: 14, right: 16 }}
        onPress={() => onChange(toggleSortOrder)}
        style={({ pressed }) => [styles.sortArrow, pressed && styles.pressed]}
      >
        <Icon
          color={colors.brand.primary}
          name={isSortReversed(sort) ? "chevron-up" : "chevron-down"}
          size={16}
        />
      </Pressable>
    </View>
  );
}

/** Lista de usuários (SPEC-015, história 1; USR 15.01 a 15.16). */
export default function UsersScreen() {
  const context = useServiceContext();
  const {
    permissions,
    isLoading: isLoadingPermissions,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = usePermissionsState();
  const canRead = permissions.includes(PERMISSIONS.USERS_READ);
  const canInvite = permissions.includes(PERMISSIONS.USERS_INVITATIONS_CREATE);
  // Sem ela, o servidor busca só pelo nome (ADR-055, item 5; DEC-105 q2).
  const canSearchByEmail = permissions.includes(PERMISSIONS.USERS_PERSONAL_DATA_READ);

  // "Ver colaboradores" da propriedade ou do cargo abre a lista com
  // `propertyId` ou `jobTitleId` na rota.
  const params = useLocalSearchParams();
  const [initialFilters] = useState(() => initialUserFilters(params));
  const [search, setSearch] = useState("");
  // A busca só vai ao serviço quando a pessoa para de digitar; a vazia vale na
  // hora.
  const debouncedSearch = useDebouncedValue(search.trim(), undefined, {
    isImmediate: isEmptySearch,
  });
  const [appliedFilters, setAppliedFilters] = useState(initialFilters);
  const serviceFilters = useMemo(() => toServiceFilters(appliedFilters).filters, [appliedFilters]);
  const [sort, setSort] = useState(DEFAULT_USER_SORT);
  const [filtersVisible, setFiltersVisible] = useState(false);
  // As opções só são buscadas quando o painel é aberto, ou quando a lista já abre
  // filtrada, para o chip mostrar o nome.
  const [optionsRequested, setOptionsRequested] = useState(initialFilters !== EMPTY_USER_FILTERS);

  const list = useUserList(
    { search: debouncedSearch, filters: serviceFilters, sort },
    context,
    canRead,
  );
  const {
    data: filterOptions,
    error: optionsError,
    isLoading: isLoadingOptions,
    reload: reloadOptions,
  } = useServiceLoad(
    useCallback(() => getUserFilterOptions(context), [context]),
    { enabled: canRead && optionsRequested },
  );
  const optionsState = getOptionsState({
    data: filterOptions,
    error: optionsError,
    isLoading: isLoadingOptions,
  });

  // Total que a lista terá com os filtros do painel, somados à busca atual.
  const countUsers = useCallback(
    async (filters) => {
      const { pagination } = await listUsers(
        { page: 1, pageSize: 1, search: debouncedSearch, filters },
        context,
      );
      return pagination.totalItems;
    },
    [context, debouncedSearch],
  );

  useBackTo("/home");

  function openFilters() {
    setOptionsRequested(true);
    // Opções que falharam são pedidas de novo a cada abertura do painel.
    if (optionsError) reloadOptions();
    setFiltersVisible(true);
  }

  function applyFilters(filters) {
    setAppliedFilters(filters);
    setFiltersVisible(false);
  }

  // "Limpar busca" do nenhum resultado: a busca e os filtros.
  function clearAll() {
    setSearch("");
    setAppliedFilters(EMPTY_USER_FILTERS);
  }

  if (isLoadingPermissions) {
    return (
      <UsersScreenFrame {...HEADING}>
        <UserListSkeleton />
      </UsersScreenFrame>
    );
  }

  // A consulta das permissões que falhou é erro, e não falta de acesso
  // (SPEC-020, FR-022).
  if (permissionsFailed) {
    return (
      <UsersScreenFrame {...HEADING}>
        <UserListErrorState onRetry={reloadPermissions} />
      </UsersScreenFrame>
    );
  }

  if (!canRead || list.error?.code === "FORBIDDEN") {
    return (
      <UsersScreenFrame {...HEADING}>
        <UserListNoAccessState />
      </UsersScreenFrame>
    );
  }

  function renderResults() {
    if (list.isLoading) return <UserListSkeleton />;

    if (list.error) return <UserListErrorState error={list.error} onRetry={list.retry} />;

    if (list.items.length === 0) {
      return isListNarrowed(debouncedSearch, serviceFilters) ? (
        <UserListNoResultsState
          onClear={clearAll}
          search={debouncedSearch}
        />
      ) : (
        <UserListEmptyState onInvite={canInvite ? openInvite : undefined} />
      );
    }

    const isLoadingMore = list.moreStatus === LOAD_MORE_STATUS.LOADING;

    return (
      <>
        <View style={styles.listHeader}>
          <Text style={styles.total}>{formatUserTotal(list.totalItems)}</Text>
          <SortControl onChange={setSort} sort={sort} />
        </View>
        <UserListCard>
          {list.items.map((user) => (
            <UserCard
              key={user.id}
              onPress={() => router.push(`/users/${encodeURIComponent(user.id)}`)}
              user={user}
            />
          ))}
        </UserListCard>
        <View style={styles.more}>
          <Text accessibilityLiveRegion="polite" style={styles.loadedSummary}>
            {formatLoadedUsers(list.items.length, list.totalItems)}
          </Text>
          {list.hasMore ? (
            <UserActionButton
              busy={isLoadingMore}
              label={
                isLoadingMore ? "Carregando…" : formatLoadMoreLabel(list.loadedPages, list.totalItems)
              }
              onPress={list.loadMore}
            />
          ) : null}
          {list.moreStatus === LOAD_MORE_STATUS.FAILED ? (
            <InlineAlert
              action={{ label: "Tentar novamente", onPress: list.loadMore }}
              appearance={ALERT_APPEARANCES.USERS}
              title="Não foi possível carregar mais itens."
              tone={ALERT_TONES.DANGER}
            />
          ) : null}
        </View>
      </>
    );
  }

  const chips = buildUserFilterChips(appliedFilters, filterOptions);

  return (
    <UsersScreenFrame
      {...HEADING}
      // Convidar é de quem tem `users.invitations.create`; o servidor recusa por
      // último.
      footer={
        canInvite ? (
          <UserActionButton label="Convidar colaborador" onPress={openInvite} primary />
        ) : null
      }
      keyboardAware
      overlays={
        <UserFilterPanel
          applied={appliedFilters}
          countUsers={countUsers}
          onApply={applyFilters}
          onClose={() => setFiltersVisible(false)}
          onRetryOptions={reloadOptions}
          options={filterOptions}
          optionsState={optionsState}
          visible={filtersVisible}
        />
      }
    >
      <UserSearchBar
        filtersLabel={formatFiltersButtonLabel(appliedFilters)}
        hasFilters={chips.length > 0}
        onChangeText={setSearch}
        onClear={() => setSearch("")}
        onFilterPress={openFilters}
        placeholder={canSearchByEmail ? "Buscar por nome ou e-mail" : "Buscar por nome"}
        value={search}
      />
      {canInvite ? (
        <UserActionButton
          label="Convites pendentes"
          onPress={() => router.push("/users/invitations")}
        />
      ) : null}
      <UserAppliedFilters
        chips={chips}
        onClear={() => setAppliedFilters(EMPTY_USER_FILTERS)}
        onRemove={(key) => setAppliedFilters(removeUserFilter(appliedFilters, key))}
      />
      {renderResults()}
    </UsersScreenFrame>
  );
}

const styles = StyleSheet.create({
  listHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  total: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  sort: { flexDirection: "row", alignItems: "center" },
  sortText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  sortArrow: { paddingLeft: 4 },
  pressed: { opacity: 0.72 },
  more: { gap: 10 },
  loadedSummary: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
});
