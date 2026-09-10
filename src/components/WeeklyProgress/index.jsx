import { StyleSheet, Text, View } from "react-native";
import Svg, { Circle } from "react-native-svg";
import DashboardCard from "../DashboardCard";

export default function WeeklyProgress({ completed, total }) {
  const percentage = total > 0 ? Math.round((completed / total) * 100) : 0;
  const circumference = 2 * Math.PI * 44;

  return (
    <DashboardCard title="Progresso Semanal" subtitle="Evolução das tarefas concluídas">
      <View style={styles.content}>
        <View style={styles.chart} accessible accessibilityRole="progressbar"
          accessibilityLabel="Tarefas concluídas na semana" aria-valuemin={0} aria-valuemax={100} aria-valuenow={percentage}>
          <Svg width={104} height={104} viewBox="0 0 104 104">
            <Circle cx={52} cy={52} r={44} fill="none" stroke="#E1DCFF" strokeWidth={12} />
            <Circle cx={52} cy={52} r={44} fill="none" stroke="#6755E7" strokeWidth={12}
              strokeDasharray={`${circumference} ${circumference}`}
              strokeDashoffset={circumference * (1 - percentage / 100)} transform="rotate(-90 52 52)" />
          </Svg>
          <View style={styles.chartLabel}>
            <Text style={styles.percentage}>{percentage}%</Text>
            <Text style={styles.total}>Concluído</Text>
          </View>
        </View>
        <View style={styles.legend}>
          <LegendItem color="#6755E7" label="Concluídas" />
          <LegendItem color="#E1DCFF" label="Restantes" />
        </View>
      </View>
    </DashboardCard>
  );
}

function LegendItem({ color, label }) {
  return <View style={styles.legendItem}><View style={[styles.dot, { backgroundColor: color }]} /><Text style={styles.legendText}>{label}</Text></View>;
}

const styles = StyleSheet.create({
  content: { flexDirection: "row", alignItems: "center", gap: 24 },
  chart: { width: 104, height: 104, alignItems: "center", justifyContent: "center" },
  chartLabel: { position: "absolute", alignItems: "center" },
  percentage: { fontFamily: "Inter_700Bold", fontSize: 22, color: "#192031" },
  total: { fontFamily: "Inter_400Regular", fontSize: 9, color: "#7D8296", marginTop: 2 },
  legend: { gap: 12 },
  legendItem: { flexDirection: "row", alignItems: "center", gap: 10 },
  dot: { width: 12, height: 12, borderRadius: 4 },
  legendText: { fontFamily: "Inter_400Regular", fontSize: 13, color: "#7D8296" },
});
