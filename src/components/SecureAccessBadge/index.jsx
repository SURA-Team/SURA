import { StyleSheet, Text, View } from "react-native";
import Icon from "../Icon";

export default function SecureAccessBadge() {
  return (
    <View style={styles.container}>
      <Icon name="lock" size={12} color="#FFFFFF" />
      <Text style={styles.text}>Acesso seguro</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: "#FFFFFF38",
    backgroundColor: "#FFFFFF1A",
    borderRadius: 100,
    paddingVertical: 6,
    paddingHorizontal: 10,
  },
  text: {
    color: "#FFFFFFE0",
    fontFamily: "Montserrat_400Regular",
    fontSize: 11,
  },
});
