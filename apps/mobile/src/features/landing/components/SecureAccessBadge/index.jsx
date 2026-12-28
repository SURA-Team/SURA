import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

export default function SecureAccessBadge() {
  return (
    <View style={styles.container}>
      <Icon name="lock" size={12} color={colors.text.onBrand} />
      <Text style={styles.text}>Acesso seguro</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: colors.border.onDarkFaint,
    backgroundColor: colors.overlay.onDarkFill,
    borderRadius: 100,
    paddingVertical: 6,
    paddingHorizontal: 10,
  },
  text: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    color: colors.text.onDarkMuted,
  },
});
