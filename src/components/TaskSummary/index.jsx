import { ScrollView, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";

const statuses = [
  { key: "pending", label: "Pendentes", icon: "alert-circle", color: "#FF4B55", background: "#FFF0EE" },
  { key: "inProgress", label: "Andamento", icon: "timer", color: "#F5A000", background: "#FFF5D6" },
  { key: "completed", label: "Concluídas", icon: "check-circle", color: "#23B86A", background: "#DAF9E9" },
];

export default function TaskSummary({ counts }) {
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.list}>
      {statuses.map((status) => (
        <View key={status.key} style={styles.card}>
          <View style={styles.heading}>
            <View style={[styles.icon, { backgroundColor: status.background }]}>
              <Icon name={status.icon} size={19} color={status.color} />
            </View>
            <Text style={styles.label}>{status.label}</Text>
          </View>
          <Text style={styles.count}>{counts[status.key]}</Text>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  list: { gap: 12, paddingHorizontal: 14, paddingBottom: 4 },
  card: { width: 132, padding: 12, paddingBottom: 8, borderRadius: 20, backgroundColor: "#FFFFFF", borderWidth: 1, borderColor: "#E5E7EE", gap: 12 },
  heading: { flexDirection: "row", alignItems: "center", gap: 6 },
  icon: { width: 34, height: 34, borderRadius: 11, alignItems: "center", justifyContent: "center" },
  label: { fontFamily: "Inter_400Regular", fontSize: 11, color: "#72788B" },
  count: { fontFamily: "Inter_700Bold", fontSize: 34, lineHeight: 40, color: "#192031", textAlign: "center" },
});
