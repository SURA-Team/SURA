import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, {
  BUTTON_DISABLED_APPEARANCES,
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import FilterChips, { FILTER_CHIPS_APPEARANCES } from "@/components/ui/FilterChips";
import FilterPanel, { FILTER_PANEL_PRESENTATIONS } from "@/components/ui/FilterPanel";
import Icon from "@/components/ui/Icon";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import SearchFilterBar, { SEARCH_FILTER_APPEARANCES } from "@/components/ui/SearchFilterBar";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_APPEARANCES, STATE_CARD_TONES } from "@/components/ui/StateCard";
import JobTitleCard from "@/features/job-titles/components/JobTitleCard";
import JobTitleNumbers from "@/features/job-titles/components/JobTitleNumbers";
import JobTitleOfflineBanner, {
  JOB_TITLE_OFFLINE_MESSAGES,
} from "@/features/job-titles/components/JobTitleOfflineBanner";
import {
  JOB_TITLE_LIST_DEFAULT_FILTERS,
  JOB_TITLE_LIST_FILTER_FIELDS,
  buildJobTitleFilterChips,
  formatJobTitlePreviewLabel,
  hasActiveJobTitleListFilters,
} from "@/features/job-titles/job-title-list-filters";
import {
  JOB_TITLE_DEFAULT_SORT,
  JOB_TITLE_LIST_PAGE_SIZE,
  describeJobTitleSort,
  formatJobTitleTotal,
  formatLoadMoreLabel,
  formatLoadedSummary,
  getJobTitleSortCriterionLabel,
  hasMoreJobTitles,
  mergeJobTitlePages,
  toggleJobTitleSortCriterion,
  toggleJobTitleSortOrder,
} from "@/features/job-titles/job-title-list-pages";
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

// CARG 11.02: com o Serviço de Usuários fora.
const COLLABORATORS_UNAVAILABLE_MESSAGE =
  "O número de colaboradores não está disponível agora. Os outros números estão atualizados.";
// Aviso da falha de "Mostrar mais" (CARG 07.11; SPEC-007, D5).
const LOAD_MORE_FAILED_MESSAGE = "Não foi possível carregar mais itens.";
// "Nome" e a seta do "Ordenar" ficam baixos como no frame (CARG 07.01); a área
// de toque continua com mais de 44 de altura.
const SORT_HIT_SLOP = { top: 12, bottom: 12, left: 4, right: 4 };
// "Tentar novamente" do aviso tem só a linha do texto (CARG 07.11); a área de
// toque passa de 44.
const RETRY_HIT_SLOP = { top: 13, bottom: 13, left: 4, right: 4 };

/** Falha de rede ou tempo esgotado: faixa de sem conexão (SPEC-007, D8). */
function isOfflineError(error) {
  return error?.code === "NETWORK_ERROR" || error?.code === "REQUEST_TIMEOUT";
}

/**
 * Catálogo de cargos (TASK-ORG-013 e SPEC-007; CARG 01 a 01.9). Abre em
 * "Todas", por nome de A a Z, e carrega 10 cargos por vez com "Mostrar mais",
 * como a lista de propriedades (SPEC-007, D5 e D6). O controle "Ordenar" troca
 * o critério entre "Nome" e "Data" e a direção da seta (FR-001; seção 4.4 da
 * especificação de UX/UI); a ordem escolhida não é guardada.
 *
 * Estados (seção 4.1 da especificação de UX/UI): carregando, preenchido,
 * vazio, nenhum resultado, erro de carregamento, sem conexão e sem permissão.
 *
 * Sem conexão (D8; CARG 07.13): com cargos na tela, a falha de rede mostra a
 * faixa de sem conexão, mantém a busca e os cargos e desabilita **Cadastrar
 * cargo** até a carga seguinte dar certo. Sem nenhum cargo carregado, mostra o
 * erro de carregamento (CARG 07.10), até a resposta da UX/UI na DEC-056 q2.
 * Os indicadores e os "N vinculados" vêm na resposta da lista (SPEC-011;
 * CARG 11.01 e 11.02) e acompanham a busca e os filtros.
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
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(JOB_TITLE_LIST_DEFAULT_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(JOB_TITLE_LIST_DEFAULT_FILTERS);
  const [sort, setSort] = useState(JOB_TITLE_DEFAULT_SORT);
  // Total que o painel vai mostrar, para "Ver N cargos", guardado com a
  // consulta que o contou: vale só enquanto ela não muda.
  const [preview, setPreview] = useState({ query: null, total: null });
  // Cargos carregados até aqui, o total e as páginas da última resposta.
  const [items, setItems] = useState([]);
  const [totalItems, setTotalItems] = useState(0);
  const [indicators, setIndicators] = useState(null);
  const [pages, setPages] = useState({ loaded: 1, total: 1 });
  const [loadState, setLoadState] = useState("loading");
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState(false);
  const [isOffline, setIsOffline] = useState(false);
  // Os cargos da última carga que deu certo, lidos na falha de rede (D8).
  const itemsRef = useRef(items);
  useEffect(() => {
    itemsRef.current = items;
  }, [items]);
  const loadedPagesRef = useRef(1);
  const requestIdRef = useRef(0);
  const queryKeyRef = useRef(null);

  function listPage(page, pageSize = JOB_TITLE_LIST_PAGE_SIZE) {
    return listJobTitles(
      { page, pageSize, search: debouncedSearch, status: appliedFilters.status, ...sort },
      { roles },
    );
  }

  // Recarrega a cada foco: ao voltar do cadastro, a lista mostra o novo. As
  // páginas já abertas por "Mostrar mais" são pedidas de novo, para a lista não
  // encolher. "Tentar novamente" chama o mesmo carregamento.
  const loadList = useCallback(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    const requestId = ++requestIdRef.current;
    const queryKey = JSON.stringify({ search: debouncedSearch, filters: appliedFilters, sort });
    if (queryKey !== queryKeyRef.current) {
      queryKeyRef.current = queryKey;
      loadedPagesRef.current = 1;
    }
    const pageNumbers = Array.from({ length: loadedPagesRef.current }, (_, index) => index + 1);
    setLoadState("loading");
    setLoadMoreFailed(false);
    setLoadingMore(false);

    Promise.all(
      pageNumbers.map((page) =>
        listJobTitles(
          {
            page,
            pageSize: JOB_TITLE_LIST_PAGE_SIZE,
            search: debouncedSearch,
            status: appliedFilters.status,
            ...sort,
          },
          { roles },
        ),
      ),
    )
      .then((responses) => {
        if (!isMounted || requestId !== requestIdRef.current) return;

        setItems(
          responses.reduce((loaded, response) => mergeJobTitlePages(loaded, response.items), []),
        );
        const { pagination, indicators: latest } = responses[responses.length - 1];
        setIndicators(latest ?? null);
        setTotalItems(pagination.totalItems);
        setPages({ loaded: responses.length, total: pagination.totalPages });
        setLoadState("ready");
        setIsOffline(false);
      })
      .catch((error) => {
        if (!isMounted || requestId !== requestIdRef.current) return;
        if (error?.code === "FORBIDDEN") setLoadState("forbidden");
        else if (isOfflineError(error) && itemsRef.current.length > 0) {
          // Os cargos já carregados continuam na tela, com a faixa (CARG 07.13).
          setLoadState("ready");
          setIsOffline(true);
        } else setLoadState("error");
      });

    return () => {
      isMounted = false;
    };
  }, [appliedFilters, canRead, debouncedSearch, permissionsLoaded, roles, sort]);

  useFocusEffect(loadList);

  const previewQuery = JSON.stringify({ search: debouncedSearch, filters: draftFilters });

  // Com o painel aberto, conta o que a escolha dele vai mostrar, antes de
  // aplicar. Só o total interessa: pede um item (D6).
  useEffect(() => {
    if (!filtersVisible || !canRead) return undefined;

    let isCurrent = true;
    const query = previewQuery;

    listJobTitles(
      { page: 1, pageSize: 1, search: debouncedSearch, status: draftFilters.status },
      { roles },
    )
      .then((response) => {
        if (isCurrent) setPreview({ query, total: response.pagination.totalItems });
      })
      .catch(() => {
        if (isCurrent) setPreview({ query, total: null });
      });

    return () => {
      isCurrent = false;
    };
  }, [canRead, debouncedSearch, draftFilters, filtersVisible, previewQuery, roles]);
  const previewTotal = preview.query === previewQuery ? preview.total : null;

  // "Mostrar mais": pede a página seguinte e a junta às já carregadas. A falha
  // mantém os itens e oferece "Tentar novamente" só para essa página.
  function handleLoadMore() {
    const nextPage = loadedPagesRef.current + 1;
    const requestId = requestIdRef.current;
    setLoadingMore(true);
    setLoadMoreFailed(false);

    listPage(nextPage)
      .then((response) => {
        if (requestId !== requestIdRef.current) return;

        loadedPagesRef.current = nextPage;
        setItems((current) => mergeJobTitlePages(current, response.items));
        setIndicators(response.indicators ?? null);
        setTotalItems(response.pagination.totalItems);
        setPages({ loaded: nextPage, total: response.pagination.totalPages });
      })
      .catch(() => {
        if (requestId === requestIdRef.current) setLoadMoreFailed(true);
      })
      .finally(() => {
        if (requestId === requestIdRef.current) setLoadingMore(false);
      });
  }

  function applyFilters(nextFilters) {
    setDraftFilters(nextFilters);
    setAppliedFilters(nextFilters);
  }

  function handleClearFilters() {
    applyFilters(JOB_TITLE_LIST_DEFAULT_FILTERS);
  }

  // "Limpar busca" limpa a busca e o filtro (seção 4.1 da especificação).
  function handleClearSearch() {
    setSearch("");
    applyFilters(JOB_TITLE_LIST_DEFAULT_FILTERS);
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
  const isFiltering = Boolean(debouncedSearch) || hasActiveJobTitleListFilters(appliedFilters);
  const activeFilterCount = buildJobTitleFilterChips(appliedFilters).length;
  const isEmpty = loadState === "ready" && totalItems === 0 && !isFiltering;
  const isWithoutResults = loadState === "ready" && totalItems === 0 && isFiltering;
  const hasList =
    !permissionsFailed && loadState === "ready" && totalItems > 0;

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <StateCard
          action={{
            label: "Tentar novamente",
            onPress: permissionsFailed ? reloadPermissions : loadList,
          }}
          appearance={STATE_CARD_APPEARANCES.FRAME}
          description="Verifique sua conexão e tente novamente."
          icon="alert-triangle"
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
          // CARG 07.08: "Cadastrar cargo" no cartão e na barra fixa.
          action={
            canCreate
              ? { label: "Cadastrar cargo", onPress: () => router.push("/job-titles/new") }
              : undefined
          }
          appearance={STATE_CARD_APPEARANCES.FRAME}
          description="Cadastre o primeiro cargo para usá-lo nos setores e nos convites."
          icon="user"
          title="Nenhum cargo cadastrado ainda"
          tone={STATE_CARD_TONES.NEUTRAL}
        />
      );
    }

    if (isWithoutResults) {
      return (
        <>
          {/* CARG 07.09: a contagem continua, com zero (DEC-096 q2). */}
          <Text style={styles.listTotal}>{formatJobTitleTotal(0)}</Text>
          <StateCard
            action={{ label: "Limpar busca", onPress: handleClearSearch }}
            appearance={STATE_CARD_APPEARANCES.FRAME}
            description={
              debouncedSearch
                ? `Não encontramos cargos com "${debouncedSearch}".`
                : "Não encontramos cargos com esses filtros. Revise a busca ou limpe os filtros."
            }
            icon="search"
            title="Nenhum cargo encontrado"
            tone={STATE_CARD_TONES.NEUTRAL}
          />
        </>
      );
    }

    return (
      <>
        {/* CARG 07.01: um cartão só, com uma linha por cargo e divisórias. */}
        <View style={styles.list}>
          {items.map((jobTitle, index) => (
            <View key={jobTitle.id}>
              {index > 0 ? <View style={styles.divider} /> : null}
              <JobTitleCard
                jobTitle={jobTitle}
                onPress={() => router.push(`/job-titles/${jobTitle.id}`)}
              />
            </View>
          ))}
        </View>
        <View style={styles.loadMore}>
          {/* Anuncia a nova contagem a tecnologias assistivas a cada carga (D14). */}
          <Text accessibilityLiveRegion="polite" style={styles.loadedSummary}>
            {formatLoadedSummary(items.length, totalItems)}
          </Text>
          {/* Com a faixa de sem conexão, os cargos são os da busca anterior: sem
              "Mostrar mais" até a carga seguinte dar certo (D8). */}
          {!isOffline && hasMoreJobTitles(pages.loaded, pages.total) ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label={formatLoadMoreLabel(pages.loaded, totalItems)}
              loading={loadingMore}
              onPress={handleLoadMore}
              size={BUTTON_SIZES.LARGE}
              style={styles.loadMoreButton}
              textStyle={styles.loadMoreButtonText}
            />
          ) : null}
          {/* CARG 07.11: o aviso fica abaixo do botão, e só a próxima página é
              pedida de novo. */}
          {loadMoreFailed && !isOffline ? (
            <View
              accessibilityLiveRegion="polite"
              accessibilityRole="alert"
              style={styles.loadMoreFailed}
            >
              <Icon color={colors.frames.error} name="alert-circle" size={20} />
              <View style={styles.loadMoreFailedTexts}>
                <Text style={styles.loadMoreFailedText}>{LOAD_MORE_FAILED_MESSAGE}</Text>
                <Button
                  buttonStyle={BUTTON_STYLES.CLEAR}
                  hitSlop={RETRY_HIT_SLOP}
                  label="Tentar novamente"
                  onPress={handleLoadMore}
                  size={BUTTON_SIZES.SMALL}
                  style={styles.loadMoreRetry}
                  textStyle={styles.loadMoreRetryText}
                />
              </View>
            </View>
          ) : null}
        </View>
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
        {/* CARG 07.13: a faixa de sem conexão fica no topo, acima do título. */}
        {isOffline && !isForbidden ? (
          <JobTitleOfflineBanner message={JOB_TITLE_OFFLINE_MESSAGES.list} onRetry={loadList} />
        ) : null}
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          subtitle="Todos os cargos da rede. Cada setor escolhe seus cargos em Vínculos."
          title="Cargos"
        />

        {isForbidden ? (
          // CARG 01.6: sem a permissão de leitura, nem busca nem filtros.
          <StateCard
            action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
            appearance={STATE_CARD_APPEARANCES.FRAME}
            description="Fale com um administrador para liberar a visualização de cargos."
            icon="lock"
            title="Você não tem acesso a esta área"
            tone={STATE_CARD_TONES.NEUTRAL}
          />
        ) : (
          <>
            {/* CARG 07.01 a 07.05: "Filtros" em pílula cinza, roxa só com filtro
                aplicado; a busca com foco fica com a moldura roxa e o "x". */}
            <SearchFilterBar
              // Estado "Filtrada" da história 1: "Filtros (N)" com filtro aplicado.
              appearance={SEARCH_FILTER_APPEARANCES.PILL}
              filterActive={activeFilterCount > 0}
              filterLabel={activeFilterCount > 0 ? `Filtros (${activeFilterCount})` : "Filtros"}
              filtersVisible={filtersVisible}
              highlightOnFocus
              onChangeText={setSearch}
              onClear={() => setSearch("")}
              onFilterPress={() => setFiltersVisible((visible) => !visible)}
              placeholder="Buscar cargo"
              value={search}
            />
            {/* CARG 07.04: folha que sobe do rodapé, sobre a lista. */}
            {filtersVisible ? (
              <FilterPanel
                applyLabel={formatJobTitlePreviewLabel(previewTotal)}
                fields={JOB_TITLE_LIST_FILTER_FIELDS}
                onApply={() => {
                  applyFilters(draftFilters);
                  setFiltersVisible(false);
                }}
                onChange={(key, value) =>
                  setDraftFilters((current) => ({ ...current, [key]: value }))
                }
                onClear={handleClearFilters}
                // Fechar sem "Ver N cargos" descarta a escolha em andamento.
                onClose={() => {
                  setDraftFilters(appliedFilters);
                  setFiltersVisible(false);
                }}
                presentation={FILTER_PANEL_PRESENTATIONS.SHEET}
                title="Filtrar cargos"
                values={draftFilters}
                visible
              />
            ) : null}
            <FilterChips
              appearance={FILTER_CHIPS_APPEARANCES.FILLED}
              chips={buildJobTitleFilterChips(appliedFilters)}
              onClear={handleClearFilters}
              onRemove={(key) =>
                applyFilters({ ...appliedFilters, [key]: JOB_TITLE_LIST_DEFAULT_FILTERS[key] })
              }
            />
            {/* CARG 11.01: os indicadores ficam entre os filtros e a lista. */}
            {hasList && indicators ? (
              <View style={styles.indicators}>
                <Text accessibilityRole="header" style={styles.indicatorsTitle}>
                  Indicadores
                </Text>
                <JobTitleNumbers
                  numbers={[
                    { label: "Ativos", value: indicators.activeCount },
                    { label: "Total", value: indicators.totalCount },
                    { label: "Inativos", value: indicators.inactiveCount },
                    { label: "Colaboradores", value: indicators.collaboratorsCount },
                  ]}
                />
              </View>
            ) : null}
            {hasList && indicators?.collaboratorsCount === null ? (
              <Text accessibilityLiveRegion="polite" style={styles.unavailableNotice}>
                {COLLABORATORS_UNAVAILABLE_MESSAGE}
              </Text>
            ) : null}
            {/* CARG 01 e 01.8: o total e a ordem ficam acima da lista. */}
            {hasList ? (
              <Text accessibilityRole="header" style={styles.sectionTitle}>
                Cargos cadastrados
              </Text>
            ) : null}
            {hasList ? (
              <View style={styles.listHeader}>
                <Text style={styles.listTotal}>{formatJobTitleTotal(totalItems)}</Text>
                <View
                  accessibilityLabel={describeJobTitleSort(sort)}
                  style={styles.sortControl}
                >
                  <Pressable
                    accessibilityHint="Alterna a ordem entre nome e data"
                    accessibilityLabel={`Ordenar por ${getJobTitleSortCriterionLabel(sort)}`}
                    accessibilityRole="button"
                    hitSlop={SORT_HIT_SLOP}
                    onPress={() => setSort(toggleJobTitleSortCriterion)}
                    style={({ pressed }) => [styles.sortButton, pressed && styles.pressed]}
                  >
                    {/* CARG 07.01 e 07.02: "Ordenar: Nome" ou "Ordenar: Data". */}
                    <Text style={styles.sortText}>
                      {`Ordenar: ${getJobTitleSortCriterionLabel(sort)}`}
                    </Text>
                  </Pressable>
                  <Pressable
                    accessibilityHint="Inverte a direção da ordem"
                    accessibilityLabel={
                      sort.sortOrder === "asc" ? "Ordem crescente" : "Ordem decrescente"
                    }
                    accessibilityRole="button"
                    hitSlop={SORT_HIT_SLOP}
                    onPress={() => setSort(toggleJobTitleSortOrder)}
                    style={({ pressed }) => [styles.sortButton, pressed && styles.pressed]}
                  >
                    <Icon
                      color={colors.brand.primary}
                      name={sort.sortOrder === "asc" ? "arrow-up" : "arrow-down"}
                      size={16}
                    />
                  </Pressable>
                </View>
              </View>
            ) : null}
            {renderContent()}
          </>
        )}
      </KeyboardAwareScrollView>

      {/* Barra de ação fixa enquanto a lista rola (D5), também no vazio, que
          traz o botão no cartão e no rodapé (CARG 07.08; DEC-096 q1). Não
          aparece sem permissão de leitura (CARG 07.12). */}
      {canCreate && !isForbidden ? (
        <View style={styles.actionBar}>
          <Button
            disabled={isOffline}
            // CARG 07.13: indisponível em cinza, como no frame.
            disabledAppearance={BUTTON_DISABLED_APPEARANCES.NEUTRAL}
            // CARG 07.01: "Cadastrar cargo", sem ícone (SPEC-007, D18).
            label="Cadastrar cargo"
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
  indicators: {
    gap: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  indicatorsTitle: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  unavailableNotice: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.status.warningText,
  },
  list: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  // CARG 07.01: ~37 do título à contagem e ~27 da contagem ao cartão.
  listHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
    marginBottom: -3,
  },
  listTotal: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 14,
    color: colors.palette.grey[900],
  },
  sortControl: { flexDirection: "row", alignItems: "center" },
  // Baixo como no frame; o hitSlop completa a área de toque.
  sortButton: { paddingHorizontal: 4, paddingVertical: 4 },
  sortText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.7 },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    // CARG 07.01: sombra 0 -2 8 de 6% para cima.
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
  },
  addButton: { width: "100%", maxWidth: 720, alignSelf: "center", borderRadius: 12 },
  addButtonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  // CARG 07.01: 10 entre "Mostrando X de Y cargos" e o botão.
  loadMore: { gap: 10 },
  sectionTitle: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 22,
    color: colors.palette.grey[900],
    marginBottom: -4,
  },
  // CARG 07.11: caixa rosada de raio 12 com o ícone de 20, o texto e
  // "Tentar novamente" embaixo.
  loadMoreFailed: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.frames.errorSurface,
  },
  loadMoreFailedTexts: { flex: 1, alignItems: "flex-start", gap: 4 },
  loadMoreFailedText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.frames.error,
  },
  loadMoreRetry: {
    alignSelf: "flex-start",
    height: undefined,
    minHeight: 0,
    paddingHorizontal: 0,
    paddingVertical: 0,
  },
  loadMoreRetryText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  // "Mostrando X de Y cargos" em cinza, como os outros textos de apoio.
  loadedSummary: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  // CARG 07.01 e 07.11: só o contorno roxo, com o fundo da tela aparecendo.
  loadMoreButton: {
    borderRadius: 12,
    borderWidth: 2,
    borderColor: colors.brand.primary,
    backgroundColor: "transparent",
  },
  loadMoreButtonText: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 20,
    color: colors.brand.primary,
  },
});
