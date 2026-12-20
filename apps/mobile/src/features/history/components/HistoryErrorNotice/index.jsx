import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/** Falha numa caixa vermelha clara, com nova tentativa (HIST 12.06, HIST 12.21 e PROP 09.35). */
export default function HistoryErrorNotice({ message, onRetry }) {
  return (
    <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.container}>
      <Icon color={colors.wireframe.errorText} name="alert-circle" size={20} />
      <View style={styles.texts}>
        <Text style={styles.message}>{message}</Text>
        <Pressable
          accessibilityRole="button"
          hitSlop={{ top: 12, bottom: 13, left: 4, right: 12 }}
          onPress={onRetry}
          style={({ pressed }) => [styles.action, pressed && styles.pressed]}
        >
          <Text style={styles.actionText}>Tentar novamente</Text>
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingVertical: 12,
    paddingHorizontal: 14,
    borderRadius: 12,
    backgroundColor: colors.palette.red[50],
  },
  texts: { flex: 1, gap: 4 },
  message: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.wireframe.errorText,
  },
  action: { alignSelf: "flex-start" },
  actionText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.7 },
});
