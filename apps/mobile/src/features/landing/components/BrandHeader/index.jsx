import { StyleSheet, Text, View } from "react-native";
import Logo from "@/components/ui/Logo";
import SecureAccessBadge from "@/features/landing/components/SecureAccessBadge";
import { colors, fontVariants } from "@/theme";

/**
 * Marca do topo das telas de entrada.
 *
 * @param {boolean} [showSecureAccess] telas com painel claro: mostra o selo, e o
 *   nome da rede fica mais apagado, como no AUTH 02.
 * @param {(event) => void} [onLayout] informa a altura, que cresce com a letra
 *   do sistema.
 */
export default function BrandHeader({ showSecureAccess = false, onLayout }) {
  return (
    <View onLayout={onLayout} style={styles.container}>
      <View style={styles.brand}>
        <Logo style={styles.icon} />

        <View>
          <Text style={styles.name}>S.U.R.A.</Text>
          <Text style={[styles.subtitle, showSecureAccess && styles.subtitleOnPanel]}>Rede Andrade</Text>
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
  subtitleOnPanel: { opacity: 0.78 },
  // O selo fica na linha do nome, e não no meio da marca (AUTH 02).
  badge: { marginTop: 3 },
});
