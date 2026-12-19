import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import { colors, fontVariants } from "@/theme";
import { describeHistoryEntry, describeRecentMoment } from "../../history-presentation";
import HistoryErrorNotice from "../HistoryErrorNotice";
import HistoryEventIcon from "../HistoryEventIcon";

/** Itens do bloco: o campo `history` e a primeira página com `pageSize=5`. */
export const RECENT_HISTORY_SIZE = 5;

const SKELETON_ROWS = 3;

function RecentItem({ entry, subject, isFirst }) {
  const { title, icon } = describeHistoryEntry(entry, subject);

  return (
    <View style={[styles.item, !isFirst && styles.divided]}>
      <HistoryEventIcon name={icon} />
      <View style={styles.texts}>
        <Text style={styles.itemTitle}>{title}</Text>
        <Text style={styles.support}>{describeRecentMoment(entry, subject)}</Text>
      </View>
    </View>
  );
}

function RecentSkeleton() {
  return (
    <View
      accessibilityLabel="Carregando o histórico recente"
      accessibilityLiveRegion="polite"
      accessibilityRole="progressbar"
      accessibilityState={{ busy: true }}
    >
      {Array.from({ length: SKELETON_ROWS }, (_, index) => (
        <View importantForAccessibility="no-hide-descendants" key={index} style={styles.skeletonRow}>
          <View style={styles.skeletonIcon} />
          <View style={styles.skeletonTexts}>
            <View style={styles.skeletonTitle} />
            <View style={styles.skeletonSupport} />
          </View>
        </View>
      ))}
    </View>
  );
}

/**
 * Bloco "Histórico recente" dos detalhes da estrutura (HIST 12.01 a 12.06;
 * SPEC-012, história 3). Só mostra o que recebe: a permissão e a origem dos
 * itens são do detalhe, que não renderiza o bloco sem
 * `structures.history.read` (HIST 12.07).
 *
 * @param {string} subject `HISTORY_SUBJECTS`.
 * @param {object[]} [entries] itens `HistoryEntry`, do mais recente para o mais
 *   antigo. Ausente, sem `isLoading`, é o erro do HIST 12.06.
 * @param {boolean} [isLoading] os itens estão sendo lidos (HIST 12.05).
 * @param {() => void} onRetry lê os itens de novo, depois do erro.
 * @param {() => void} onShowAll abre o histórico completo.
 */
export default function RecentHistory({ subject, entries, isLoading = false, onRetry, onShowAll }) {
  function renderBody() {
    if (isLoading) return <RecentSkeleton />;
    if (!Array.isArray(entries)) {
      return (
        <HistoryErrorNotice
          message="Não foi possível carregar o histórico recente."
          onRetry={onRetry}
        />
      );
    }
    if (entries.length === 0) {
      return <Text style={styles.empty}>Nenhuma alteração registrada ainda.</Text>;
    }

    return (
      <>
        <View>
          {entries.slice(0, RECENT_HISTORY_SIZE).map((entry, index) => (
            <RecentItem entry={entry} isFirst={index === 0} key={entry.id} subject={subject} />
          ))}
        </View>
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label="Ver histórico completo"
          onPress={onShowAll}
          size={BUTTON_SIZES.LARGE}
          style={styles.button}
          textStyle={styles.buttonText}
        />
      </>
    );
  }

  return (
    <View style={styles.card}>
      <Text accessibilityRole="header" style={styles.title}>
        Histórico recente
      </Text>
      <Text style={styles.support}>Últimas mudanças.</Text>
      {renderBody()}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  support: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  item: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  divided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  texts: { flex: 1 },
  itemTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  empty: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  button: {
    minHeight: 48,
    borderWidth: 1.5,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  skeletonRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 14 },
  skeletonIcon: {
    width: 36,
    height: 36,
    borderRadius: 10,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  skeletonTexts: { flex: 1, gap: 8, overflow: "hidden" },
  skeletonTitle: {
    width: 200,
    maxWidth: "100%",
    height: 12,
    borderRadius: 4,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  skeletonSupport: {
    width: 130,
    height: 10,
    borderRadius: 4,
    backgroundColor: colors.wireframe.skeletonSoft,
  },
});
