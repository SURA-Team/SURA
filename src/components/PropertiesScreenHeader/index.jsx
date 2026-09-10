import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "../../theme";

export default function PropertiesScreenHeader({
  title = "Propriedades",
  subtitle = "Gerencie todas as propriedades cadastradas.",
}) {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>{title}</Text>
      <Text style={styles.subtitle}>{subtitle}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 2,
  },
  title: {
    ...typography.heading,
    ...fontVariants.montserrat.bold,
    color: colors.text.primary,
  },
  subtitle: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
});
