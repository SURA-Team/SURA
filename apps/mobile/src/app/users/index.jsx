import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import FilterChips from "@/components/ui/FilterChips";
import Loading from "@/components/ui/Loading";
import Pagination from "@/components/ui/Pagination";
import SearchFilterBar from "@/components/ui/SearchFilterBar";
import SkeletonList from "@/components/ui/SkeletonList";
import { LoadErrorState, NoAccessState } from "@/features/users/components/LoadStates";
import UserCard from "@/features/users/components/UserCard";
import UserFilterPanel from "@/features/users/components/UserFilterPanel";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import useServiceContext from "@/features/users/useServiceContext";
import {
  buildUserFilterChips,
  EMPTY_USER_FILTERS,
  isListNarrowed,
  removeUserFilter,
  toServiceFilters,
  userFiltersFromRouteParams,
} from "@/features/users/user-list-model";
import useBackTo from "@/hooks/useBackTo";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useServiceLoad from "@/hooks/useServiceLoad";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getUserFilterOptions, listUsers } from "@/services/users/users-service";
import { colors, fontVariants, typography } from "@/theme";

const TITLE = "Usuários";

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

  // Filtros vindos da rota, como o "Ver colaboradores" de Vínculos (SPEC-008),
  // aplicados só ao abrir.
  const params = useLocalSearchParams();
  const [routeDraft] = useState(() => userFiltersFromRouteParams(params));

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  // A busca só vai ao serviço quando a pessoa para de digitar.
  const debouncedSearch = useDebouncedValue(search);
  const [filtersVisible, setFiltersVisible] = useState(false);
  // As opções do filtro só são buscadas quando o painel é aberto.
  // Com filtro vindo da rota, as opções são buscadas para os chips mostrarem os nomes.
  const hasRouteFilter = Object.keys(toServiceFilters(routeDraft).filters ?? {}).length > 0;
  const [filtersRequested, setFiltersRequested] = useState(hasRouteFilter);
  const [draftFilters, setDraftFilters] = useState(routeDraft);
  const [appliedFilters, setAppliedFilters] = useState(() => toServiceFilters(routeDraft).filters ?? {});
  // O rascunho que foi aplicado: é dele que saem os chips.
  const [appliedDraft, setAppliedDraft] = useState(routeDraft);
  const [dateError, setDateError] = useState("");

  // Recarrega a cada foco: ao voltar de uma inativação ou de um convite a
  // lista precisa refletir o que mudou.
  const { data: response, error, isLoading, reload } = useServiceLoad(
    useCallback(
      () => listUsers({ page, search: debouncedSearch, filters: appliedFilters }, context),
      [appliedFilters, context, debouncedSearch, page],
    ),
    { enabled: canRead, onFocus: true },
  );
  const { data: filterOptions } = useServiceLoad(getUserFilterOptions, {
    enabled: canRead && filtersRequested,
  });

  useBackTo("/home");

  function handleSearchChange(value) {
    setSearch(value);
    setPage(1);
  }

  function toggleFilters() {
    setFiltersVisible((visible) => !visible);
    setFiltersRequested(true);
  }

  function handleFilterChange(key, value) {
    setDraftFilters((current) => ({ ...current, [key]: value }));
    if (key === "createdFrom" || key === "createdTo") setDateError("");
  }

  function applyDraft(draft) {
    setDraftFilters(draft);
    setAppliedDraft(draft);
    setAppliedFilters(toServiceFilters(draft).filters);
    setDateError("");
    setPage(1);
  }

  function clearFilters() {
    applyDraft(EMPTY_USER_FILTERS);
  }

  function clearAll() {
    setSearch("");
    clearFilters();
  }

  function handleApplyFilters() {
    const { error: filterError } = toServiceFilters(draftFilters);

    if (filterError) {
      setDateError(filterError);
      return;
    }

    applyDraft(draftFilters);
    setFiltersVisible(false);
  }

  function openInvite() {
    router.push("/users/invite");
  }

  if (isLoadingPermissions) {
    return (
      <UsersScreenFrame subtitle="Consulte, pesquise e gerencie os usuários da rede." title={TITLE}>
        <View style={styles.centered}>
          <Loading accessibilityLabel="Carregando usuários" />
        </View>
      </UsersScreenFrame>
    );
  }

  // A consulta das permissões que falhou é erro, e não falta de acesso
  // (SPEC-020, FR-022).
  if (permissionsFailed) {
    return (
      <UsersScreenFrame subtitle="Gerencie os usuários da rede." title={TITLE}>
        <LoadErrorState onRetry={reloadPermissions} title="Não foi possível carregar os usuários" />
      </UsersScreenFrame>
    );
  }

  if (!canRead || error?.code === "FORBIDDEN") {
    return (
      <UsersScreenFrame subtitle="Gerencie os usuários da rede." title={TITLE}>
        <NoAccessState
          description="Fale com um administrador para liberar a visualização de usuários."
          title="Você não tem acesso a esta área"
        />
      </UsersScreenFrame>
    );
  }

  const items = response?.items ?? [];
  const isNarrowed = isListNarrowed(debouncedSearch, appliedFilters);
  const trimmedSearch = debouncedSearch.trim();

  function renderResults() {
    if (isLoading) return <SkeletonList count={4} label="Carregando usuários…" />;

    if (error) return <LoadErrorState onRetry={reload} title="Não foi possível carregar os usuários" />;

    if (items.length === 0 && isNarrowed) {
      return (
        <EmptyState
          action={{ buttonStyle: BUTTON_STYLES.OUTLINE, label: "Limpar busca", onPress: clearAll }}
          description={
            trimmedSearch
              ? `Não encontramos usuários para “${trimmedSearch}”. Revise a busca ou limpe os filtros.`
              : "Não encontramos usuários para os filtros aplicados. Revise a busca ou limpe os filtros."
          }
          iconName="search"
          title="Nenhum usuário encontrado"
        />
      );
    }

    if (items.length === 0) {
      return (
        <EmptyState
          action={
            canInvite
              ? { iconLeft: "plus", label: "Convidar colaborador", onPress: openInvite }
              : undefined
          }
          description="Convide o primeiro colaborador para liberar o acesso à rede."
          iconName="structure"
          title="Nenhum usuário ainda"
        />
      );
    }

    return (
      <>
        <View style={styles.list}>
          {items.map((user) => (
            <UserCard key={user.id} onPress={() => router.push(`/users/${user.id}`)} user={user} />
          ))}
        </View>
        <Pagination {...response.pagination} itemLabel="usuários" onPageChange={setPage} />
      </>
    );
  }

  return (
    <UsersScreenFrame
      keyboardAware
      subtitle="Consulte, pesquise e gerencie os usuários da rede."
      title={TITLE}
    >
      <SearchFilterBar
        filtersVisible={filtersVisible}
        onChangeText={handleSearchChange}
        onFilterPress={toggleFilters}
        placeholder="Buscar usuário"
        value={search}
      />
      {filtersVisible ? (
        <UserFilterPanel
          dateError={dateError}
          onApply={handleApplyFilters}
          onChange={handleFilterChange}
          onClear={clearAll}
          options={filterOptions ?? null}
          values={draftFilters}
        />
      ) : null}
      <FilterChips
        chips={buildUserFilterChips(appliedDraft, filterOptions)}
        onClear={clearFilters}
        onRemove={(key) => applyDraft(removeUserFilter(appliedDraft, key))}
      />

      {/* Convidar é de quem tem `users.invitations.create`; o servidor
          recusa por último. */}
      {canInvite ? (
        <View style={styles.inviteActions}>
          <Button
            iconLeft="plus"
            label="Convidar colaborador"
            onPress={openInvite}
            size={BUTTON_SIZES.LARGE}
            style={styles.inviteButton}
          />
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            iconLeft="clock-outline"
            iconSize={18}
            label="Convites pendentes"
            onPress={() => router.push("/users/invitations")}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.inviteButton}
          />
        </View>
      ) : null}

      <View style={styles.listHeader}>
        <Text style={styles.sectionTitle}>Usuários cadastrados</Text>
        {!isLoading && !error && items.length > 0 ? (
          <Text style={styles.count}>
            {items.length} exibido{items.length === 1 ? "" : "s"}
          </Text>
        ) : null}
      </View>

      {renderResults()}
    </UsersScreenFrame>
  );
}

const styles = StyleSheet.create({
  centered: { minHeight: 260, alignItems: "center", justifyContent: "center" },
  inviteActions: { gap: 10 },
  inviteButton: { borderRadius: 12 },
  listHeader: {
    marginTop: 4,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  sectionTitle: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.primary,
  },
  count: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  list: { gap: 12 },
});
