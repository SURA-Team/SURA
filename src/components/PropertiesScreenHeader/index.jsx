import { StyleSheet, Text, View } from "react-native";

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
    color: "#202534",
    fontFamily: "Montserrat_700Bold",
    fontSize: 22,
    lineHeight: 29,
  },
  subtitle: {
    color: "#74778A",
    fontFamily: "Inter_400Regular",
    fontSize: 14,
    lineHeight: 20,
  },
});
