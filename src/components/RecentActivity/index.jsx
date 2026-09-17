import { StyleSheet, Text, View } from "react-native";
import DashboardCard from "../DashboardCard";
import Icon from "@/components/ui/Icon";

export default function RecentActivity({ activities }) {
  return (
    <DashboardCard title="Atividade Recente">
      <View style={styles.list}>
        {activities.map((activity) => (
          <View key={activity.id} style={styles.row}>
            <Icon name="star" size={24} color="#6D5AF5" />
            <View style={styles.text}>
              <Text style={styles.description}>{activity.description}</Text>
              <Text style={styles.time}>{activity.time}</Text>
            </View>
          </View>
        ))}
      </View>
    </DashboardCard>
  );
}

const styles = StyleSheet.create({
  list: { gap: 12 },
  row: { flexDirection: "row", alignItems: "center", gap: 14, borderWidth: 1, borderColor: "#E4E6EE", borderRadius: 13, padding: 12, minHeight: 72 },
  text: { flex: 1, gap: 4 },
  description: { fontFamily: "Inter_400Regular", fontSize: 13, lineHeight: 17, color: "#192031" },
  time: { fontFamily: "Inter_400Regular", fontSize: 11, color: "#7D8296" },
});
