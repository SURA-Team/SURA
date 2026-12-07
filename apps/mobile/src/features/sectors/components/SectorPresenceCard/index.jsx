import { ScrollView, StyleSheet, Text, View } from "react-native";
import Loading from "@/components/ui/Loading";
import ProgressBar from "@/components/ui/ProgressBar";
import SegmentedControl from "@/components/ui/SegmentedControl";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  formatCollaboratorsCount,
  formatSectorPropertiesCount,
  isHeadquartersOnly,
} from "@/features/sectors/sector-presentation";
import { SECTOR_PRESENCE_METRICS } from "@/services/sectors/sectors-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

// Linhas de altura fixa: a área visível do gráfico é a de 6 linhas, e o resto
// fica na rolagem.
const ROW_HEIGHT = 28;
const ROW_GAP = 12;
const VISIBLE_ROWS = 6;

const METRIC_OPTIONS = [
  { label: "Propriedades", value: SECTOR_PRESENCE_METRICS.PROPERTIES },
  { label: "Colaboradores", value: SECTOR_PRESENCE_METRICS.COLLABORATORS },
];

const HOTEL_SERIES = {
  label: "Hotéis",
  bar: colors.chart.primary,
  text: colors.chart.primaryText,
};
const HEADQUARTERS_SERIES = {
  label: "Sedes",
  bar: colors.chart.secondary,
  text: colors.chart.secondaryText,
};

// `presence` é uma lista (ADR-017). Só a presença exclusiva em sedes usa a série
// das sedes; a cor de um setor presente nos dois tipos não está definida nos
// frames, e ele fica na série dos hotéis.
function seriesOf(metric, item) {
  return metric === SECTOR_PRESENCE_METRICS.PROPERTIES &&
    isHeadquartersOnly(item.presence)
    ? HEADQUARTERS_SERIES
    : HOTEL_SERIES;
}

function Legend() {
  return (
    <View style={styles.legend}>
      {[HOTEL_SERIES, HEADQUARTERS_SERIES].map((series) => (
        <View key={series.label} style={styles.legendItem}>
          <View style={[styles.legendDot, { backgroundColor: series.bar }]} />
          <Text style={styles.legendText}>{series.label}</Text>
        </View>
      ))}
    </View>
  );
}

function formatValue(metric, item) {
  return metric === SECTOR_PRESENCE_METRICS.COLLABORATORS
    ? formatCollaboratorsCount(item.value)
    : formatSectorPropertiesCount(item.value, item.presence);
}

/**
 * Gráfico de alcance dos setores. Só desenha: o ranking vem de quem usa, e
 * `ranking` é `null` enquanto carrega.
 */
export default function SectorPresenceCard({
  metric,
  ranking,
  hasError = false,
  onMetricChange,
}) {
  const leader = ranking?.items[0];
  // PENDENTE UX/UI (SPEC-006, plano, "Pendências", item 6): com o Serviço de
  // Usuários fora do ar, `max` vem nulo; as barras ficam vazias, sem número e
  // sem "Maior alcance" (D8), até a UX/UI confirmar a apresentação.
  const withoutCounts = ranking?.max === null;

  function renderContent() {
    if (hasError) {
      return (
        <Text style={styles.feedbackText}>
          Não foi possível carregar a comparação.
        </Text>
      );
    }

    if (!ranking) {
      return (
        <View style={styles.loading}>
          <Loading accessibilityLabel="Carregando a comparação" />
        </View>
      );
    }

    if (ranking.items.length === 0) {
      return (
        <Text style={styles.feedbackText}>Nenhum setor ativo para comparar.</Text>
      );
    }

    return (
      <>
        {withoutCounts ? null : (
          <StatusBadge
            accessibilityLabel={`Maior alcance: ${formatValue(ranking.metric, leader)}, ${leader.name}`}
            background={colors.surface.tintStrong}
            color={colors.brand.primary}
            label={`Maior alcance: ${formatValue(ranking.metric, leader)}`}
            style={styles.leaderBadge}
          />
        )}

        {ranking.metric === SECTOR_PRESENCE_METRICS.PROPERTIES ? <Legend /> : null}

        <ScrollView
          accessibilityLabel="Setores comparados"
          contentContainerStyle={styles.rows}
          nestedScrollEnabled
          style={styles.rowsViewport}
        >
          {ranking.items.map((item) => {
            const series = seriesOf(ranking.metric, item);

            return (
              <View key={item.id} style={styles.row}>
                <View style={styles.rowText}>
                  <Text numberOfLines={1} style={styles.rowName}>
                    {item.name}
                  </Text>
                  {item.value === null ? null : (
                    <Text style={[styles.rowValue, { color: series.text }]}>
                      {formatValue(ranking.metric, item)}
                    </Text>
                  )}
                </View>
                <ProgressBar
                  color={series.bar}
                  max={ranking.max}
                  value={item.value}
                />
              </View>
            );
          })}
        </ScrollView>
      </>
    );
  }

  return (
    <View style={styles.card}>
      <View style={styles.heading}>
        <Text style={styles.title}>Presença nos hotéis e sedes</Text>
        <Text style={styles.description}>
          Compare onde cada setor está presente.
        </Text>
      </View>

      <SegmentedControl
        accessibilityLabel="Comparar setores por"
        onChange={onMetricChange}
        options={METRIC_OPTIONS}
        value={metric}
      />

      {renderContent()}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 15,
    gap: 14,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 17,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  heading: { gap: 4 },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.primary,
  },
  description: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  leaderBadge: { alignSelf: "flex-start" },
  legend: { flexDirection: "row", gap: 16 },
  legendItem: { flexDirection: "row", alignItems: "center", gap: 6 },
  legendDot: { width: 10, height: 10, borderRadius: 5 },
  legendText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.text.subtle,
  },
  rowsViewport: {
    maxHeight: VISIBLE_ROWS * ROW_HEIGHT + (VISIBLE_ROWS - 1) * ROW_GAP,
  },
  rows: { gap: ROW_GAP },
  row: { height: ROW_HEIGHT, justifyContent: "space-between" },
  rowText: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  rowName: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    flex: 1,
    color: colors.text.primary,
  },
  rowValue: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
  },
  loading: { minHeight: 180, alignItems: "center", justifyContent: "center" },
  feedbackText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    paddingVertical: 16,
    color: colors.text.subtle,
    textAlign: "center",
  },
});
