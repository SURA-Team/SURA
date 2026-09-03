import { StyleSheet, Text, View } from "react-native";
import Logo from "../Logo";
import SecureAccessBadge from "../SecureAccessBadge";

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
    color: "#F1F0FF",
    fontFamily: "Montserrat_700Bold",
    fontSize: 25,
    marginRight: 13,
  },
  subtitle: {
    color: "#DEDDFE",
    fontFamily: "Montserrat_400Regular",
    fontSize: 15,
  },
});
