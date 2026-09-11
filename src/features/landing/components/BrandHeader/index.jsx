import { StyleSheet, Text, View } from "react-native";
import Logo from "@/components/ui/Logo";
import SecureAccessBadge from "@/features/landing/components/SecureAccessBadge";
import { colors, fontVariants, typography } from "@/theme";

export default function BrandHeader({ showSecureAccess = false }) {
  return (
    <View style={styles.container}>
      <View style={styles.brand}>
        <Logo style={styles.icon} />

        <View style={styles.textContainer}>
          <Text style={styles.name}>S.U.R.A.</Text>
          <Text style={styles.subtitle}>Rede Andrade</Text>
        </View>
      </View>

      {showSecureAccess && <SecureAccessBadge />}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    width: "100%",
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  brand: {
    flexDirection: "row",
    alignItems: "center",
  },
  icon: {
    width: 38,
    height: 45,
    marginRight: 15,
  },
  textContainer: {
    alignItems: "center",
  },
  name: {
    ...typography.h2,
    ...fontVariants.montserrat.bold,
    color: colors.text.onBrandSoft,
    marginRight: 13,
  },
  subtitle: {
    ...typography.h6,
    ...fontVariants.montserrat.regular,
    color: colors.text.onBrandFaint,
  },
});
