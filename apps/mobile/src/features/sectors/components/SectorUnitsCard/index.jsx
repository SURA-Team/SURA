import { useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import ChipGroup from "@/components/ui/ChipGroup";
import FilterChips from "@/components/ui/FilterChips";
import FilterPanel from "@/components/ui/FilterPanel";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import SearchFilterBar, {
  SEARCH_FILTER_APPEARANCES,
  SEARCH_FILTER_VARIANTS,
} from "@/components/ui/SearchFilterBar";
import SkeletonList from "@/components/ui/SkeletonList";
import {
  REGION_OPTIONS_STATE,
  buildRegionField,
  formatClearFiltersLabel,
  formatPreviewLabel,
} from "@/features/properties/property-list-filters";
import {
  formatLoadMoreLabel,
  hasMoreProperties,
  mergePropertyPages,
} from "@/features/properties/property-list-pages";
import { getPropertyStatusPresentation } from "@/features/properties/property-presentation";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { getPropertyFormOptions } from "@/services/properties/properties-service";
import { listSectorPropertyManagement } from "@/services/sectors/sectors-service";
import { colors, fontVariants, typography } from "@/theme";

// O frame mostra "Mostrar mais 10" (SET 11.01).
const PAGE_SIZE = 10;
const TEAMS_UNAVAILABLE_TEXT =
  "Não foi possível mostrar o tamanho das equipes agora. Os responsáveis aparecem normalmente.";
const EMPTY_FILTERS = Object.freeze({ status: "", region: "" });
// Sem frame próprio: os filtros seguem a lista de propriedades, com "Todas" como
// padrão (DEC-067 q3; DEC-012).
const STATUS_CHIPS = Object.freeze([
  { key: "all", label: "Todas" },
  { key: "active", label: "Ativas" },
  { key: "inactive", label: "Inativas" },
]);

function formatTeam(count) {
  if (count === null) return "—";
  return count === 1 ? "1 pessoa" : `${count} pessoas`;
}

function UnitRow({ label, value }) {
  return (
    <View style={styles.unitRow}>
      <Text style={styles.unitLabel}>{label}</Text>
      <Text style={styles.unitValue}>{value}</Text>
    </View>
  );
}

function Unit({ unit }) {
  const { property, primaryManager, teamCount } = unit;
  const status = getPropertyStatusPresentation(property.status);
  const manager = primaryManager ? (primaryManager.name ?? "Indisponível") : null;

  return (
    <View
      accessible
      accessibilityLabel={[
        property.name,
        status.label,
        manager ? `Responsável principal: ${manager}` : null,
        teamCount === undefined
          ? null
          : `Equipe: ${teamCount === null ? "indisponível" : formatTeam(teamCount)}`,
      ]
        .filter(Boolean)
        .join(", ")}
      style={styles.unit}
    >
      <Text style={styles.unitName}>{property.name}</Text>
      {manager ? <UnitRow label="Responsável principal" value={manager} /> : null}
      {teamCount === undefined ? null : <UnitRow label="Equipe" value={formatTeam(teamCount)} />}
    </View>
  );
}

/**
 * "Gestão por unidade" do detalhe do setor (SPEC-011, FR-012 e FR-013; SET
 * 11.01 e 11.02): cada propriedade do setor com o responsável principal e a
 * equipe, com busca, filtros e "Mostrar mais". Busca, filtros e estados sem
 * frame seguem a lista de propriedades (DEC-067 q3).
 */
export default function SectorUnitsCard({ sectorId, sectorName, roles }) {
  const [search, setSearch] = useState("");
  // A busca apagada vale na hora, sem mostrar por um instante a anterior.
  const debouncedSearch = useDebouncedValue(search.trim(), 300, {
    isImmediate: (value) => !value,
  });
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_FILTERS);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [regionOptions, setRegionOptions] = useState({
    state: REGION_OPTIONS_STATE.LOADING,
    regions: [],
  });
  const [list, setList] = useState({ state: "loading", items: [], total: 0, page: 1, pages: 1 });
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState(false);
  const requestIdRef = useRef(0);
  const regionField = buildRegionField(regionOptions);

  useEffect(() => {
    let isMounted = true;

    Promise.resolve(getPropertyFormOptions())
      .then((options) => {
        if (isMounted) {
          setRegionOptions({ state: REGION_OPTIONS_STATE.READY, regions: options?.regions ?? [] });
        }
      })
      .catch(() => {
        if (isMounted) setRegionOptions({ state: REGION_OPTIONS_STATE.ERROR, regions: [] });
      });

    return () => {
      isMounted = false;
    };
  }, []);

  const request = useCallback(
    (page) =>
      listSectorPropertyManagement(
        sectorId,
        { page, pageSize: PAGE_SIZE, search: debouncedSearch, filters },
        { roles },
      ),
    [debouncedSearch, filters, roles, sectorId],
  );

  // Recarrega a cada foco, como o restante do detalhe.
  const load = useCallback(() => {
    const requestId = ++requestIdRef.current;
    setLoadingMore(false);
    setLoadMoreFailed(false);

    request(1)
      .then(({ items, pagination }) => {
        if (requestId !== requestIdRef.current) return;
        setList({
          state: "ready",
          items,
          total: pagination.totalItems,
          page: 1,
          pages: pagination.totalPages,
        });
      })
      .catch(() => {
        if (requestId === requestIdRef.current) {
          setList({ state: "error", items: [], total: 0, page: 1, pages: 1 });
        }
      });

    return () => {
      requestIdRef.current += 1;
    };
  }, [request]);

  useFocusEffect(load);

  function loadMore() {
    const nextPage = list.page + 1;
    const requestId = requestIdRef.current;
    setLoadingMore(true);
    setLoadMoreFailed(false);

    request(nextPage)
      .then(({ items, pagination }) => {
        if (requestId !== requestIdRef.current) return;
        // A junção de páginas compara `id`, que aqui é o da propriedade.
        setList((current) => ({
          ...current,
          items: mergePropertyPages(
            current.items.map((unit) => ({ ...unit, id: unit.property.id })),
            items.map((unit) => ({ ...unit, id: unit.property.id })),
          ),
          total: pagination.totalItems,
          page: nextPage,
          pages: pagination.totalPages,
        }));
      })
      .catch(() => {
        if (requestId === requestIdRef.current) setLoadMoreFailed(true);
      })
      .finally(() => {
        if (requestId === requestIdRef.current) setLoadingMore(false);
      });
  }

  function apply(next) {
    setDraftFilters(next);
    setFilters(next);
  }

  // "Limpar busca" limpa a busca e os filtros, como na lista de propriedades.
  function clearSearch() {
    setSearch("");
    apply(EMPTY_FILTERS);
  }

  const chips = [];
  if (filters.status) {
    const option = STATUS_CHIPS.find((chip) => chip.key === filters.status);
    chips.push({ key: "status", label: `Situação: ${option.label}` });
  }
  if (filters.region) {
    const option = regionField.options.find((item) => item.value === filters.region);
    chips.push({ key: "region", label: `Região: ${option?.label ?? filters.region}` });
  }
  const isFiltering = Boolean(debouncedSearch) || chips.length > 0;

  function renderList() {
    if (list.state === "loading") {
      return <SkeletonList label="Carregando propriedades…" />;
    }

    if (list.state === "error") {
      return (
        <InlineAlert
          action={{ label: "Tentar novamente", onPress: load }}
          description="Verifique sua conexão e tente novamente."
          title="Não foi possível carregar as propriedades"
          tone={ALERT_TONES.WARNING}
        />
      );
    }

    if (list.total === 0) {
      return (
        <View style={styles.empty}>
          <Text style={styles.emptyTitle}>
            {isFiltering ? "Nenhuma propriedade encontrada" : "Nenhuma propriedade cadastrada ainda"}
          </Text>
          <Text style={styles.emptyDescription}>
            {isFiltering
              ? debouncedSearch
                ? `Não encontramos propriedades para “${debouncedSearch}”. Revise a busca ou limpe os filtros.`
                : "Não encontramos propriedades com esses filtros. Revise a busca ou limpe os filtros."
              : "Cadastre a primeira propriedade para começar a organizar a estrutura da rede."}
          </Text>
          {isFiltering ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Limpar busca"
              onPress={clearSearch}
              size={BUTTON_SIZES.LARGE}
            />
          ) : null}
        </View>
      );
    }

    return (
      <>
        {list.items.map((unit) => (
          <Unit key={unit.property.id} unit={unit} />
        ))}
        <Text accessibilityLiveRegion="polite" style={styles.summary}>
          {`Mostrando ${list.items.length} de ${list.total} ${list.total === 1 ? "hotel" : "hotéis"}`}
        </Text>
        {loadMoreFailed ? (
          <InlineAlert
            action={{ label: "Tentar novamente", onPress: loadMore }}
            description="Verifique sua conexão e tente novamente."
            title="Não foi possível carregar as propriedades"
            tone={ALERT_TONES.WARNING}
          />
        ) : hasMoreProperties(list.page, list.pages) ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={formatLoadMoreLabel(list.page, list.total)}
            loading={loadingMore}
            onPress={loadMore}
            size={BUTTON_SIZES.LARGE}
            style={styles.loadMore}
            textStyle={styles.loadMoreText}
          />
        ) : null}
      </>
    );
  }

  return (
    <View style={styles.card}>
      <Text accessibilityRole="header" style={styles.title}>
        Gestão por unidade
      </Text>
      <Text style={styles.description}>
        {`Cada hotel tem responsáveis próprios pela ${sectorName}.`}
      </Text>
      <SearchFilterBar
        appearance={SEARCH_FILTER_APPEARANCES.PILL}
        filtersVisible={filtersVisible}
        onChangeText={setSearch}
        onFilterPress={() => setFiltersVisible((visible) => !visible)}
        placeholder="Buscar propriedade"
        value={search}
        variant={SEARCH_FILTER_VARIANTS.PILL}
      />
      {filtersVisible ? (
        <FilterPanel
          applyLabel={formatPreviewLabel()}
          clearButtonStyle={BUTTON_STYLES.OUTLINE}
          clearLabel={formatClearFiltersLabel(draftFilters)}
          fields={[regionField]}
          fillApply
          leading={
            <ChipGroup
              label="Situação"
              onChange={(key) =>
                setDraftFilters((current) => ({ ...current, status: key === "all" ? "" : key }))
              }
              options={STATUS_CHIPS}
              value={draftFilters.status || "all"}
            />
          }
          onApply={() => {
            setFilters(draftFilters);
            setFiltersVisible(false);
          }}
          onChange={(key, value) => setDraftFilters((current) => ({ ...current, [key]: value }))}
          onClear={() => apply(EMPTY_FILTERS)}
          title="Filtrar propriedades"
          values={draftFilters}
        />
      ) : null}
      <FilterChips
        chips={chips}
        onClear={() => apply(EMPTY_FILTERS)}
        onRemove={(key) => apply({ ...filters, [key]: "" })}
      />
      {list.state === "ready" && list.items.some((unit) => unit.teamCount === null) ? (
        <InlineAlert
          icon="alert-triangle"
          style={styles.alert}
          title={TEAMS_UNAVAILABLE_TEXT}
          titleStyle={styles.alertText}
          tone={ALERT_TONES.WARNING}
        />
      ) : null}
      {renderList()}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  title: { ...typography.h6, ...fontVariants.inter.bold, color: colors.palette.grey[900] },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  unit: {
    paddingHorizontal: 14,
    paddingVertical: 12,
    gap: 8,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  unitName: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  unitRow: { flexDirection: "row", justifyContent: "space-between", gap: 12 },
  unitLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  unitValue: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "right",
    color: colors.palette.grey[900],
  },
  summary: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  loadMore: {
    alignSelf: "stretch",
    borderWidth: 1.5,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  loadMoreText: { ...typography.h6, ...fontVariants.inter.semiBold },
  empty: { paddingVertical: 16, gap: 8, alignItems: "center" },
  emptyTitle: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    textAlign: "center",
    color: colors.palette.grey[900],
  },
  emptyDescription: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  alert: { borderWidth: 0, borderRadius: 12 },
  alertText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.status.warningText,
  },
});
