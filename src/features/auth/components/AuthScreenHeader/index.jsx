import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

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
    ...typography.h2,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    marginBottom: 8,
  },
  description: {
    ...typography.p,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondary,
    marginBottom: 20,
  },
});
