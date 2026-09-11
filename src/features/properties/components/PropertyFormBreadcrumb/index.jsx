import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

export default function PropertyFormBreadcrumb({ onPressRoot }) {
  return (
    <View style={styles.container}>
      <Pressable
        accessibilityRole="link"
        hitSlop={6}
        onPress={onPressRoot}
        style={({ pressed }) => pressed && styles.pressed}
      >
        <Text style={styles.root}>Propriedades</Text>
      </Pressable>

      <Icon color={colors.text.subtle} name="chevron-right" size={10} />

      <Text accessibilityRole="header" style={styles.current}>
        Adicionar propriedade
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  root: {
    ...typography.small,
    ...fontVariants.inter.medium,
    fontSize: 13,
    color: colors.text.subtle,
  },
  current: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    color: colors.brand.deep,
  },
  pressed: { opacity: 0.6 },
});
