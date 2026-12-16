import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { INACTIVATION_IMPACTS } from "@/features/properties/property-dialogs";
import { colors, fontVariants, typography } from "@/theme";

// Ícone e cor de cada item, como no frame PROP 03.1. O app não tem os ícones
// de pessoa e de histórico do frame; ficam os mais próximos ("users" e
// "clock-outline").
const IMPACT_ICONS = {
  [INACTIVATION_IMPACTS.NO_ACTIVE_COLLABORATORS]: { name: "users", color: colors.status.danger },
  [INACTIVATION_IMPACTS.HISTORY_KEPT]: { name: "clock-outline", color: colors.status.successText },
};

/** Caixa da confirmação de inativação (PROP 03.1; DEC-049, q1). */
export default function InactivationImpacts({ items }) {
  return (
    <View style={styles.box}>
      {items.map((item) => {
        const icon = IMPACT_ICONS[item];
        return (
          <View key={item} style={styles.row}>
            {icon ? <Icon color={icon.color} name={icon.name} size={16} /> : null}
            <Text style={styles.text}>{item}</Text>
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  box: {
    gap: 8,
    padding: 12,
    borderRadius: 8,
    backgroundColor: colors.status.dangerBackground,
  },
  row: { flexDirection: "row", alignItems: "flex-start", gap: 8 },
  text: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.palette.grey[900],
  },
});
