import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import Loading from "@/components/ui/Loading";
import Pagination from "@/components/ui/Pagination";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchFilterBar from "@/components/ui/SearchFilterBar";
import SkeletonList from "@/components/ui/SkeletonList";
import UserCard from "@/features/users/components/UserCard";
import UserFilterPanel from "@/features/users/components/UserFilterPanel";
import useServiceContext from "@/features/users/useServiceContext";
import {
  EMPTY_USER_FILTERS,
  isListNarrowed,
  toServiceFilters,
} from "@/features/users/user-list-model";
import useHardwareBack from "@/hooks/useHardwareBack";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getUserFilterOptions, listUsers } from "@/services/users/users-service";
import { colors, fontVariants, typography } from "@/theme";

const LOAD_STATE = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
  FORBIDDEN: "forbidden",
});

export default function UsersScreen() {
  const insets = useSafeAreaInsets();
  const context = useServiceContext();
  const { permissions, isLoading: isLoadingPermissions } = usePermissionsState();
  const canRead = permissions.includes(PERMISSIONS.USERS_READ);
  const canInvite = permissions.includes(PERMISSIONS.USERS_INVITATIONS_CREATE);

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_USER_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState({});
  const [dateError, setDateError] = useState("");
  const [filterOptions, setFilterOptions] = useState(null);
  const [response, setResponse] = useState(null);
  const [loadState, setLoadState] = useState(LOAD_STATE.LOADING);

  const load = useCallback(() => {
    if (!canRead) return undefined;

    let isMounted = true;
    setLoadState(LOAD_STATE.LOADING);

    listUsers({ page, search, filters: appliedFilters }, context)
      .then((nextResponse) => {
        if (!isMounted) return;
        setResponse(nextResponse);
        setLoadState(LOAD_STATE.READY);
      })
      .catch((error) => {
        if (!isMounted) return;
        setLoadState(error?.code === "FORBIDDEN" ? LOAD_STATE.FORBIDDEN : LOAD_STATE.ERROR);
      });

    return () => {
      isMounted = false;
    };
  }, [appliedFilters, canRead, context, page, search]);

  // Recarrega a cada foco: ao voltar de uma inativação ou de um convite a
  // lista precisa refletir o que mudou.
  useFocusEffect(load);

  useEffect(() => {
    if (!canRead) return undefined;

    let isMounted = true;
    getUserFilterOptions()
      .then((options) => {
        if (isMounted) setFilterOptions(options);
      })
      .catch(() => {});

    return () => {
      isMounted = false;
    };
  }, [canRead]);

  const handleHardwareBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/home");
    return true;
  }, []);

  useHardwareBack(handleHardwareBack);

  function handleSearchChange(value) {
    setSearch(value);
    setPage(1);
  }

  function handleFilterChange(key, value) {
    setDraftFilters((current) => ({ ...current, [key]: value }));
    if (key === "createdFrom" || key === "createdTo") setDateError("");
  }

  function clearAll() {
    setSearch("");
    setDraftFilters(EMPTY_USER_FILTERS);
    setAppliedFilters({});
    setDateError("");
    setPage(1);
  }

  function handleApplyFilters() {
    const { filters, error } = toServiceFilters(draftFilters);

    if (error) {
      setDateError(error);
      return;
    }

    setAppliedFilters(filters);
    setPage(1);
  }

  function openInvite() {
    router.push("/users/invite");
  }

  const header = (
    <ScreenHeader
      subtitle={
        canRead || isLoadingPermissions
          ? "Consulte, pesquise e gerencie os usuários da rede."
          : "Gerencie os usuários da rede."
      }
      title="Usuários"
    />
  );

  if (isLoadingPermissions) {
    return (
      <View style={styles.screen}>
        <View style={styles.content}>
          {header}
          <View style={styles.centered}>
            <Loading accessibilityLabel="Carregando usuários" />
          </View>
        </View>
      </View>
    );
  }

  if (!canRead || loadState === LOAD_STATE.FORBIDDEN) {
    return (
      <View style={styles.screen}>
        <View style={styles.content}>
          <ScreenHeader subtitle="Gerencie os usuários da rede." title="Usuários" />
          <EmptyState
            action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
            description="Fale com um administrador para liberar a visualização de usuários."
            iconName="lock"
            title="Você não tem acesso a esta área"
          />
        </View>
      </View>
    );
  }

  const items = response?.items ?? [];
  const isNarrowed = isListNarrowed(search, appliedFilters);
  const trimmedSearch = search.trim();

  function renderResults() {
    if (loadState === LOAD_STATE.LOADING) {
      return <SkeletonList count={4} label="Carregando usuários…" />;
    }

    if (loadState === LOAD_STATE.ERROR) {
      return (
        <EmptyState
          action={{
            buttonStyle: BUTTON_STYLES.OUTLINE,
            label: "Tentar novamente",
            onPress: load,
          }}
          alert
          description="Verifique sua conexão e tente novamente."
          iconName="offline"
          title="Não foi possível carregar os usuários"
        />
      );
    }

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
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={insets.bottom}
        showsVerticalScrollIndicator={false}
      >
        {header}
        <SearchFilterBar
          filtersVisible={filtersVisible}
          onChangeText={handleSearchChange}
          onFilterPress={() => setFiltersVisible((visible) => !visible)}
          placeholder="Buscar usuário"
          value={search}
        />
        {filtersVisible ? (
          <UserFilterPanel
            dateError={dateError}
            onApply={handleApplyFilters}
            onChange={handleFilterChange}
            onClear={clearAll}
            options={filterOptions}
            values={draftFilters}
          />
        ) : null}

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
          {loadState === LOAD_STATE.READY && items.length > 0 ? (
            <Text style={styles.count}>
              {items.length} exibido{items.length === 1 ? "" : "s"}
            </Text>
          ) : null}
        </View>

        {renderResults()}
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
