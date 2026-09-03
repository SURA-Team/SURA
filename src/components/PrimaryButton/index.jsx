import { StyleSheet, Text, TouchableOpacity, View } from "react-native";

export default function PrimaryButton({ title, onPress }) {
  return (
    <TouchableOpacity
      style={styles.button}
      activeOpacity={0.75}
      accessibilityRole="button"
      onPress={onPress}
    >
      <View style={styles.content}>
        <Text style={styles.text}>{title}</Text>
      </View>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  button: {
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#FFFFFF",
    borderRadius: 12,
    height: 52,
    marginTop: 28,
    marginBottom: 48,
    shadowColor: "#0A053847",
    shadowOffset: {
      width: 0,
      height: 12,
    },
    shadowRadius: 24,
    elevation: 24,
  },
  content: {
    paddingHorizontal: 7,
  },
  text: {
    color: "#382BB7",
    fontFamily: "Montserrat_700Bold",
    fontSize: 16,
  },
});
