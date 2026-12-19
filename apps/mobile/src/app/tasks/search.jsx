import { router } from "expo-router";
import { useCallback, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareFlatList from "@/components/layout/KeyboardAwareFlatList";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import SearchField from "@/components/ui/SearchField";
import SegmentedControl, { SEGMENTED_CONTROL_APPEARANCES } from "@/components/ui/SegmentedControl";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { ListLoadingCaption, OfflineBanner } from "@/features/chat/components/ChatParts";
import AssigneeFilterPicker from "@/features/tasks/components/AssigneeFilterPicker";
import { TaskFailureNotice } from "@/features/tasks/components/TaskGroupList";
import TaskNote from "@/features/tasks/components/TaskNote";
import TaskSearchFilters, {
  draftOfFilters,
} from "@/features/tasks/components/TaskSearchFilters";
import TaskSearchItem, { TaskSearchSkeleton } from "@/features/tasks/components/TaskSearchItem";
import {
  emptyTaskSearchFilters,
  hasTaskSearchFilters,
  TASK_SEARCH_PHASES,
  taskSearchPhaseOf,
  taskSearchRequestOf,
} from "@/features/tasks/search/task-search-model";
import {
  emptyDescriptionOf,
  filterChipLabelsOf,
  searchSectionsOf,
  TASK_SEARCH_FILTER_TEXTS,
  TASK_SEARCH_SCOPE_OPTIONS,
  TASK_SEARCH_TEXTS,
} from "@/features/tasks/search/task-search-presentation";
import useTaskSearch from "@/features/tasks/search/useTaskSearch";
import { taskOfflineBannerStyles } from "@/features/tasks/task-offline-banner-styles";
import { TASK_FAILURE, taskFailureOf } from "@/features/tasks/task-form-model";
import useTeamAccess from "@/features/tasks/team/useTeamAccess";
import useConnection from "@/features/tasks/useConnection";
import useServiceContext from "@/features/users/useServiceContext";
import useAuth from "@/hooks/useAuth";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  TASK_ERROR_CODES,
  TASK_SEARCH_MAX_LENGTH,
  TASK_SEARCH_SCOPES,
} from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

const TEXTS = TASK_SEARCH_TEXTS;
const FILTER_ICONS = Object.freeze({ status: "check-circle", assignee: "user", due: "calendar" });
const FILTER_KEYS = Object.freeze(["status", "assignee", "due"]);

/** Tira um filtro dos aplicados, pelo chip (TAR 39.05 e 39.09). */
function withoutFilter(filters, key) {
  if (key === "status") return { ...filters, status: [] };
  if (key === "assignee") return { ...filters, assignee: null };

  return { ...filters, due: null, dueFrom: null, dueTo: null };
}

/**
 * Chip de um filtro (TAR 39.01, 39.05 e 39.09): sem escolha, o nome e a seta, e
 * o toque abre os filtros; com escolha, o valor em roxo e o "x" que o retira.
 */
function FilterChip({ filterKey, value, disabled, onOpen, onRemove }) {
  const name = TASK_SEARCH_FILTER_TEXTS[filterKey];
  const icon = FILTER_ICONS[filterKey];

  if (!value) {
    return (
      <Pressable
        accessibilityHint="Abre os filtros"
        accessibilityLabel={`Filtro ${name}`}
        accessibilityRole="button"
        accessibilityState={{ disabled }}
        disabled={disabled}
        onPress={onOpen}
        style={({ pressed }) => [
          styles.chip,
          disabled && styles.chipDisabled,
          pressed && styles.pressed,
        ]}
      >
        <Icon color={colors.palette.grey[600]} name={icon} size={16} />
        <Text style={styles.chipText}>{name}</Text>
        <Icon color={colors.palette.grey[600]} name="chevron-down" size={16} />
      </Pressable>
    );
  }

  return (
    <View style={[styles.chipActive, disabled && styles.chipDisabled]}>
      <Pressable
        accessibilityHint="Abre os filtros"
        accessibilityLabel={`Filtro ${name}: ${value}`}
        accessibilityRole="button"
        accessibilityState={{ disabled }}
        disabled={disabled}
        onPress={onOpen}
        style={({ pressed }) => [styles.chipActiveLabel, pressed && styles.pressed]}
      >
        <Icon color={colors.text.onBrand} name={icon} size={16} />
        <Text numberOfLines={1} style={styles.chipActiveText}>
          {value}
        </Text>
      </Pressable>
      <Pressable
        accessibilityLabel={`Retirar ${value}`}
        accessibilityRole="button"
        accessibilityState={{ disabled }}
        disabled={disabled}
        hitSlop={6}
        onPress={onRemove}
        style={({ pressed }) => [styles.chipRemove, pressed && styles.pressed]}
      >
        <Icon color={colors.text.onBrand} name="x" size={20} />
      </Pressable>
    </View>
  );
}

/** O servidor diz que quem busca já não é gestor de ninguém. */
const isNotManager = (error) => error?.code === TASK_ERROR_CODES.TASK_TEAM_NOT_MANAGER;

/** Os estados sem lista, com as medidas do cartão de Minhas tarefas (TAR 36.06 a 36.08). */
function SearchStateCard({ action, ...props }) {
  return (
    <StateCard action={action && { ...action, style: styles.stateAction }} variant="frame" {...props} />
  );
}

/**
 * Busca de tarefas (SPEC-039; frames TAR 39.01 a 39.12), aberta pelo campo
 * "Buscar tarefas" de Minhas tarefas (TAR 36.01).
 *
 * O texto vai ao servidor com 2 letras ou mais, depois de 400 ms sem digitar
 * (D10); com uma letra e nenhum filtro, a tela orienta sem chamar (cenário 1.3).
 * Os filtros abrem numa folha (TAR 39.07), e o responsável, numa tela própria
 * (TAR 39.08). Quem vê, a ordem e os filtros são do servidor. O toque no
 * resultado abre o detalhe (cenário 1.6), e a rolagem traz a página seguinte.
 *
 * Só o gestor tem o filtro "Minhas / Equipe" (história 2; TAR 39.02 e 39.10), que
 * começa em "Minhas" (D11). Em "Equipe", a busca é nas tarefas atribuídas às
 * pessoas da equipe, sem os lembretes delas. Quem deixa de ser gestor com a tela
 * aberta volta a "Minhas", e o filtro some.
 */
export default function TaskSearchScreen() {
  const permissions = usePermissionsState();
  const { user } = useAuth();
  const context = useServiceContext();
  const { online, recheck } = useConnection();
  const [query, setQuery] = useState("");
  const [scope, setScope] = useState(TASK_SEARCH_SCOPES.MINE);
  const [filters, setFilters] = useState(emptyTaskSearchFilters);
  const [draft, setDraft] = useState(() => draftOfFilters(emptyTaskSearchFilters()));
  const [isSheetOpen, setSheetOpen] = useState(false);
  const [isPickingAssignee, setPickingAssignee] = useState(false);
  const leave = useLeave("/tasks");

  const backFromPicker = useCallback(() => {
    setPickingAssignee(false);
    setSheetOpen(true);
  }, []);
  // O voltar do Android faz o mesmo que o "Voltar" da tela: na escolha do
  // responsável, volta aos filtros, com o rascunho.
  useHardwareBackAction(isPickingAssignee ? backFromPicker : leave);

  const canRead = permissions.can(PERMISSIONS.TASKS_READ);
  const isPermissionsReady = !permissions.isLoading && !permissions.hasError;
  const isOffline = !online;
  const phase = taskSearchPhaseOf(query, filters);
  const hasFilters = hasTaskSearchFilters(filters);

  const { isManager, revoke, reload: reloadTeamAccess } = useTeamAccess({
    user,
    isVisible: isPermissionsReady && canRead && online,
  });
  const isTeam = scope === TASK_SEARCH_SCOPES.TEAM;

  const handleFailure = useCallback(
    (error) => {
      // Com o aparelho na rede, o servidor é que não responde: fica a falha, com
      // "Tentar novamente", e não a tela sem conexão.
      if (taskFailureOf(error) === TASK_FAILURE.OFFLINE) recheck();
      if (isNotManager(error)) {
        revoke();
        setScope(TASK_SEARCH_SCOPES.MINE);
      }
    },
    [recheck, revoke],
  );
  const search = useTaskSearch({
    request: taskSearchRequestOf(query, filters, scope),
    context,
    enabled: isPermissionsReady && canRead,
    online,
    onFailure: handleFailure,
  });
  // A recusa da equipe não é falta de permissão: a busca já volta a "Minhas". E a
  // falha do pedido anterior não vale para o que ainda espera para sair.
  const searchError = isNotManager(search.error) || search.isWaiting ? null : search.error;
  const isForbidden =
    (isPermissionsReady && !canRead) ||
    (searchError !== null && taskFailureOf(searchError) === TASK_FAILURE.FORBIDDEN);
  const searchedText = search.request?.q ?? "";
  // Os resultados de "Minhas" não ficam na tela enquanto os de "Equipe" carregam.
  const hasResults = search.items.length > 0 && search.scope === scope;

  /** Se o servidor estava fora, ele também não respondeu se a pessoa é gestora. */
  function retry() {
    reloadTeamAccess();
    search.reload();
  }

  function openTask(task) {
    router.push(`/tasks/${encodeURIComponent(task.id)}`);
  }

  function openFilters() {
    setDraft(draftOfFilters(filters));
    setSheetOpen(true);
  }

  function applyFilters(next) {
    setFilters(next);
    setSheetOpen(false);
  }

  function clearFilters() {
    setFilters(emptyTaskSearchFilters());
    setSheetOpen(false);
  }

  function pickAssignee() {
    setSheetOpen(false);
    setPickingAssignee(true);
  }

  function chooseAssignee(person) {
    setDraft((current) => ({ ...current, assignee: person }));
    setPickingAssignee(false);
    setSheetOpen(true);
  }

  if (isPickingAssignee) {
    return (
      <View style={styles.screen}>
        <AssigneeFilterPicker
          context={context}
          onBack={backFromPicker}
          onFailure={handleFailure}
          onSelect={chooseAssignee}
          scope={scope}
          selectedId={draft.assignee?.id ?? null}
          selfId={context.userId}
        />
      </View>
    );
  }

  const chipLabels = filterChipLabelsOf(filters);
  const sections =
    hasResults && !isOffline && !isForbidden
      ? searchSectionsOf(search.items, search.totalItems, scope)
      : [];
  // A lista acompanha o teclado (`KeyboardAwareFlatList`): os grupos viram linhas.
  const rows = sections.flatMap((section) => [
    ...(section.title ? [{ key: `group-${section.key}`, title: section.title }] : []),
    ...section.data.map((item, index) => ({
      key: item.id,
      item,
      isFirst: index === 0,
      isLast: index === section.data.length - 1,
    })),
  ]);

  /** O que ocupa o lugar da lista: os estados sem resultado (TAR 39.01, 39.03, 39.05, 39.06 e 39.11). */
  function renderState() {
    if (isOffline) return null;
    if (isForbidden) {
      return (
        <SearchStateCard
          description={TEXTS.forbiddenDescription}
          icon="lock"
          title={TEXTS.forbiddenTitle}
          tone={STATE_CARD_TONES.TASK_NEUTRAL}
        />
      );
    }
    if (phase === TASK_SEARCH_PHASES.IDLE) {
      return (
        <SearchStateCard
          description={isManager ? TEXTS.managerIdleDescription : TEXTS.idleDescription}
          icon="search"
          title={TEXTS.idleTitle}
          tone={STATE_CARD_TONES.BRAND}
        />
      );
    }
    if (phase === TASK_SEARCH_PHASES.TOO_SHORT) {
      return (
        <SearchStateCard
          description={TEXTS.tooShortDescription}
          icon="info"
          title={TEXTS.tooShortTitle}
          tone={STATE_CARD_TONES.BRAND}
        />
      );
    }
    if (permissions.hasError || searchError) {
      return (
        <SearchStateCard
          action={{
            label: TEXTS.retry,
            onPress: permissions.hasError ? permissions.reload : retry,
          }}
          description={TEXTS.errorDescription}
          icon="alert-triangle"
          title={TEXTS.errorTitle}
          tone={STATE_CARD_TONES.ATTENTION}
        />
      );
    }
    if (search.isLoading || search.isWaiting || !isPermissionsReady) {
      return (
        <>
          <TaskSearchSkeleton />
          <ListLoadingCaption label={TEXTS.loading} style={styles.caption} />
        </>
      );
    }

    return (
      <SearchStateCard
        action={
          hasFilters ? { label: TEXTS.clearFilters, onPress: clearFilters } : undefined
        }
        description={emptyDescriptionOf(searchedText, filters)}
        icon="search"
        title={TEXTS.emptyTitle}
        tone={STATE_CARD_TONES.TASK_NEUTRAL}
      />
    );
  }

  function renderListHeading() {
    return (
      <View style={styles.listHeading}>
        <Text style={styles.count}>{TEXTS.count(search.totalItems)}</Text>
        {hasFilters ? (
          <Pressable
            accessibilityRole="button"
            hitSlop={12}
            onPress={clearFilters}
            style={({ pressed }) => pressed && styles.pressed}
          >
            <Text style={styles.clearLink}>{TEXTS.clearFilters}</Text>
          </Pressable>
        ) : (
          <Text style={styles.orderHint}>{TEXTS.orderHint}</Text>
        )}
      </View>
    );
  }

  function renderRow({ item: row }) {
    if (row.title) {
      return (
        <Text accessibilityRole="header" style={styles.groupTitle}>
          {row.title}
        </Text>
      );
    }

    return (
      <View style={[styles.cardRow, row.isFirst && styles.cardTop, row.isLast && styles.cardBottom]}>
        {row.isFirst ? null : <View style={styles.divider} />}
        <TaskSearchItem
          item={row.item}
          onPress={openTask}
          query={searchedText}
          selfId={context.userId}
        />
      </View>
    );
  }

  function renderFooter() {
    if (!sections.length) return null;
    if (search.isLoadingMore) {
      return <ListLoadingCaption label={TEXTS.loading} style={styles.caption} />;
    }
    if (search.loadMoreError) {
      return (
        <TaskFailureNotice
          message={TEXTS.moreError}
          onRetry={() => search.loadMore({ retry: true })}
        />
      );
    }
    if (search.hasMore) {
      // Depois da recarga que falhou, a página seguinte só vem com a nova tentativa.
      return searchError ? (
        <TaskFailureNotice message={TEXTS.reloadError} onRetry={retry} />
      ) : null;
    }
    if (isTeam) return <TaskNote icon="eye" isInfo message={TEXTS.teamNote} />;
    if (!searchedText) return null;

    return <Text style={styles.footerNote}>{TEXTS.footer}</Text>;
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareFlatList
        contentContainerStyle={styles.content}
        data={rows}
        extraBottomInset={24}
        keyExtractor={(row) => row.key}
        ListEmptyComponent={<View style={styles.state}>{renderState()}</View>}
        ListFooterComponent={<View style={styles.footer}>{renderFooter()}</View>}
        ListHeaderComponent={
          <View style={styles.header}>
            <PageHeading
              onBack={leave}
              subtitle={isManager ? TEXTS.managerSubtitle : TEXTS.subtitle}
              title={TEXTS.title}
              variant="frame"
            />
            {isOffline ? (
              <OfflineBanner
                icon="wifi-off"
                iconSize={20}
                message={TEXTS.offline}
                style={taskOfflineBannerStyles.banner}
                textStyle={taskOfflineBannerStyles.text}
              />
            ) : null}
            {isForbidden ? null : (
              <>
                <SearchField
                  accessibilityLabel={TEXTS.placeholder}
                  // Sem conexão, o campo fica cinza e sem foco (TAR 39.12).
                  autoFocus={!isOffline}
                  editable={!isOffline}
                  highlightOnFocus={!isOffline}
                  maxLength={TASK_SEARCH_MAX_LENGTH}
                  onChangeText={setQuery}
                  onClear={() => setQuery("")}
                  placeholder={TEXTS.placeholder}
                  style={[styles.search, isOffline && styles.searchDisabled]}
                  value={query}
                  variant="frame"
                />
                {isManager ? (
                  <SegmentedControl
                    accessibilityLabel="Minhas ou Equipe"
                    appearance={SEGMENTED_CONTROL_APPEARANCES.SOFT}
                    disabled={isOffline}
                    onChange={setScope}
                    options={TASK_SEARCH_SCOPE_OPTIONS}
                    // PENDENTE (UX/UI): o filtro sem conexão não está nos frames.
                    style={isOffline && styles.scopeDisabled}
                    value={scope}
                  />
                ) : null}
                <View style={styles.chips}>
                  {FILTER_KEYS.map((key) => (
                    <FilterChip
                      disabled={isOffline}
                      filterKey={key}
                      key={key}
                      onOpen={openFilters}
                      onRemove={() => setFilters((current) => withoutFilter(current, key))}
                      value={chipLabels[key]}
                    />
                  ))}
                </View>
                {sections.length && searchError ? (
                  <TaskFailureNotice message={TEXTS.reloadError} onRetry={retry} />
                ) : null}
                {sections.length ? renderListHeading() : null}
              </>
            )}
          </View>
        }
        onEndReached={isOffline ? undefined : () => search.loadMore()}
        onEndReachedThreshold={0.5}
        renderItem={renderRow}
        showsVerticalScrollIndicator={false}
      />
      <TaskSearchFilters
        draft={draft}
        onApply={applyFilters}
        onChangeDraft={setDraft}
        onClear={clearFilters}
        onClose={() => setSheetOpen(false)}
        onPickAssignee={pickAssignee}
        visible={isSheetOpen}
      />
    </View>
  );
}

const GAP = 16;
const CARD_BORDER = colors.palette.grey[200];

// Medidas do TAR 39.01 e do TAR 39.04: conteúdo com 16 nas laterais e 16 entre
// os blocos, chips de 999 com 12 e 11 de recuo, cabeçalho da lista 14/20 e
// títulos dos grupos 13/19.
const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 11,
  },
  header: { gap: GAP },
  search: { flexGrow: 0, flexShrink: 0, flexBasis: "auto", borderRadius: 12 },
  searchDisabled: { backgroundColor: colors.palette.grey[100] },
  scopeDisabled: { opacity: 0.5 },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 11,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: CARD_BORDER,
    borderRadius: 999,
    backgroundColor: colors.surface.default,
  },
  // Sem conexão, o filtro esmaece, escolhido ou não (TAR 39.12).
  chipDisabled: { opacity: 0.5 },
  chipText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  chipActive: {
    maxWidth: "100%",
    paddingLeft: 12,
    paddingRight: 6,
    paddingVertical: 5,
    flexDirection: "row",
    alignItems: "center",
    borderRadius: 999,
    backgroundColor: colors.brand.primary,
  },
  // Sem espaço entre o ícone e o texto, como no chip escolhido do TAR 39.05 e do 39.09.
  chipActiveLabel: { flexShrink: 1, flexDirection: "row", alignItems: "center" },
  chipActiveText: {
    ...fontVariants.inter.medium,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.onBrand,
  },
  chipRemove: { width: 32, height: 32, alignItems: "center", justifyContent: "center" },
  listHeading: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  count: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  orderHint: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  clearLink: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  groupTitle: {
    ...fontVariants.inter.semiBold,
    marginTop: GAP,
    paddingTop: 4,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  // O cartão do grupo é feito das linhas: a lista só monta as que aparecem.
  cardRow: {
    paddingHorizontal: 16,
    borderLeftWidth: 1,
    borderRightWidth: 1,
    borderColor: CARD_BORDER,
    backgroundColor: colors.surface.default,
  },
  cardTop: {
    marginTop: GAP,
    paddingTop: 4,
    borderTopWidth: 1,
    borderTopLeftRadius: 16,
    borderTopRightRadius: 16,
  },
  cardBottom: {
    paddingBottom: 4,
    borderBottomWidth: 1,
    borderBottomLeftRadius: 16,
    borderBottomRightRadius: 16,
  },
  divider: { height: 1, backgroundColor: CARD_BORDER },
  state: { marginTop: GAP, gap: GAP },
  footer: { marginTop: GAP },
  footerNote: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  stateAction: { height: 48, paddingHorizontal: 28 },
  // "Buscando…" em 13/19, cinza 500 (TAR 39.03).
  caption: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
  pressed: { opacity: 0.72 },
});
