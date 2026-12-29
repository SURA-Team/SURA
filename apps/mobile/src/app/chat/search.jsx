import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { ListCard, OfflineBanner } from "@/features/chat/components/ChatParts";
import SearchFilterSheet from "@/features/chat/components/SearchFilterSheet";
import SearchResultRow from "@/features/chat/components/SearchResultRow";
import {
  EMPTY_SEARCH_FILTERS,
  SEARCH_TEXTS,
  emptyDescriptionOf,
  hasActiveFilters,
  initialSearchFiltersOf,
  initialSearchTextOf,
  periodLabelOf,
  resultRouteOf,
  resultsCountLabelOf,
} from "@/features/chat/search-model";
import { clearSearchOrigin } from "@/features/chat/search-origin";
import useMessageSearch from "@/features/chat/useMessageSearch";
import useRealtimeStatus from "@/features/chat/useRealtimeStatus";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { colors, fontVariants } from "@/theme";

// Distância do fim da lista em que a página seguinte é pedida (cenário 1.5).
const LOAD_MORE_DISTANCE = 240;

/** Se a rolagem chegou perto do fim do conteúdo. */
export function isNearEnd({ layoutMeasurement, contentOffset, contentSize }) {
  return layoutMeasurement.height + contentOffset.y >= contentSize.height - LOAD_MORE_DISTANCE;
}

/** Linhas em esqueleto do CHAT 33.02: avatar e três linhas. */
function ResultSkeletons({ count, divided = false }) {
  return Array.from({ length: count }, (_, index) => (
    <View
      importantForAccessibility="no-hide-descendants"
      key={`skeleton-${index}`}
      style={[styles.skeletonRow, (divided || index > 0) && styles.divided]}
      testID="skeleton-row"
    >
      <View style={styles.skeletonAvatar} />
      <View style={styles.skeletonTexts}>
        <View style={[styles.skeletonLine, styles.skeletonStrong]} />
        <View style={[styles.skeletonLine, styles.skeletonWide]} />
        <View style={[styles.skeletonLine, styles.skeletonShort]} />
      </View>
    </View>
  ));
}

/**
 * Filtro da barra (CHAT 33.01 e 33.06): sem escolha, contorno com o ícone, o
 * nome e a seta, que abre a folha; com escolha, preenchido com o valor e o "x"
 * que o retira ("Retirar Carlos Pereira").
 */
function FilterChip({ icon, label, value, disabled, onOpen, onRemove }) {
  if (!value) {
    return (
      <Pressable
        accessibilityLabel={`Filtrar por ${label.toLowerCase()}`}
        accessibilityRole="button"
        accessibilityState={{ disabled }}
        disabled={disabled}
        onPress={onOpen}
        style={({ pressed }) => [styles.chip, pressed && styles.pressed]}
      >
        <Icon color={colors.palette.grey[600]} name={icon} size={16} />
        <Text style={styles.chipText}>{label}</Text>
        <Icon color={colors.palette.grey[600]} name="chevron-down" size={16} />
      </Pressable>
    );
  }

  return (
    <View style={styles.chipActive}>
      <Pressable
        accessibilityLabel={`${label}: ${value}`}
        accessibilityRole="button"
        disabled={disabled}
        onPress={onOpen}
        style={({ pressed }) => [styles.chipActiveMain, pressed && styles.pressed]}
      >
        <Icon color={colors.text.onBrand} name={icon} size={16} />
        <Text numberOfLines={1} style={styles.chipActiveText}>
          {value}
        </Text>
      </Pressable>
      <Pressable
        accessibilityLabel={`Retirar ${value}`}
        accessibilityRole="button"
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

/**
 * "Buscar mensagens" (SPEC-033, T022, T031 e T040; CHAT 33.01 a 33.09): busca
 * por palavra ou frase em todas as conversas que a pessoa lê, com os filtros
 * por pessoa, período, conversa e categoria (`useMessageSearch`).
 *
 * - Inicial: a dica "Digite pelo menos 2 letras" (CHAT 33.01), também com uma
 *   letra só.
 * - Carregando: quatro linhas em esqueleto e "Buscando…" (CHAT 33.02).
 * - Resultados: "N mensagens", "Mais recentes primeiro" ou, com filtro,
 *   "Limpar filtros", as linhas e a nota das apagadas (CHAT 33.03 e 33.06).
 *   O contrato não traz o total (plano, N5): o número só aparece quando todas
 *   as páginas já chegaram. As páginas seguintes vêm ao rolar (cenário 1.5).
 * - Vazio: "Nenhuma mensagem encontrada", com "Limpar filtros" quando há filtro
 *   (CHAT 33.04).
 * - Erro: "Não foi possível buscar agora", com "Tentar novamente" (CHAT 33.08).
 * - Sem conexão: a faixa do CHAT 33.09; a busca fica indisponível.
 *
 * Tocar num resultado abre a conversa em volta da mensagem, pelo `aroundSeq`
 * da SPEC-026 (CHAT 33.07); o resultado de solicitação abre a solicitação, sem
 * aceitá-la.
 *
 * A lupa da conversa e o "Buscar" do detalhe abrem esta tela já filtrada pela
 * conversa (`searchRouteOf`, AJUSTE-006). A busca da lista de conversas a abre em
 * todas elas, já com o texto digitado (`searchRouteWithText`, AJUSTE-038). Voltar
 * retorna para onde a pessoa estava.
 */
export default function MessageSearchScreen() {
  const context = useServiceContext();
  const params = useLocalSearchParams();
  const [openingFilters] = useState(() => initialSearchFiltersOf(params));
  const origin = openingFilters.conversation;
  // Sem histórico (recarga na web), volta à conversa de onde a busca partiu.
  const leave = useBackTo(origin ? `/chat/${encodeURIComponent(origin.id)}` : "/chat");
  const { isOffline } = useRealtimeStatus();
  const [text, setText] = useState(() => initialSearchTextOf(params));
  const [filters, setFilters] = useState(openingFilters);
  const [sheetOpen, setSheetOpen] = useState(false);
  const search = useMessageSearch(context, text, filters, { enabled: !isOffline });
  const filtered = hasActiveFilters(filters);

  // O texto e a conversa que a outra tela guardou em memória somem quando a busca fecha.
  useEffect(() => clearSearchOrigin, []);

  function openResult(item) {
    const route = resultRouteOf(item);
    if (route) router.push(route);
  }

  function applyFilters(next) {
    setFilters(next);
    setSheetOpen(false);
  }

  function removeFilter(changes) {
    setFilters((current) => ({ ...current, ...changes }));
  }

  function handleScroll(event) {
    if (search.hasMore && !search.isLoadingMore && !search.loadMoreError && isNearEnd(event.nativeEvent)) {
      search.loadMore();
    }
  }

  const clearFilters = () => setFilters(EMPTY_SEARCH_FILTERS);
  const periodLabel = periodLabelOf(filters);

  function renderResults() {
    const total = search.hasMore ? null : resultsCountLabelOf(search.items.length);

    return (
      <>
        <View style={styles.total}>
          <Text style={styles.totalCount}>{total}</Text>
          {filtered ? (
            <Pressable
              accessibilityLabel={SEARCH_TEXTS.clearFilters}
              accessibilityRole="button"
              hitSlop={12}
              onPress={clearFilters}
            >
              <Text style={styles.clearLink}>{SEARCH_TEXTS.clearFilters}</Text>
            </Pressable>
          ) : (
            <Text style={styles.order}>{SEARCH_TEXTS.newestFirst}</Text>
          )}
        </View>
        <ListCard accessibilityLabel="Resultados">
          {search.items.map((item, index) => (
            <SearchResultRow
              first={index === 0}
              item={item}
              key={item.message.id}
              onOpen={openResult}
              viewerId={context.userId}
            />
          ))}
          {search.isLoadingMore ? <ResultSkeletons count={2} divided /> : null}
        </ListCard>
        {search.loadMoreError && !search.isLoadingMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={SEARCH_TEXTS.retry}
            onPress={search.loadMore}
            size={BUTTON_SIZES.MEDIUM}
          />
        ) : null}
        <Text style={styles.footnote}>{SEARCH_TEXTS.footnote}</Text>
      </>
    );
  }

  function renderContent() {
    if (search.items.length > 0 && search.status === "ready") return renderResults();
    if (isOffline) return null;

    if (search.isLoading) {
      return (
        <>
          <View
            accessibilityLabel={SEARCH_TEXTS.loading}
            accessibilityRole="progressbar"
            accessibilityState={{ busy: true }}
            style={[styles.card, styles.list]}
          >
            <ResultSkeletons count={4} />
          </View>
          <Text style={styles.caption}>{SEARCH_TEXTS.loading}</Text>
        </>
      );
    }

    if (search.status === "error") {
      return (
        <StateCard
          action={{ label: SEARCH_TEXTS.retry, onPress: search.retry }}
          description={SEARCH_TEXTS.errorText}
          icon="alert-circle"
          title={SEARCH_TEXTS.errorTitle}
          tone={STATE_CARD_TONES.WARNING}
          variant="frame"
        />
      );
    }

    if (search.isEmpty) {
      return (
        <StateCard
          action={filtered ? { label: SEARCH_TEXTS.clearFilters, onPress: clearFilters } : undefined}
          description={emptyDescriptionOf(text, filters)}
          icon="search"
          title={SEARCH_TEXTS.emptyTitle}
          tone={STATE_CARD_TONES.NEUTRAL}
          variant="frame"
        />
      );
    }

    return (
      <View style={styles.hint}>
        <View style={styles.hintIcon}>
          <Icon color={colors.palette.primary[600]} name="search" size={32} />
        </View>
        <Text accessibilityRole="header" style={styles.hintTitle}>
          {SEARCH_TEXTS.hintTitle}
        </Text>
        <Text style={styles.hintText}>{SEARCH_TEXTS.hintText}</Text>
      </View>
    );
  }

  // Com texto, a moldura fica roxa também sem foco (CHAT 33.02 a 33.08).
  const fieldActive = !isOffline && text.length > 0;

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        onScroll={handleScroll}
        scrollEventThrottle={64}
        showsVerticalScrollIndicator={false}
      >
        {isOffline ? <OfflineBanner message={SEARCH_TEXTS.offline} /> : null}
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel={origin ? "Voltar" : "Voltar ao Chat"}
          onBack={leave}
          subtitle={SEARCH_TEXTS.subtitle}
          title={SEARCH_TEXTS.title}
        />
        <SearchField
          accessibilityLabel={SEARCH_TEXTS.placeholder}
          accessibilityState={{ disabled: isOffline }}
          appearance={SEARCH_FIELD_APPEARANCES.FRAME}
          editable={!isOffline}
          highlightOnFocus
          onChangeText={setText}
          onClear={isOffline ? undefined : () => setText("")}
          placeholder={SEARCH_TEXTS.placeholder}
          style={[styles.field, fieldActive && styles.fieldActive]}
          value={text}
        />
        <View style={styles.chips}>
          <FilterChip
            disabled={isOffline}
            icon="user"
            label="Pessoa"
            onOpen={() => setSheetOpen(true)}
            onRemove={() => removeFilter({ person: null })}
            value={filters.person?.name}
          />
          <FilterChip
            disabled={isOffline}
            icon="calendar"
            label="Período"
            onOpen={() => setSheetOpen(true)}
            onRemove={() => removeFilter({ from: "", to: "" })}
            value={periodLabel}
          />
          <FilterChip
            disabled={isOffline}
            icon="thread"
            label="Conversa"
            onOpen={() => setSheetOpen(true)}
            onRemove={() => removeFilter({ conversation: null })}
            value={filters.conversation?.title}
          />
          <FilterChip
            disabled={isOffline}
            icon="tag"
            label="Categoria"
            onOpen={() => setSheetOpen(true)}
            onRemove={() => removeFilter({ category: null })}
            value={filters.category?.name}
          />
        </View>
        {renderContent()}
      </ScrollView>
      {sheetOpen ? (
        <SearchFilterSheet
          context={context}
          filters={filters}
          onApply={applyFilters}
          onClose={() => setSheetOpen(false)}
        />
      ) : null}
    </View>
  );
}

// Valores dos CHAT 33.01 a 33.09.
const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    gap: 16,
    paddingHorizontal: 16,
    paddingTop: 11,
    paddingBottom: 24,
  },
  field: { height: 50 },
  fieldActive: { paddingHorizontal: 13, borderWidth: 2, borderColor: colors.palette.primary[600] },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 12,
    paddingVertical: 11,
    borderWidth: 1,
    borderRadius: 999,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  chipText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
  chipActive: {
    flexDirection: "row",
    alignItems: "center",
    maxWidth: "100%",
    paddingLeft: 12,
    paddingRight: 6,
    paddingVertical: 5,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[600],
  },
  chipActiveMain: { flexShrink: 1, flexDirection: "row", alignItems: "center", gap: 2 },
  chipActiveText: {
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.text.onBrand,
  },
  chipRemove: { width: 32, height: 32, alignItems: "center", justifyContent: "center" },
  total: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  totalCount: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  order: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[500],
  },
  clearLink: {
    fontSize: 14,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  list: { paddingVertical: 4 },
  card: {
    paddingHorizontal: 16,
    borderWidth: 1,
    borderRadius: 16,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  divided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  skeletonRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  skeletonAvatar: { width: 36, height: 36, borderRadius: 18, backgroundColor: colors.palette.grey[200] },
  skeletonTexts: { flex: 1, gap: 8 },
  skeletonLine: { height: 10, borderRadius: 6, backgroundColor: colors.palette.grey[200] },
  skeletonStrong: { width: 200, maxWidth: "80%", height: 12 },
  skeletonWide: { width: 260, maxWidth: "100%" },
  skeletonShort: { width: 180, maxWidth: "70%" },
  caption: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  footnote: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  hint: {
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 20,
    paddingVertical: 24,
    borderWidth: 1,
    borderRadius: 16,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  hintIcon: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 28,
    backgroundColor: colors.palette.primary[50],
  },
  hintTitle: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  hintText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  pressed: { opacity: 0.72 },
});
