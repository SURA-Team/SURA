import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Campo preenchido pelo escopo da permissão e sem edição (USR 02.7). Não abre
 * lista de opções, e o selo "Travado" e a nota dizem por quê — sem depender
 * só da cor esmaecida. `badge` troca o selo, como no campo "Indisponível" do
 * USR 19.17, que também não tem nota.
 */
export default function LockedField({ label, value, note, badge = "Travado" }) {
  return (
    <View style={styles.container}>
      <Text style={styles.label}>{label}</Text>
      <View
        accessibilityLabel={[`${label}: ${value}`, badge, note].filter(Boolean).join(". ")}
        accessibilityState={{ disabled: true }}
        accessible
        style={styles.field}
      >
        <Text numberOfLines={1} style={styles.value}>
          {value}
        </Text>
        <Text style={styles.lockedBadge}>{badge}</Text>
      </View>
      {note ? <Text style={styles.note}>{note}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 6 },
  // Mesmo rótulo do `TextField` e do `SelectField` vizinhos.
  label: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  field: {
    height: 46,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 8,
    backgroundColor: colors.status.neutralBackground,
  },
  value: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.muted,
  },
  lockedBadge: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.text.subtle,
  },
  note: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
});
