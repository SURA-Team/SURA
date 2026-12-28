import { ScrollView, StyleSheet, Text, useWindowDimensions, View } from "react-native";
import Loading from "@/components/ui/Loading";
import ProgressBar from "@/components/ui/ProgressBar";
import SegmentedControl, { SEGMENTED_CONTROL_APPEARANCES } from "@/components/ui/SegmentedControl";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  formatCollaboratorsCount,
  formatSectorPropertiesCount,
} from "@/features/sectors/sector-presentation";
import { SECTOR_PRESENCE_METRICS } from "@/services/sectors/sectors-service";
import { colors, fontVariants, typography } from "@/theme";

// A área visível do gráfico é a de 6 linhas, e o resto fica na rolagem. Só o
// texto da linha cresce com a letra do sistema.
const ROW_TEXT_HEIGHT = 19;
const ROW_BAR_GAP = 6;
const ROW_BAR_HEIGHT = 6;
const ROW_GAP = 12;
const VISIBLE_ROWS = 6;

function rowsViewportHeight(fontScale) {
  const rowHeight = ROW_TEXT_HEIGHT * fontScale + ROW_BAR_GAP + ROW_BAR_HEIGHT;
  return Math.ceil(VISIBLE_ROWS * rowHeight + (VISIBLE_ROWS - 1) * ROW_GAP);
}

const METRIC_OPTIONS = [
  { label: "Propriedades", value: SECTOR_PRESENCE_METRICS.PROPERTIES },
  { label: "Colaboradores", value: SECTOR_PRESENCE_METRICS.COLLABORATORS },
];

function formatValue(metric, item) {
  return metric === SECTOR_PRESENCE_METRICS.COLLABORATORS
    ? formatCollaboratorsCount(item.value)
    : formatSectorPropertiesCount(item.value, item.presence);
}

/**
 * Gráfico de presença dos setores (SET 06.01). Só desenha: o ranking vem de quem
 * usa, e `ranking` é `null` enquanto carrega.
 */
export default function SectorPresenceCard({
  metric,
  ranking,
  hasError = false,
  onMetricChange,
}) {
  const { fontScale } = useWindowDimensions();
  const leader = ranking?.items[0];
  // DEC-029 q4 (item 6 do plano da SPEC-006): com o Serviço de Usuários fora
  // do ar, `max` vem nulo; as barras ficam vazias, sem número e sem "Maior
  // presença" (D8).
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
            accessibilityLabel={`Maior presença: ${formatValue(ranking.metric, leader)}, ${leader.name}`}
            background={colors.surface.tintStrong}
            color={colors.brand.primary}
            label={`Maior presença: ${formatValue(ranking.metric, leader)}`}
            style={styles.leaderBadge}
            textStyle={styles.leaderBadgeText}
          />
        )}

        <ScrollView
          accessibilityLabel="Setores comparados"
          contentContainerStyle={styles.rows}
          nestedScrollEnabled
          style={{ maxHeight: rowsViewportHeight(fontScale) }}
        >
          {ranking.items.map((item) => (
            <View key={item.id} style={styles.row}>
              <View style={styles.rowText}>
                <Text numberOfLines={1} style={styles.rowName}>
                  {item.name}
                </Text>
                {item.value === null ? null : (
                  <Text style={styles.rowValue}>{formatValue(ranking.metric, item)}</Text>
                )}
              </View>
              <ProgressBar
                color={colors.chart.primary}
                max={ranking.max}
                style={styles.track}
                value={item.value}
              />
            </View>
          ))}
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
        appearance={SEGMENTED_CONTROL_APPEARANCES.SOFT}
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
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  heading: { gap: 4 },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  leaderBadge: {
    alignSelf: "flex-start",
    minHeight: 20,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
  },
  leaderBadgeText: { fontSize: 11, lineHeight: 16 },
  rows: { gap: ROW_GAP },
  row: { gap: ROW_BAR_GAP },
  rowText: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  rowName: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: ROW_TEXT_HEIGHT,
    color: colors.palette.grey[900],
  },
  rowValue: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: ROW_TEXT_HEIGHT,
    color: colors.chart.primaryText,
  },
  track: { height: ROW_BAR_HEIGHT, backgroundColor: colors.palette.grey[100] },
  loading: { minHeight: 180, alignItems: "center", justifyContent: "center" },
  feedbackText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    paddingVertical: 16,
    color: colors.text.subtle,
    textAlign: "center",
  },
});
