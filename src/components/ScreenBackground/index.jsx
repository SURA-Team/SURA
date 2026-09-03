import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

export default function ScreenBackground({ children }) {
  return (
    <SafeAreaView style={styles.safeArea}>
      <LinearGradient
        colors={["#170c63", "#24138b", "#12084f"]}
        locations={[0, 0.48, 1]}
        start={{ x: 1, y: 0.5 }}
        end={{ x: 0, y: 0.3 }}
        style={styles.gradient}
      />

      {children}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    overflow: "hidden",
  },
  gradient: {
    position: "absolute",
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
  },
});
