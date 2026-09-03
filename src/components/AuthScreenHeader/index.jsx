import { StyleSheet, Text, View } from "react-native";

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
    color: "#4A45BF",
    fontFamily: "Montserrat_600SemiBold",
    fontSize: 12,
    letterSpacing: 1.2,
    marginBottom: 14,
    textTransform: "uppercase",
  },
  title: {
    color: "#131927",
    fontFamily: "Montserrat_700Bold",
    fontSize: 28,
    lineHeight: 34,
    marginBottom: 8,
  },
  description: {
    color: "#4D5461",
    fontFamily: "Montserrat_400Regular",
    fontSize: 14,
    lineHeight: 20,
    marginBottom: 20,
  },
});
