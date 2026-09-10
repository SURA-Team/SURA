import { StyleSheet, Text, View } from "react-native";
import DashboardCard from "../DashboardCard";

export default function ReminderList({ reminders }) {
  return (
    <DashboardCard title="Lembretes" subtitle="Próximos compromissos">
      <View style={styles.list}>
        {reminders.map((reminder, index) => (
          <View key={reminder.id} style={styles.row}>
            <View style={styles.timeline}>
              {index < reminders.length - 1 ? <View style={styles.line} /> : null}
              <View style={[styles.dot, { backgroundColor: reminder.color }]} />
            </View>
            <View style={styles.text}>
              <Text style={styles.title}>{reminder.title}</Text>
              <Text style={styles.time}>{reminder.time}</Text>
            </View>
          </View>
        ))}
      </View>
    </DashboardCard>
  );
}

const styles = StyleSheet.create({
  list: { gap: 16 },
  row: { flexDirection: "row", gap: 12 },
  timeline: { width: 8, alignItems: "center" },
  dot: { width: 8, height: 8, borderRadius: 4, marginTop: 5 },
  line: { position: "absolute", width: 1, backgroundColor: "#EDEEF5", top: 16, bottom: -16 },
  text: { flex: 1, gap: 3 },
  title: { fontFamily: "Inter_400Regular", fontSize: 14, color: "#192031" },
  time: { fontFamily: "Inter_400Regular", fontSize: 12, color: "#7D8296" },
});
