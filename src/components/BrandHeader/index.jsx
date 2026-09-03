import { StyleSheet, Text, View } from "react-native";
import Logo from "../Logo";

export default function BrandHeader() {
  return (
    <View style={styles.container}>
      <Logo style={styles.icon} />

      <View style={styles.textContainer}>
        <Text style={styles.name}>S.U.R.A.</Text>
        <Text style={styles.subtitle}>Rede Andrade</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignSelf: "flex-start",
    flexDirection: "row",
    alignItems: "center",
  },
  icon: {
    width: 37,
    height: 45,
    marginRight: 15,
  },
  textContainer: {
    alignItems: "center",
  },
  name: {
    color: "#FFFFFF",
    fontFamily: "Montserrat_700Bold",
    fontSize: 24,
    marginRight: 13,
  },
  subtitle: {
    color: "#DEDDFE",
    fontFamily: "Montserrat_400Regular",
    fontSize: 15,
  },
});
