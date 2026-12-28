import { StyleSheet, Text, View } from "react-native";
import Logo from "@/components/ui/Logo";
import SecureAccessBadge from "@/features/landing/components/SecureAccessBadge";
import { colors, fontVariants } from "@/theme";

export default function BrandHeader({ showSecureAccess = false }) {
  return (
    <View style={styles.container}>
      <View style={styles.brand}>
        <Logo style={styles.icon} />

        <View>
          <Text style={styles.name}>S.U.R.A.</Text>
          <Text style={styles.subtitle}>Rede Andrade</Text>
        </View>
      </View>

      {showSecureAccess && (
        <View style={styles.badge}>
          <SecureAccessBadge />
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    width: "100%",
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
  },
  brand: {
    flexDirection: "row",
    alignItems: "center",
  },
  icon: {
    width: 38,
    height: 45,
    marginRight: 14,
  },
  name: {
    ...fontVariants.montserrat.semiBold,
    fontSize: 25,
    lineHeight: 30,
    color: colors.text.onBrandSoft,
  },
  subtitle: {
    ...fontVariants.montserrat.regular,
    fontSize: 15.6,
    lineHeight: 19,
    color: colors.text.onBrandFaint,
  },
  // O selo fica na linha do nome, e não no meio da marca (AUTH 02).
  badge: { marginTop: 3 },
});
