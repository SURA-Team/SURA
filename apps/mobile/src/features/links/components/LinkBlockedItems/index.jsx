import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Corpo dos pop-ups de retirada bloqueada (VINC 08.20 e 08.41): um cartão com
 * uma linha por propriedade ou cargo que impediu a retirada, o que sobrar em
 * `more` e a nota dos convites abaixo. Vai no `children` do `AppModal`.
 *
 * @param {{ key: string, title: string, detail?: string | null }[]} items
 * @param {string} icon "building" nas propriedades, "briefcase" nos cargos.
 */
export default function LinkBlockedItems({ items = [], icon, more, note }) {
  return (
    <View style={styles.wrapper}>
      {items.length > 0 ? (
        <View accessibilityRole="list" style={styles.card}>
          {items.map((item, index) => (
            <View
              key={item.key}
              style={[styles.row, index > 0 && styles.rowDivider]}
              testID="blocked-item"
            >
              <View style={styles.iconBox}>
                <Icon color={colors.brand.primary} name={icon} size={18} />
              </View>
              <View style={styles.texts}>
                <Text style={styles.title}>{item.title}</Text>
                {item.detail ? <Text style={styles.detail}>{item.detail}</Text> : null}
              </View>
            </View>
          ))}
        </View>
      ) : null}
      {more ? <Text style={styles.note}>{more}</Text> : null}
      {note ? <Text style={styles.note}>{note}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { gap: 12, alignSelf: "stretch" },
  card: {
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 12,
    paddingHorizontal: 12,
  },
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  rowDivider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  iconBox: {
    width: 36,
    height: 36,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 2 },
  title: { ...fontVariants.inter.semiBold, fontSize: 15, color: colors.palette.grey[900] },
  detail: { ...fontVariants.inter.regular, fontSize: 13, color: colors.palette.grey[600] },
  note: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 18,
    textAlign: "center",
    color: colors.palette.grey[600],
  },
});
