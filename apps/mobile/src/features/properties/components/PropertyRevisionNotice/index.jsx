import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/** Aviso acima do formulário ao revisar sobre a versão atual (HIST 12.25). */
export default function PropertyRevisionNotice() {
  return (
    <View accessibilityLiveRegion="polite" style={styles.container}>
      <Icon color={colors.brand.deep} name="info" size={20} />
      <View style={styles.texts}>
        <Text style={styles.title}>Revise antes de salvar</Text>
        <Text style={styles.description}>
          Carregamos a versão mais nova e mantivemos as suas outras mudanças. Revise e salve de novo.
        </Text>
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
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 4 },
  title: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.deep,
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.deep,
  },
});
