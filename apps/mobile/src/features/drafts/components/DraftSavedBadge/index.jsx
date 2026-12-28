import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";
import { StyleSheet, Text, View } from "react-native";
import { SAVED_BADGE } from "../../draft-messages";

/**
 * Selo "Rascunho salvo" (componente Selo / Rascunho salvo da página da
 * SPEC-014; PROP 14.03 e 14.06). Quem decide quando aparece é o gancho
 * (`savedBadgeVisible`, FR-003).
 */
export default function DraftSavedBadge() {
  return (
    <View accessibilityLiveRegion="polite" accessible style={styles.badge}>
      <Icon color={colors.status.successText} name="check" size={14} />
      <Text style={styles.label}>{SAVED_BADGE}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: { flexDirection: "row", alignItems: "center", gap: 4 },
  label: { ...fontVariants.inter.medium, fontSize: 12, color: colors.status.successText },
});
