import { StatusBar } from "expo-status-bar";
import { router } from "expo-router";
import { StyleSheet, Text, View } from "react-native";
import AppHeader from "@/components/layout/AppHeader";
import useAuth from "@/hooks/useAuth";
import { colors, fontVariants, radii, spacing, typography } from "@/theme";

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
    backgroundColor: colors.background.alt,
  },
  content: {
    flex: 1,
    paddingHorizontal: spacing.xxl,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.background.alt,
  },
  messageContainer: {
    alignItems: "center",
    paddingBottom: 56,
  },
  iconBadge: {
    width: 54,
    height: 54,
    marginBottom: spacing.xl,
    borderRadius: radii.r18,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.surface.tint,
  },
  iconText: {
    ...typography.h3,
    ...fontVariants.montserrat.bold,
    marginTop: -8,
    color: colors.brand.primaryAlt,
    letterSpacing: 2,
  },
  title: {
    ...typography.heading,
    ...fontVariants.montserrat.bold,
    color: colors.text.heading,
    textAlign: "center",
  },
  subtitle: {
    ...typography.h6,
    ...fontVariants.inter.regular,
    marginTop: spacing.sm,
    color: colors.text.mutedAlt,
    textAlign: "center",
  },
});
