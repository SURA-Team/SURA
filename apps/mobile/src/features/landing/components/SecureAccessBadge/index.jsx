import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

export default function SecureAccessBadge() {
  return (
    <View style={styles.container}>
      <Icon name="lock" size={14} color={colors.text.onBrand} />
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
    borderRadius: 999,
    paddingVertical: 5,
    paddingHorizontal: 9,
  },
  text: {
    ...fontVariants.inter.medium,
    fontSize: 11,
    lineHeight: 14,
    color: colors.text.onDarkMuted,
  },
});
