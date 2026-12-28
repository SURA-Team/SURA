import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";
import { describeHistoryEntry } from "../../history-presentation";
import HistoryEventIcon from "../HistoryEventIcon";

/**
 * Campo alterado: o rótulo, o valor anterior e o novo (frame "Mudança" do HIST
 * 12.08). A foto e o campo desconhecido têm só o rótulo.
 */
function ChangeBox({ change }) {
  const hasValues = change.after !== undefined;

  return (
    <View
      accessibilityLabel={
        hasValues ? `${change.label}: de ${change.before} para ${change.after}` : change.label
      }
      accessible
      style={styles.change}
    >
      <Text style={styles.changeLabel}>{change.label.toUpperCase()}</Text>
      {hasValues ? (
        <>
          <Text style={styles.changeBefore}>{change.before}</Text>
          <View style={styles.changeAfterRow}>
            <View style={styles.changeArrow}>
              <Icon color={colors.brand.deep} name="arrow-right" size={16} />
            </View>
            <Text style={styles.changeAfter}>{change.after}</Text>
          </View>
        </>
      ) : null}
    </View>
  );
}

/**
 * Item da linha do tempo do histórico (HIST 12.08 a 12.10 e PROP 09.30): ícone,
 * o que foi feito, quem e quando, motivo e os campos alterados, abertos em "Ver o
 * que mudou (N)".
 *
 * @param {object} entry `HistoryEntry` do contrato.
 * @param {string} subject `HISTORY_SUBJECTS`.
 */
export default function HistoryTimelineItem({ entry, subject }) {
  const [isOpen, setIsOpen] = useState(false);
  const item = describeHistoryEntry(entry, subject);
  const toggleLabel = isOpen ? "Ocultar o que mudou" : `Ver o que mudou (${item.changes.length})`;

  return (
    <View style={styles.item}>
      <HistoryEventIcon name={item.icon} />
      <View style={styles.texts}>
        <Text style={styles.title}>{item.title}</Text>
        <Text style={styles.byline}>{item.byline}</Text>
        {item.reason ? <Text style={styles.reason}>{item.reason}</Text> : null}
        {isOpen
          ? item.changes.map((change, index) => (
              <ChangeBox change={change} key={`${change.field}-${index}`} />
            ))
          : null}
        {item.changes.length > 0 ? (
          <Pressable
            accessibilityLabel={`${toggleLabel}: ${item.title}`}
            accessibilityRole="button"
            accessibilityState={{ expanded: isOpen }}
            hitSlop={{ top: 12, bottom: 13, left: 4, right: 4 }}
            onPress={() => setIsOpen((current) => !current)}
            style={({ pressed }) => [styles.toggle, pressed && styles.pressed]}
          >
            <Text style={styles.toggleText}>{toggleLabel}</Text>
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  item: { flexDirection: "row", alignItems: "flex-start", gap: 12, paddingVertical: 12 },
  texts: { flex: 1, minWidth: 0, gap: 4 },
  title: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  byline: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  reason: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  change: {
    gap: 4,
    paddingVertical: 10,
    paddingHorizontal: 12,
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  changeLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  changeBefore: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  changeAfterRow: { flexDirection: "row", alignItems: "flex-start", gap: 6 },
  // Centraliza a seta de 16 na primeira linha do texto.
  changeArrow: { height: 19, justifyContent: "center" },
  changeAfter: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.deep,
  },
  toggle: { alignSelf: "flex-start" },
  toggleText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.7 },
});
