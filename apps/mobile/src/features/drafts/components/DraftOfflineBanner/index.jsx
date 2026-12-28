import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";
import { StyleSheet, Text, View } from "react-native";
import { OFFLINE } from "../../draft-messages";

/**
 * Faixa "Sem internet" do cadastro com rascunho (PROP 14.10). Some sozinha
 * quando a conexão volta (SPEC-014, FR-020).
 */
export default function DraftOfflineBanner() {
  return (
    <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.banner}>
      <Icon color={colors.surface.default} name="wifi-off" size={18} />
      <Text style={styles.text}>{OFFLINE}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.grey[700],
  },
  text: { ...fontVariants.inter.regular, fontSize: 13, lineHeight: 18, color: colors.surface.default, flex: 1 },
});
