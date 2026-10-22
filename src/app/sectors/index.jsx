import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FilterChips from "@/components/ui/FilterChips";
import FilterPanel from "@/components/ui/FilterPanel";
import Pagination from "@/components/ui/Pagination";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchFilterBar from "@/components/ui/SearchFilterBar";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import {
  findPageOutOfRange,
  hasActiveFilters,
} from "@/features/properties/property-list-filters";
import SectorList from "@/features/sectors/components/SectorList";
import SectorPresenceCard from "@/features/sectors/components/SectorPresenceCard";
import {
  EMPTY_SECTOR_FILTERS,
  SECTOR_FILTER_FIELDS,
  buildSectorFilterChips,
} from "@/features/sectors/sector-list-filters";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { deliverFile } from "@/services/files/deliver-file";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  SECTOR_PRESENCE_METRICS,
  exportSectorsReport,
  getSectorPresenceRanking,
  listSectors,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants, typography } from "@/theme";

// Seis por página, como o SET 01.
const PAGE_SIZE = 6;

// Quando a resposta não traz `Content-Disposition`.
const SECTORS_REPORT_FALLBACK_FILE_NAME = "relatorio-setores.csv";

/**
 * Lista de setores (TASK-ORG-006 e TASK-ORG-013; SET 01 a 01.9).
 *
 * Estados (seção 4.1 da especificação de UX/UI): carregando, preenchido,
 * vazio, nenhum resultado, erro de carregamento e sem permissão. O gráfico de
 * presença acompanha os estados da lista e some nos estados vazio, nenhum
 * resultado e erro (seção 6.1).
 */
export default function SectorsScreen() {
  const insets = useSafeAreaInsets();
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useUserPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.SECTORS_READ);
  const canCreate = permissions.includes(PERMISSIONS.SECTORS_CREATE);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_SECTOR_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_SECTOR_FILTERS);
  const [response, setResponse] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [metric, setMetric] = useState(SECTOR_PRESENCE_METRICS.PROPERTIES);
  const [ranking, setRanking] = useState(null);
  const [rankingError, setRankingError] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [exportResult, setExportResult] = useState(null);

  // Recarrega a cada foco: ao voltar do cadastro ou da edição, a lista mostra o
  // que foi salvo. "Tentar novamente" chama o mesmo carregamento.
  const loadList = useCallback(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    setLoadState("loading");

    listSectors({
      page,
      pageSize: PAGE_SIZE,
      search: debouncedSearch,
      filters: appliedFilters,
    })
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
  }, [appliedFilters, canRead, debouncedSearch, page, permissionsLoaded]);

  useFocusEffect(loadList);

  // O gráfico ignora busca e filtros: compara a rede inteira.
  useEffect(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;

    getSectorPresenceRanking({ metric })
      .then((nextRanking) => {
        if (isMounted) setRanking(nextRanking);
      })
      .catch(() => {
        if (isMounted) setRankingError(true);
      });

    return () => {
      isMounted = false;
    };
  }, [canRead, metric, permissionsLoaded]);

  // Limpa antes de carregar, para não misturar barras e rótulo de métricas.
  function handleMetricChange(nextMetric) {
    setRanking(null);
    setRankingError(false);
    setMetric(nextMetric);
  }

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
    applyFilters(EMPTY_SECTOR_FILTERS);
  }

  // "Limpar busca" limpa a busca e os filtros (decisão de 2026-10-08, seção
  // 4.1 da especificação).
  function handleClearSearch() {
    setSearch("");
    applyFilters(EMPTY_SECTOR_FILTERS);
  }

  // Mesma busca e filtros da lista, sem paginação. O CSV vem na resposta da
  // requisição autenticada e é entregue daqui, sem navegar até a rota nem pôr
  // token em URL (ADR-018).
  async function handleExport() {
    if (isExporting) return;

    setIsExporting(true);
    try {
      const report = await exportSectorsReport({
        search: debouncedSearch,
        filters: appliedFilters,
      });
      await deliverFile({
        bytes: report.bytes,
        fileName: report.fileName ?? SECTORS_REPORT_FALLBACK_FILE_NAME,
        mimeType: "text/csv",
        uti: "public.comma-separated-values-text",
        dialogTitle: "Relatório de setores",
      });
      setExportResult({ done: true });
    } catch (error) {
      // Sessão encerrada: o app já foi para o login.
      if (error?.code !== "SESSION_ENDED") setExportResult({ error: true });
    } finally {
      setIsExporting(false);
    }
  }

  // Sem pilha (o menu usa `replace`), o voltar do Android vai para a home.
  const handleHardwareBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/home");
    return true;
  }, []);

  useHardwareBack(handleHardwareBack);

  // A consulta das permissões que falhou é erro, não falta de permissão.
  const isForbidden =
    (permissionsLoaded && !permissionsFailed && !canRead) || loadState === "forbidden";
  const isFiltering = Boolean(debouncedSearch) || hasActiveFilters(appliedFilters);
  const isEmpty =
    loadState === "ready" && response?.pagination.totalItems === 0 && !isFiltering;
  const isWithoutResults =
    loadState === "ready" && response?.pagination.totalItems === 0 && isFiltering;
  const hasError = permissionsFailed || loadState === "error";
  const showChart = permissionsLoaded && !hasError && !isEmpty && !isWithoutResults;

  const exportModal = exportResult?.error
    ? {
        iconName: "error",
        title: "Não foi possível exportar",
        description: "Tente novamente em alguns instantes.",
      }
    : {
        // Seção 5.3 das Mensagens de Estrutura Organizacional, que não repete os
        // filtros.
        iconName: "confirmed",
        title: "Relatório de setores baixado.",
        description: "",
      };

  function renderContent() {
    if (hasError) {
      return (
        <StateCard
          action={{
            label: "Tentar novamente",
            onPress: permissionsFailed ? reloadPermissions : loadList,
          }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar os setores"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (!permissionsLoaded || loadState === "loading") {
      return <SkeletonList label="Carregando setores…" />;
    }

    if (isEmpty) {
      return (
        <StateCard
          action={
            canCreate
              ? {
                  label: "Adicionar setor",
                  onPress: () => router.push("/sectors/new"),
                  primary: true,
                }
              : undefined
          }
          description="Cadastre o primeiro setor para começar a organizar a estrutura da rede."
          icon="sector"
          title="Nenhum setor cadastrado ainda"
        />
      );
    }

    if (isWithoutResults) {
      return (
        <StateCard
          action={{ label: "Limpar busca", onPress: handleClearSearch }}
          description={
            debouncedSearch
              ? `Não encontramos setores para “${debouncedSearch}”. Revise a busca ou limpe os filtros.`
              : "Não encontramos setores com esses filtros. Revise a busca ou limpe os filtros."
          }
          icon="search-minus"
          title="Nenhum setor encontrado"
        />
      );
    }

    return (
      <>
        <SectorList
          onPress={(sector) => router.push(`/sectors/${sector.id}`)}
          sectors={response.items}
        />
        <Pagination {...response.pagination} itemLabel="setores" onPageChange={setPage} />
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
        <ScreenHeader
          subtitle="Veja em quantos hotéis ou sedes cada setor está presente."
          title="Setores"
        />

        {isForbidden ? (
          // SET 01.6: sem a permissão de leitura, nem busca nem filtros.
          <StateCard
            action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
            description="Fale com um administrador para liberar a visualização de setores."
            icon="lock"
            title="Você não tem acesso a esta área"
          />
        ) : (
          <>
            {showChart ? (
              <SectorPresenceCard
                hasError={rankingError}
                metric={metric}
                onMetricChange={handleMetricChange}
                ranking={ranking}
              />
            ) : null}

            <SearchFilterBar
              filtersVisible={filtersVisible}
              onChangeText={handleSearchChange}
              onFilterPress={() => setFiltersVisible((visible) => !visible)}
              placeholder="Buscar setor"
              value={search}
            />
            {filtersVisible ? (
              <FilterPanel
                fields={SECTOR_FILTER_FIELDS}
                onApply={() => {
                  applyFilters(draftFilters);
                  setFiltersVisible(false);
                }}
                onChange={(key, value) =>
                  setDraftFilters((current) => ({ ...current, [key]: value }))
                }
                onClear={handleClearFilters}
                title="Filtrar setores"
                values={draftFilters}
              />
            ) : null}
            <FilterChips
              chips={buildSectorFilterChips(appliedFilters)}
              onClear={handleClearFilters}
              onRemove={(key) => applyFilters({ ...appliedFilters, [key]: "" })}
            />

            <View style={styles.topActions}>
              {/* SET 01.3: no estado vazio o botão fica dentro do cartão. */}
              {canCreate && !isEmpty ? (
                <Button
                  iconLeft="plus"
                  iconSize={16}
                  label="Adicionar setor"
                  onPress={() => router.push("/sectors/new")}
                  size={BUTTON_SIZES.LARGE}
                  style={styles.actionButton}
                  textStyle={styles.actionText}
                />
              ) : null}
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                iconLeft="download"
                iconSize={18}
                label="Exportar relatório"
                loading={isExporting}
                onPress={handleExport}
                size={BUTTON_SIZES.LARGE}
                style={styles.actionButton}
                textStyle={styles.actionText}
              />
            </View>

            <Text style={styles.sectionTitle}>Todos os setores</Text>

            {renderContent()}
          </>
        )}
      </KeyboardAwareScrollView>

      <AppModal
        description={exportModal.description}
        iconName={exportModal.iconName}
        onRequestClose={() => setExportResult(null)}
        primaryAction={{ label: "Fechar" }}
        title={exportModal.title}
        visible={Boolean(exportResult)}
      />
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
  topActions: { gap: 12 },
  actionButton: { borderRadius: 12 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  sectionTitle: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    marginTop: 8,
    color: colors.text.primary,
  },
});
