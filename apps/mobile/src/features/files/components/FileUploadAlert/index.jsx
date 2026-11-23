import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/** Alerta de recusa ou falha do envio, como nos frames ARQ 02.5, 02.6 e 02.12. */
export default function FileUploadAlert({ title, description, style }) {
  return (
    <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={[styles.alert, style]}>
      <Icon color={colors.status.danger} name="alert-circle" size={18} />
      <View style={styles.texts}>
        <Text style={styles.title}>{title}</Text>
        {description ? <Text style={styles.description}>{description}</Text> : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  alert: {
    padding: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.status.dangerBorder,
    backgroundColor: colors.surface.default,
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
  },
  texts: { flex: 1, gap: 2 },
  title: { ...typography.p, ...fontVariants.inter.bold, color: colors.status.dangerText },
  description: { ...typography.small, ...fontVariants.inter.regular, color: colors.status.dangerText },
});
