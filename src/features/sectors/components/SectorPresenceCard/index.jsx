import { StyleSheet, Text, View } from "react-native";
import Loading from "@/components/ui/Loading";
import ProgressBar from "@/components/ui/ProgressBar";
import SegmentedControl from "@/components/ui/SegmentedControl";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  formatCollaboratorsCount,
  formatSectorPropertiesCount,
} from "@/features/sectors/sector-presentation";
import { SECTOR_PRESENCE_METRICS } from "@/services/sectors/sectors-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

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
 * Gráfico de barras com o alcance dos setores, por propriedades ou por
 * colaboradores.
 *
 * Só desenha: quem usa busca o ranking (`getSectorPresenceRanking`) e troca a
 * métrica em `onMetricChange`.
 *
 * @param {{ metric: string, max: number, items: object[] } | null} ranking
 *   `null` enquanto carrega.
 * @param {boolean} [hasError] a última busca falhou.
 */
export default function SectorPresenceCard({
  metric,
  ranking,
  hasError = false,
  onMetricChange,
}) {
  const leader = ranking?.items[0];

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
        <StatusBadge
          accessibilityLabel={`Maior alcance: ${formatValue(ranking.metric, leader)}, ${leader.name}`}
          background={colors.surface.tintStrong}
          color={colors.brand.primary}
          label={`Maior alcance: ${formatValue(ranking.metric, leader)}`}
          style={styles.leaderBadge}
        />

        <View style={styles.rows}>
          {ranking.items.map((item) => (
            <View key={item.id} style={styles.row}>
              <View style={styles.rowText}>
                <Text numberOfLines={1} style={styles.rowName}>
                  {item.name}
                </Text>
                <Text style={styles.rowValue}>
                  {formatValue(ranking.metric, item)}
                </Text>
              </View>
              <ProgressBar max={ranking.max} value={item.value} />
            </View>
          ))}
        </View>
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
  rows: { gap: 12 },
  row: { gap: 6 },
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
    color: colors.brand.primary,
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
