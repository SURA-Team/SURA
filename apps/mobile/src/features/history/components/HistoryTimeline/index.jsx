import { Fragment } from "react";
import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants } from "@/theme";
import { formatEventsCount, groupHistoryByDay } from "../../history-presentation";
import HistoryTimelineItem from "../HistoryTimelineItem";

const SKELETON_ROWS = 5;

/** Linha do tempo: um cartão por dia, com a contagem do que foi carregado nele. */
export default function HistoryTimeline({ entries, subject }) {
  return groupHistoryByDay(entries).map((group) => (
    <View key={group.key} style={styles.card}>
      <View style={styles.header}>
        <Text accessibilityRole="header" style={styles.day}>
          {group.label}
        </Text>
        <Text style={styles.count}>{formatEventsCount(group.entries.length)}</Text>
      </View>
      {group.entries.map((entry, index) => (
        <Fragment key={entry.id}>
          {index > 0 ? <View style={styles.divider} /> : null}
          <HistoryTimelineItem entry={entry} subject={subject} />
        </Fragment>
      ))}
    </View>
  ));
}

/** Carregando: um cartão com cinco linhas em esqueleto (HIST 12.14). */
export function HistoryTimelineSkeleton() {
  return (
    <View
      accessibilityLabel="Carregando o histórico…"
      accessibilityLiveRegion="polite"
      accessibilityRole="progressbar"
      accessibilityState={{ busy: true }}
      style={styles.skeleton}
    >
      <View importantForAccessibility="no-hide-descendants" style={styles.card}>
        {Array.from({ length: SKELETON_ROWS }, (_, index) => (
          <Fragment key={index}>
            {index > 0 ? <View style={styles.divider} /> : null}
            <View style={styles.skeletonRow}>
              <View style={styles.skeletonIcon} />
              <View style={styles.skeletonTexts}>
                <View style={styles.skeletonTitle} />
                <View style={styles.skeletonLine} />
              </View>
            </View>
          </Fragment>
        ))}
      </View>
      <Text style={styles.skeletonLabel}>Carregando o histórico…</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    paddingVertical: 8,
    paddingHorizontal: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  header: {
    minHeight: 32,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  day: { ...fontVariants.inter.bold, fontSize: 14, lineHeight: 20, color: colors.brand.deep },
  count: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  skeleton: { gap: 16 },
  skeletonRow: { minHeight: 64, flexDirection: "row", alignItems: "center", gap: 12 },
  skeletonIcon: {
    width: 36,
    height: 36,
    borderRadius: 10,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  skeletonTexts: { flex: 1, gap: 8 },
  skeletonTitle: {
    width: 200,
    maxWidth: "100%",
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  skeletonLine: {
    width: 130,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.wireframe.skeletonSoft,
  },
  skeletonLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
});
