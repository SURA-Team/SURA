import { Pressable, StyleSheet, Text, View } from "react-native";

export default function DashboardCard({ title, subtitle, actionLabel, onAction, children }) {
  return (
    <View style={styles.card}>
      <View style={styles.header}>
        <View style={styles.heading}>
          <Text accessibilityRole="header" style={styles.title}>{title}</Text>
          {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
        </View>
        {actionLabel ? (
          <Pressable accessibilityRole="button" onPress={onAction} hitSlop={10}>
            <Text style={styles.action}>{actionLabel}</Text>
          </Pressable>
        ) : null}
      </View>
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: "#FFFFFF", borderRadius: 24, padding: 20,
    borderWidth: 1, borderColor: "#E5E7EE",
    boxShadow: "0px 4px 12px rgba(26, 23, 58, 0.025)", gap: 16,
  },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  heading: { flex: 1 },
  title: { fontFamily: "Inter_700Bold", fontSize: 16, color: "#192031" },
  subtitle: { fontFamily: "Inter_400Regular", fontSize: 12, color: "#7D8296", marginTop: 5 },
  action: { fontFamily: "Inter_500Medium", fontSize: 12, color: "#6354ED" },
});
