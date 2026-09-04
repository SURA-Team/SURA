import { StatusBar } from "expo-status-bar";
import { router } from "expo-router";
import { StyleSheet, Text, View } from "react-native";
import AppHeader from "../components/AppHeader";
import useAuth from "../hooks/useAuth";

export default function HomeScreen() {
  const { signOut, user } = useAuth();

  async function handleLogout() {
    await signOut();
    router.replace("/");
  }

  return (
    <View style={styles.screen}>
      <StatusBar style="light" />
      <AppHeader onLogout={handleLogout} user={user} />

      <View style={styles.content}>
        <View style={styles.messageContainer}>
          <View style={styles.iconBadge}>
            <Text style={styles.iconText}>•••</Text>
          </View>
          <Text style={styles.title}>Tela em desenvolvimento</Text>
          <Text style={styles.subtitle}>Em breve traremos novidades</Text>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: "#FFFFFF",
  },
  content: {
    flex: 1,
    paddingHorizontal: 24,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#FFFFFF",
  },
  messageContainer: {
    alignItems: "center",
    paddingBottom: 56,
  },
  iconBadge: {
    width: 54,
    height: 54,
    marginBottom: 20,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#F0EEFF",
  },
  iconText: {
    marginTop: -8,
    color: "#6156D9",
    fontFamily: "Montserrat_700Bold",
    fontSize: 22,
    letterSpacing: 2,
  },
  title: {
    color: "#201B3D",
    fontFamily: "Montserrat_700Bold",
    fontSize: 22,
    lineHeight: 29,
    textAlign: "center",
  },
  subtitle: {
    marginTop: 8,
    color: "#77748A",
    fontFamily: "Inter_400Regular",
    fontSize: 15,
    lineHeight: 22,
    textAlign: "center",
  },
});
