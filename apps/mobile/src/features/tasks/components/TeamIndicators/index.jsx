import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

function Indicator({ icon, iconColor, value, label, isOverdue = false, accessibilityValue = value }) {
  return (
    <View accessibilityLabel={`${label}: ${accessibilityValue}`} accessible style={styles.card}>
      <Icon color={iconColor} name={icon} size={20} />
      <Text style={[styles.value, isOverdue && styles.valueOverdue]}>{value}</Text>
      <Text style={styles.label}>{label}</Text>
    </View>
  );
}

/**
 * Os quatro indicadores da equipe, em duas colunas (TAR 38.01). Sem nenhuma tarefa com
 * prazo concluída no período, o percentual vem nulo e mostra "sem dado", nunca 0%
 * (cenário 1.3; TAR 38.03).
 *
 * @param {object} indicators `TeamIndicators` do contrato.
 */
export default function TeamIndicators({ indicators }) {
  const { open, overdue, completedLast30Days, onTimePercent } = indicators;
  const hasPercent = onTimePercent !== null;

  return (
    <View style={styles.grid}>
      <View style={styles.row}>
        <Indicator
          icon="task-square"
          iconColor={colors.brand.primary}
          label="Abertas"
          value={String(open)}
        />
        <Indicator
          icon="clock-outline"
          iconColor={colors.tasks.overdue}
          isOverdue
          label="Atrasadas"
          value={String(overdue)}
        />
      </View>
      <View style={styles.row}>
        <Indicator
          icon="check-circle"
          iconColor={colors.tasks.done}
          label="Concluídas nos últimos 30 dias"
          value={String(completedLast30Days)}
        />
        {hasPercent ? (
          <Indicator
            icon="check-circle"
            iconColor={colors.tasks.done}
            label="Concluídas no prazo (30 dias)"
            value={`${onTimePercent}%`}
          />
        ) : (
          <Indicator
            accessibilityValue="sem dado"
            icon="task-square"
            iconColor={colors.brand.primary}
            label="Concluídas no prazo · sem dado"
            value="—"
          />
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  grid: { gap: 16 },
  row: { flexDirection: "row", gap: 16 },
  card: {
    flex: 1,
    padding: 16,
    gap: 6,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  value: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
  },
  valueOverdue: { color: colors.tasks.overdue },
  label: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
});
