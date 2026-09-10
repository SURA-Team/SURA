import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, spacing, typography } from "../../theme";

export default function AuthScreenHeader({ eyebrow, title, description }) {
  return (
    <View style={styles.container}>
      <Text style={styles.eyebrow}>{eyebrow}</Text>
      <Text style={styles.title}>{title}</Text>
      {description ? (
        <Text style={styles.description}>{description}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  eyebrow: {
    ...typography.label,
    ...fontVariants.montserrat.semiBold,
    color: colors.brand.eyebrow,
    marginBottom: 14,
  },
  title: {
    ...typography.title,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    marginBottom: spacing.sm,
  },
  description: {
    ...typography.body,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondary,
    marginBottom: spacing.xl,
  },
});
