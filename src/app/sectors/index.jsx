import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FilterPanel from "@/components/ui/FilterPanel";
import Loading from "@/components/ui/Loading";
import Pagination from "@/components/ui/Pagination";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchFilterBar from "@/components/ui/SearchFilterBar";
import SectorList from "@/features/sectors/components/SectorList";
import SectorPresenceCard from "@/features/sectors/components/SectorPresenceCard";
import useHardwareBack from "@/hooks/useHardwareBack";
import { deliverFile } from "@/services/files/deliver-file";
import {
  SECTOR_PRESENCE_METRICS,
  SECTOR_PRESENCE_OPTIONS,
  SECTOR_TYPE_OPTIONS,
  exportSectorsReport,
  getSectorPresenceRanking,
  listSectors,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants, typography } from "@/theme";

const EMPTY_FILTERS = Object.freeze({ presence: "", type: "" });

// Quando a resposta não traz `Content-Disposition`.
const SECTORS_REPORT_FALLBACK_FILE_NAME = "relatorio-setores.csv";

const FILTER_FIELDS = [
  {
    key: "presence",
    label: "Presente em",
    placeholder: "Todas as propriedades",
    options: [{ label: "Todas as propriedades", value: "" }, ...SECTOR_PRESENCE_OPTIONS],
  },
  {
    key: "type",
    label: "Tipo do setor",
    placeholder: "Todos os tipos",
    options: [{ label: "Todos os tipos", value: "" }, ...SECTOR_TYPE_OPTIONS],
  },
];

export default function SectorsScreen() {
  const insets = useSafeAreaInsets();
  const [page, setPage] = useState(1);
  const [response, setResponse] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const [search, setSearch] = useState("");
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_FILTERS);
  const [metric, setMetric] = useState(SECTOR_PRESENCE_METRICS.PROPERTIES);
  const [ranking, setRanking] = useState(null);
  const [rankingError, setRankingError] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [exportResult, setExportResult] = useState(null);

  // A cada foco, para mostrar o que acabou de ser cadastrado.
  useFocusEffect(
    useCallback(() => {
      let isMounted = true;
      setIsLoading(true);
      setLoadError(false);

      listSectors({ page, search, filters: appliedFilters })
        .then((nextResponse) => {
          if (isMounted) setResponse(nextResponse);
        })
        .catch(() => {
          if (isMounted) setLoadError(true);
        })
        .finally(() => {
          if (isMounted) setIsLoading(false);
        });

      return () => {
        isMounted = false;
      };
    }, [appliedFilters, page, search]),
  );

  // O gráfico ignora busca e filtros: compara a rede inteira.
  useEffect(() => {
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
  }, [metric]);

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

  function handleFilterChange(key, value) {
    setDraftFilters((current) => ({ ...current, [key]: value }));
  }

  function handleClearFilters() {
    setDraftFilters(EMPTY_FILTERS);
    setAppliedFilters(EMPTY_FILTERS);
    setPage(1);
  }

  function handleApplyFilters() {
    setAppliedFilters({ ...draftFilters });
    setPage(1);
  }

  // Mesma busca e filtros da lista, sem paginação. O CSV vem na resposta da
  // requisição autenticada e é entregue daqui, sem navegar até a rota nem pôr
  // token em URL (ADR-018).
  async function handleExport() {
    if (isExporting) return;

    setIsExporting(true);
    try {
      const report = await exportSectorsReport({
        search,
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

        <SectorPresenceCard
          hasError={rankingError}
          metric={metric}
          onMetricChange={handleMetricChange}
          ranking={ranking}
        />

        <SearchFilterBar
          filtersVisible={filtersVisible}
          onChangeText={handleSearchChange}
          onFilterPress={() => setFiltersVisible((visible) => !visible)}
          placeholder="Buscar setor"
          value={search}
        />
        {filtersVisible && (
          <FilterPanel
            fields={FILTER_FIELDS}
            onApply={handleApplyFilters}
            onChange={handleFilterChange}
            onClear={handleClearFilters}
            title="Filtrar setores"
            values={draftFilters}
          />
        )}

        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          iconLeft="download"
          iconSize={18}
          label="Exportar relatório"
          loading={isExporting}
          onPress={handleExport}
          size={BUTTON_SIZES.LARGE}
          style={styles.exportButton}
        />

        <Text style={styles.sectionTitle}>Todos os setores</Text>

        {isLoading ? (
          <View style={styles.loadingContainer}>
            <Loading accessibilityLabel="Carregando setores" />
          </View>
        ) : loadError || !response ? (
          <View style={styles.loadingContainer}>
            <Text style={styles.errorText}>
              Não foi possível carregar os setores. Tente novamente em alguns
              instantes.
            </Text>
          </View>
        ) : (
          <>
            <SectorList sectors={response.items} />
            <Pagination
              {...response.pagination}
              itemLabel="setores"
              onPageChange={setPage}
            />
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
  exportButton: { borderRadius: 12 },
  sectionTitle: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    marginTop: 8,
    color: colors.text.primary,
  },
  loadingContainer: {
    minHeight: 260,
    alignItems: "center",
    justifyContent: "center",
  },
  errorText: {
    ...typography.body,
    ...fontVariants.montserrat.regular,
    color: colors.status.dangerText,
    textAlign: "center",
  },
});
